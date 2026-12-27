"""100 ada deneyi: adaları çizimsiz ve paralel koşturur, sonra özetler.

python deney.py                     100 bölgeli + 100 bölgesiz ada
python deney.py --ada 10 --dakika 30
python deney.py --cesit bolgeli     yalnızca bölgeli adalar
python deney.py --ozet              koşturmadan, eldeki sonuçları özetler

Her ada bitince sonucu `sonuclar/` klasörüne yazılır. Yarıda kesilirse aynı komut kaldığı yerden
sürer. Ayarlar (config.py) değişirse eski sonuçlar kullanılmaz."""
import argparse
import ctypes
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

import numpy as np

import config as c
from sim.beyin import IC, YE, esik, kacan_payi
from sim.dunya import Dunya

KLASOR = Path(__file__).resolve().parent / "sonuclar"
CESITLER = ("bolgeli", "bolgesiz")
ADLAR = dict(bolgeli="bölgeli", bolgesiz="bölgesiz")
BOLGELER = ("orman", "çöl", "çayır")
GENLER = ("boyut", "hız", "görme", "metabolizma", "üreme eşiği")


@lru_cache
def ayar_izi():
    """Simülasyonun kodunun ve ayarlarının özeti: farklı kurallarla koşan adalar karışmasın."""
    kok = Path(__file__).resolve().parent
    h = hashlib.sha256()
    for yol in (kok / "config.py", *sorted((kok / "sim").glob("*.py"))):
        h.update(yol.read_bytes())
    return h.hexdigest()[:12]


def _nazik():
    """Deney koşarken bilgisayar kullanılabilir kalsın."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def ada_kostur(seed, bolgesiz, dakika):
    """Bir ada. Otçul ya da etçil biterse orada durur."""
    d = Dunya(seed, bolgesiz=bolgesiz)
    k = d.canlilar
    for _ in range(round(dakika * 60 / c.ADIM_SURESI)):
        d.adim()
        if d.adim_no % 30 == 0 and 0 in d.sayilar()[:2]:
            break
    y = np.flatnonzero(k.yasiyor)
    bolge = d.ada.bolge[(k.y[y] / d.ada.hucre).astype(int), (k.x[y] / d.ada.hucre).astype(int)]
    gen, nufus = [], []
    for t in range(2):
        secim = [y[(k.tur[y] == t) & (bolge == b)] for b in range(3)]
        nufus.append([int(s.size) for s in secim])
        gen.append([k.genler[s, :len(GENLER)].mean(axis=0).round(4).tolist() if s.size else None
                    for s in secim])
    otcul, etcil = d.sayilar()[:2]
    return dict(seed=seed, sure=round(d.sure), otcul=otcul, etcil=etcil, nesil=d.son_nesil.tolist(),
                dogan=[[dict(no=x.no, sure=round(x.dogus), nesil=round(x.nesil, 1)) for x in dg]
                       for dg in d.turler.dogan],
                yasayan=[[dict(no=x.no, sayi=x.sayi) for x in ys] for ys in d.turler.yasayan],
                beyin=_beyin(d) if c.BEYIN else None, olenler=d.olumler[:, 1:].tolist(),
                nufus=nufus, gen=gen, olaylar=[[round(t), yazi] for t, yazi in d.olaylar])


def _beyin(d):
    """Sondaki beyinlerin yapısı ve ne yapacakları. Türden kimse kalmadıysa None."""
    k, sonuc = d.canlilar, []
    for t, (bag, dugum) in enumerate(d.beyin_ortalamalari()):
        no = np.flatnonzero(k.yasiyor & (k.tur == t))
        sonuc.append(None if not no.size else dict(
            bag=round(float(bag), 2), dugum=round(float(dugum), 2),
            yeme=round(esik(k.beyin, no, "aclik", YE), 2), icme=round(esik(k.beyin, no, "susuzluk", IC), 2),
            kacan=round(kacan_payi(k.beyin, no), 3) if t == 0 else None))
    return sonuc


def _dosya(cesit, dakika):
    return KLASOR / f"{cesit}_{dakika:g}dk_{ayar_izi()}.jsonl"


def oku(cesit, dakika):
    yol = _dosya(cesit, dakika)
    if not yol.exists():
        return []
    satirlar = [json.loads(s) for s in yol.read_text("utf8").splitlines() if s.strip()]
    return sorted(satirlar, key=lambda r: r["seed"])


def kostur(ada, dakika, isci, ilk_seed, cesitler=CESITLER):
    KLASOR.mkdir(exist_ok=True)
    isler = []
    for cesit in cesitler:
        var = {r["seed"] for r in oku(cesit, dakika)}
        isler += [(s, cesit) for s in range(ilk_seed, ilk_seed + ada) if s not in var]
    isler.sort()                    # yarıda kesilirse iki çeşitten de eşit sayıda ada bitmiş olsun
    print(f"{len(isler)} ada koşacak, aynı anda {isci}.", flush=True)
    bas = time.perf_counter()
    with ProcessPoolExecutor(isci, initializer=_nazik) as havuz:
        bekleyen = {havuz.submit(ada_kostur, s, cesit == "bolgesiz", dakika): cesit
                    for s, cesit in isler}
        for n, f in enumerate(as_completed(bekleyen), 1):
            with open(_dosya(bekleyen[f], dakika), "a", encoding="utf8") as h:
                h.write(json.dumps(f.result(), ensure_ascii=False) + "\n")
            if n % 10 == 0 or n == len(isler):
                gecen = time.perf_counter() - bas
                print(f"{n}/{len(isler)} ada bitti, {gecen / 60:.0f} dk geçti", flush=True)


def ozet(sonuclar):
    """Bir çeşidin adalarından tasarım dokümanındaki üç sorunun cevabı."""
    n = len(sonuclar)
    s = dict(ada=n, birlikte=sum(r["otcul"] > 0 and r["etcil"] > 0 for r in sonuclar),
             otcul_bitti=sum(r["otcul"] == 0 for r in sonuclar),
             etcil_bitti=sum(r["etcil"] == 0 for r in sonuclar))
    s["yeni_tur"] = sum(any(r["dogan"]) for r in sonuclar)
    s["yeni_tur_ada"] = [sum(bool(r["dogan"][t]) for r in sonuclar) for t in range(2)]
    s["ilk_nesil"] = [[r["dogan"][t][0]["nesil"] for r in sonuclar if r["dogan"][t]] for t in range(2)]
    s["sonda_cok_tur"] = sum(max(map(len, r["yasayan"])) > 1 for r in sonuclar)
    # Bölge farkı: her adada bölgenin ortalaması eksi adanın geri kalanı, sonra adaların ortalaması.
    s["bolge"] = [[_bolge_farki(sonuclar, t, b) for b in range(3)] for t in range(2)]
    s["beyin"] = [[r["beyin"][t] for r in sonuclar if r.get("beyin") and r["beyin"][t]] for t in range(2)]
    s["gen"] = [np.mean([np.average([g for g in r["gen"][t] if g], axis=0,
                                    weights=[a for a in r["nufus"][t] if a])
                         for r in sonuclar if any(r["nufus"][t])] or [[np.nan] * len(GENLER)], axis=0)
                for t in range(2)]
    return s


def _bolge_farki(sonuclar, t, b, en_az=5):
    """(ortalama fark, standart hata) genler için. Bölgede `en_az` canlı olmayan adalar sayılmaz."""
    fark = []
    for r in sonuclar:
        gen, n = r["gen"][t], r["nufus"][t]
        diger = [i for i in range(3) if i != b and n[i] >= en_az]
        if n[b] >= en_az and diger:
            ort = np.average([gen[i] for i in diger], axis=0, weights=[n[i] for i in diger])
            fark.append(np.array(gen[b]) / ort - 1)
    if len(fark) < 2:
        return None
    return np.mean(fark, axis=0), np.std(fark, axis=0, ddof=1) / np.sqrt(len(fark))


def yaz(ozetler):
    def satir(ad, f):
        print(f"{ad:<38}" + "".join(f"{f(o):>22}" for o in ozetler.values()))
    print("\n" + " " * 38 + "".join(f"{a:>22}" for a in map(ADLAR.get, ozetler)))
    satir("ada", lambda o: o["ada"])
    satir("otçul ve etçil birlikte yaşadı", lambda o: o["birlikte"])
    satir("otçul bitti / etçil bitti", lambda o: f"{o['otcul_bitti']} / {o['etcil_bitti']}")
    satir("yeni tür doğan ada", lambda o: o["yeni_tur"])
    satir("  otçulda / etçilde", lambda o: "{} / {}".format(*o["yeni_tur_ada"]))
    for t, ad in enumerate(("otçul", "etçil")):
        satir(f"  ilk yeni {ad} türü (ortanca nesil)",
              lambda o: f"{np.median(o['ilk_nesil'][t]):.0f}" if o["ilk_nesil"][t] else "-")
    satir("sonda birden çok tür yaşayan ada", lambda o: o["sonda_cok_tur"])
    if any(o["beyin"][0] for o in ozetler.values()):
        def ort(t, alan):
            return lambda o: f"{np.mean([b[alan] for b in o['beyin'][t]]):.2f}" if o["beyin"][t] else "-"
        print("\nBeyin (adaların ortalaması, sonda)")
        satir("avcı görünce kaçacak otçul payı", ort(0, "kacan"))
        for t, ad in enumerate(("otçul", "etçil")):
            for alan, yazi in (("yeme", "yemeye başladığı açlık"), ("icme", "içmeye başladığı susuzluk"),
                               ("bag", "bağ"), ("dugum", "ara düğüm")):
                satir(f"{ad}: {yazi}", ort(t, alan))
    for t, ad in enumerate(("Otçul", "Etçil")):
        print(f"\n{ad}: bölgenin adanın kalanından farkı (yüzde ± standart hata)")
        print(" " * 24 + "".join(f"{g:>16}" for g in GENLER))
        for cesit, o in ozetler.items():
            for b, bolge in enumerate(BOLGELER):
                f = o["bolge"][t][b]
                deger = "".join(f"{f'{100 * a:+.1f} ± {100 * h:.1f}':>16}" for a, h in zip(*f)) if f else "  yetersiz veri"
                print(f"{ADLAR[cesit]:<10}{bolge:<14}{deger}")


def main():
    p = argparse.ArgumentParser(description="100 ada deneyi")
    p.add_argument("--ada", type=int, default=c.DENEY_ADA, help="her çeşitten ada sayısı")
    p.add_argument("--dakika", type=float, default=c.DENEY_DAKIKA, help="simülasyon dakikası")
    p.add_argument("--is", dest="isci", type=int, default=max((os.cpu_count() or 2) * 2 // 3, 1),
                   help="aynı anda koşan ada")
    p.add_argument("--seed", type=int, default=c.DENEY_ILK_SEED, help="ilk adanın seed'i")
    p.add_argument("--cesit", choices=CESITLER, help="yalnızca bu çeşit")
    p.add_argument("--ozet", action="store_true", help="koşturma, eldekini özetle")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    if not a.ozet:
        kostur(a.ada, a.dakika, a.isci, a.seed, (a.cesit,) if a.cesit else CESITLER)
    ozetler = {cesit: ozet(r) for cesit in CESITLER if (r := oku(cesit, a.dakika))}
    if ozetler:
        yaz(ozetler)
    else:
        print("Bu ayarlarla koşmuş ada yok.")


if __name__ == "__main__":
    main()

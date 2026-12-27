"""6. aşama: tür tespiti, bölgesiz ada ve 100 ada deneyi."""
import json

import numpy as np
import pytest

import config as c
import deney
from sim.ada import COL, ORMAN
from sim.canlilar import ETCIL, HIZ, OTCUL, RENK
from sim.dunya import Dunya
from sim.turler import ayrim


def topluluk(n_a=200, n_b=80, fark=2.0, seed=0):
    """Çoğu a, azı b grubundan otçullar. b'nin hız geni `fark` katı."""
    d = Dunya(3, otcul=n_a + n_b, etcil=20)
    d.canlilar.genler[:, :RENK] *= np.exp(np.random.default_rng(seed).normal(0, 0.06, (n_a + n_b + 20, RENK)))
    d.canlilar.genler[n_a:n_a + n_b, HIZ] *= fark
    return d


def nesil_gecir(d, nesil):
    d.canlilar.nesil[:] += nesil
    d._turleri_olc()


# --- Ayrım ölçüsü ---
@pytest.mark.parametrize("uret", (
    lambda r, n: r.normal(0, 0.3, (n, 5)), lambda r, n: r.uniform(-0.6, 0.6, (n, 5)),
    lambda r, n: 0.2 * r.standard_t(4, (n, 5))))
def test_tek_kume_ne_kadar_yaygin_olsa_bolunmez(uret):
    r = np.random.default_rng(1)
    assert not any(ayrim(uret(r, n)) is not None for n in (60, 300, 1500) for _ in range(20))


def test_iki_kume_bulunur_ve_azinlik_ayrilir():
    r = np.random.default_rng(1)
    b = np.arange(500) < 90
    maske = ayrim(r.normal(0, 0.08, (500, 5)) + b[:, None] * np.array([0, 0.5, 0, 0.4, 0]))
    assert (maske == b).all()


def test_kucuk_fark_ve_az_uye_tur_sayilmaz():
    r = np.random.default_rng(1)
    b = np.arange(500) < 90
    kucuk = np.log(1 + 0.7 * c.TUR_GEN_FARKI)
    assert ayrim(r.normal(0, 0.01, (500, 5)) + b[:, None] * np.array([kucuk, 0, 0, 0, 0])) is None
    assert ayrim(r.normal(0, 0.05, (500, 5)) + (np.arange(500) < 5)[:, None] * 1.0) is None


# --- Türün doğması, sürmesi, bitmesi ---
def test_ayrilik_nesillerce_surerse_yeni_tur_dogar():
    d = topluluk()
    nesil_gecir(d, 0)
    nesil_gecir(d, c.TUR_SUREK_NESIL - 1)
    assert d.turler.sayilar == (1, 1) and not d.olaylar
    nesil_gecir(d, 1)
    assert d.turler.sayilar == (2, 1)
    k = d.canlilar
    assert (k.grup[:200] == 1).all() and (k.grup[200:280] == 2).all()
    assert len(d.olaylar) == 1 and "Yeni tür doğdu: Otçul 2" in d.olaylar[0][1]
    nesil_gecir(d, 50)
    assert d.turler.sayilar == (2, 1) and len(d.turler.dogan[OTCUL]) == 1       # bir kez sayılır


def test_kart_canliyi_kendi_turuyle_kiyaslar():
    d = topluluk()
    nesil_gecir(d, 0), nesil_gecir(d, c.TUR_SUREK_NESIL)
    a, b = d.tur_ortalamasi(0)[HIZ], d.tur_ortalamasi(210)[HIZ]
    assert a == pytest.approx(1, rel=0.03) and b == pytest.approx(2, rel=0.03)
    assert a < d.gen_ortalamalari()[OTCUL, HIZ] < b


def test_ayrilik_kesilirse_sure_bastan_baslar():
    d = topluluk()
    nesil_gecir(d, 0)
    genler = d.canlilar.genler.copy()
    d.canlilar.genler[200:280, HIZ] /= 2
    nesil_gecir(d, c.TUR_SUREK_NESIL)
    d.canlilar.genler[:] = genler
    nesil_gecir(d, c.TUR_SUREK_NESIL)
    assert d.turler.sayilar == (1, 1)


def test_renk_tur_ayirmaz():
    d = topluluk(fark=1.0)
    d.canlilar.genler[200:280, RENK] = 60
    nesil_gecir(d, 0), nesil_gecir(d, 20)
    assert d.turler.sayilar == (1, 1)


def test_yavru_ebeveyninin_turunde_baslar_tur_bitince_yazilir():
    d = topluluk()
    nesil_gecir(d, 0), nesil_gecir(d, c.TUR_SUREK_NESIL)
    k = d.canlilar
    d._bol(210)
    assert k.grup[np.flatnonzero(k.ebeveyn == k.kimlik[210])] == [2]
    for i in np.flatnonzero(k.yasiyor & (k.grup == 2)):
        d._oldur(int(i), 2)
    nesil_gecir(d, 1)
    assert d.turler.sayilar == (1, 1) and d.olaylar[-1][1] == "Otçul 2 türü yok oldu"


def test_benzesen_turler_birlesir_ve_nufus_bitince_calisir():
    d = topluluk()
    nesil_gecir(d, 0), nesil_gecir(d, c.TUR_SUREK_NESIL)
    d.canlilar.genler[200:280, HIZ] /= 2
    nesil_gecir(d, 1)
    assert d.turler.sayilar == (1, 1) and (d.canlilar.grup[:280] == 1).all()
    for i in np.flatnonzero(d.canlilar.tur == ETCIL):
        d._oldur(int(i), 2)
    nesil_gecir(d, 1)
    assert d.turler.sayilar == (1, 0)


def test_olcum_simulasyonu_etkilemez(monkeypatch):
    iz = []
    for aralik in (90, 10 ** 9):
        monkeypatch.setattr(c, "TUR_OLCUM_ARALIK", aralik)
        d = Dunya(5, otcul=300, etcil=30)
        for _ in range(600):
            d.adim()
        k = d.canlilar
        iz.append((k.x.tobytes(), k.enerji.tobytes(), k.genler.tobytes(), d.yonca.boy.tobytes()))
    assert iz[0] == iz[1]


# --- Bölgesiz ada ---
def test_bolgesiz_adada_bolgeler_ayni_toplam_benzer():
    a, b = Dunya(4, 10, 2), Dunya(4, 10, 2, bolgesiz=True)
    assert (a.ada.su_mesafe == b.ada.su_mesafe).all()                   # aynı kıyılar
    assert np.ptp(b.ada.gorus_carpani) < 1e-9 and np.ptp(a.ada.gorus_carpani) > 0.4
    ka, kb = np.array(a.yonca.kapasite), np.array(b.yonca.kapasite)
    assert ka[ORMAN] > 4 * ka[COL] and kb.max() < 1.1 * kb.min()
    assert kb.sum() == pytest.approx(ka.sum(), rel=0.08)      # ağaç altı farkı
    assert len(b.agaclar) == pytest.approx(len(a.agaclar), rel=0.15)
    agac = b.ada.bolge[(b.agaclar.y / b.ada.hucre).astype(int), (b.agaclar.x / b.ada.hucre).astype(int)]
    assert np.bincount(agac, minlength=3).min() > 0.2 * len(b.agaclar)


# --- Deney ---
def test_ada_sonucu_tekrarlanir_ve_yazilabilir():
    r = deney.ada_kostur(12, False, 0.5)
    assert r == deney.ada_kostur(12, False, 0.5) == json.loads(json.dumps(r))
    assert sum(r["nufus"][OTCUL]) == r["otcul"] > 0 and sum(r["nufus"][ETCIL]) == r["etcil"] > 0


def test_ozet_dogru_sayar(capsys):
    def ada(otcul, etcil, dogan, hiz):
        gen = [[[1, h, 1, 1, 1] for h in hiz], [None] * 3]
        return dict(otcul=otcul, etcil=etcil, dogan=[dogan, []], yasayan=[[1] * (1 + len(dogan)), [1]],
                    nufus=[[50, 50, 100], [0, 0, 0]], gen=gen)
    s = deney.ozet([ada(5, 5, [dict(nesil=20)], (2, 1, 1)), ada(5, 0, [], (2, 1, 1)),
                    ada(0, 5, [dict(nesil=30), dict(nesil=40)], (2, 1, 1))])
    assert (s["ada"], s["birlikte"], s["otcul_bitti"], s["etcil_bitti"]) == (3, 1, 1, 1)
    assert s["yeni_tur"] == 2 and s["yeni_tur_ada"] == [2, 0] and s["ilk_nesil"][0] == [20, 30]
    assert s["bolge"][OTCUL][0][0][1] == pytest.approx(1.0)             # orman iki kat hızlı
    assert s["bolge"][OTCUL][1][0][1] == pytest.approx(1 / (4 / 3) - 1) and s["bolge"][ETCIL][0] is None
    deney.yaz(dict(bolgeli=s, bolgesiz=s))
    assert "yeni tür doğan ada" in capsys.readouterr().out

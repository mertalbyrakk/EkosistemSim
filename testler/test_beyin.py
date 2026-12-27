"""7. aşama: beynin yapısı, mutasyonları, kararı ve kalıtımı."""
import numpy as np
import pygame
import pytest

import config as c
from cizim.uygulama import Uygulama
from sim.beyin import (ACLIK, C, G, GEZME, HIZ_ISTEGI, IC, KACIS, SABIT, YE, Beyinler,
                       dene, dusun, esik, kacan_payi)
from sim.canlilar import ETCIL, OTCUL
from sim.demet import GEZ, KAC, KOVALA, SU
from sim.dunya import Dunya
from test_kurallar import kos, sahne, yerlestir


def baglar(b, i):
    n = b.sayi[i]
    return list(zip(b.kaynak[i, :n], b.hedef[i, :n], b.agirlik[i, :n]))


def beyni_yaz(k, i, *bag):
    """i'nin beynini yalnızca verilen (girdi, çıktı, ağırlık) bağlarından kurar."""
    b = k.beyin
    b.sayi[i], b.dugum[i] = len(bag), 0
    for n, (a, h, w) in enumerate(bag):
        b.kaynak[i, n], b.hedef[i, n], b.agirlik[i, n] = a, G + h, w


def cikti(b, i, girdi):
    b.girdi[i] = girdi
    dusun(b.demet, i, np.zeros(b.derinlik.shape[1]))
    return b.cikti[i].copy()


# --- Yapı ---
def test_yapi_binlerce_mutasyonda_gecerli_kalir(monkeypatch):
    for ad in ("BEYIN_DUGUM_EKLE", "BEYIN_BAG_EKLE", "BEYIN_BAG_SIL"):
        monkeypatch.setattr(c, ad, 0.4)
    rng, b = np.random.default_rng(0), Beyinler(2)
    gorulen = set()
    for tur in range(4000):
        b.aktar(rng, tur % 2, 1 - tur % 2)
        i = 1 - tur % 2
        n, d = b.sayi[i], b.dugum[i]
        gorulen.add(int(d))
        kaynak, hedef = b.kaynak[i, :n], b.hedef[i, :n]
        assert 0 <= n <= c.BEYIN_EN_COK_BAG and 0 <= d <= c.BEYIN_EN_COK_DUGUM
        assert max(kaynak.max(initial=0), hedef.max(initial=0)) < G + C + d
        assert (b.derinlik[i, kaynak] < b.derinlik[i, hedef]).all()             # yalnızca ileri
        assert (np.diff(b.derinlik[i, hedef]) >= 0).all()                       # sıralı
        assert len(set(zip(kaynak, hedef))) == n                                # çift bağ yok
        gizli = set(range(G + C, G + C + d))
        assert gizli <= set(kaynak) and gizli <= set(hedef)                     # boşta düğüm yok
    assert {0, c.BEYIN_EN_COK_DUGUM} <= gorulen
    assert np.isfinite(cikti(b, 0, np.ones(G))).all()


def test_dusunme_elle_hesapla_ayni():
    b = Beyinler(1)
    b.sayi[0], b.dugum[0] = 3, 1
    b.derinlik[0, G + C] = 0.5
    for n, (a, h, w) in enumerate(((ACLIK, G + C, 2.0), (SABIT, G + YE, 0.3), (G + C, G + YE, -1.5))):
        b.kaynak[0, n], b.hedef[0, n], b.agirlik[0, n] = a, h, w
    girdi = np.zeros(G)
    girdi[SABIT], girdi[ACLIK] = 1, 0.4
    assert cikti(b, 0, girdi)[YE] == pytest.approx(0.3 - 1.5 * np.tanh(0.8))


def test_eklenen_dugum_davranisi_az_degistirir():
    rng, b = np.random.default_rng(3), Beyinler(1)
    girdi = np.full(G, 0.3)
    once = cikti(b, 0, girdi)
    b._dugum_ekle(rng, 0)
    assert b.dugum[0] == 1 and cikti(b, 0, girdi) == pytest.approx(once, abs=0.05)


# --- Kalıtım ve bedel ---
def test_yavru_beyni_mutasyonla_alir_ebeveyninki_degismez():
    d, k, *_ = sahne(1, 0)
    ilk = baglar(k.beyin, 0)
    for _ in range(300):
        k.enerji[0], k.buyume[0] = 1e6, 1
        d._bol(0)
    b = d.canlilar.beyin
    assert baglar(b, 0) == ilk
    yavru = np.flatnonzero(d.canlilar.nesil == 2)
    assert b.sayi[yavru].max() > len(ilk) and b.dugum[yavru].max() >= 1 and b.sayi[yavru].min() < len(ilk)
    ayni = [i for i in yavru if b.sayi[i] == len(ilk) and b.dugum[i] == 0
            and (b.kaynak[i, :len(ilk)] == b.kaynak[0, :len(ilk)]).all()
            and (b.hedef[i, :len(ilk)] == b.hedef[0, :len(ilk)]).all()]
    fark = b.agirlik[ayni, :len(ilk)] - b.agirlik[0, :len(ilk)]
    oynayan = fark[fark != 0]
    assert oynayan.size / fark.size == pytest.approx(c.BEYIN_AGIRLIK_ORANI, abs=0.06)
    assert oynayan.std() == pytest.approx(c.BEYIN_AGIRLIK_MUTASYON, rel=0.1)


def test_buyuk_beyin_daha_cok_yakar():
    d, k, *_ = sahne(2, 0)
    k.beyin.sayi[1] += 10
    k.bedeni_hesapla()
    assert k.goz_harcama[1] - k.goz_harcama[0] == pytest.approx(10 * c.BEYIN_HARCAMA)


# --- Karar ---
def test_ilk_beyin_sabit_kurallar_gibi_davranir(monkeypatch):
    """İlk nesilde iki yol da aynı canlının önünde çoğunlukla aynı işi seçer."""
    d = Dunya(8, otcul=600, etcil=80)
    k = d.canlilar
    ayni = []
    for _ in range(600):
        d.adim()
    from sim.davranis import beyinle_karar, karar_ver
    veri = d._ayar, d._ada_d, d._izgara.demet, d.yonca.demet, d.etler.demet
    sakla = [a.copy() for a in k.demet]
    for yol in ("beyin", "kural"):
        for a, eski in zip(k.demet, sakla):
            a[:] = eski
        for n in range(c.KARAR_ARALIK):
            if yol == "beyin":
                beyinle_karar(k.demet, k.beyin.demet, *veri, n)
            else:
                karar_ver(k.demet, *veri, n)
        ayni.append(k.niyet.copy())
    ilk = k.yasiyor & (k.nesil == 1)
    assert ilk.sum() > 200 and (ayni[0] == ayni[1])[ilk].mean() > 0.95


def test_beyin_karari_degistirir():
    d, k, x, y = sahne(1, 1)
    yerlestir(d, 1, x + 120, y)
    kos(d, 0.1)
    assert k.niyet[0] == KAC and k.hiz_istegi[0] == 1
    beyni_yaz(k, 0, (SABIT, GEZME, 1.0))                    # avcıyı umursamayan beyin
    kos(d, 0.1)
    assert k.niyet[0] == GEZ
    beyni_yaz(k, 0, (SABIT, IC, 1.0), (SABIT, HIZ_ISTEGI, 0.5))
    k.su[0] = 0.5
    kos(d, 1)
    assert k.niyet[0] == SU and k.yurume[0] < k.hiz_an[0] < k.kosma[0]


def test_beyin_sinirlari_asamaz():
    d, k, x, y = sahne(1, 1)
    yerlestir(d, 0, x + 900, y)
    for i in range(2):
        beyni_yaz(k, i, (SABIT, KACIS, 5.0), (SABIT, YE, 3.0))
    kos(d, 0.2)
    assert k.niyet[0] == GEZ and k.niyet[1] == GEZ          # avcı görmeden kaçamaz, tokken yiyemez
    k.enerji[1] = 0.8 * k.enerji_kap[1]
    yerlestir(d, 0, x + 100, y)
    kos(d, 0.1)
    assert k.niyet[1] != KOVALA                             # tok sayılan etçil avlanmaz
    k.enerji[1] = 0.4 * k.enerji_kap[1]
    kos(d, 0.1)
    assert k.niyet[1] == KOVALA


def test_ayni_seed_ayni_sonuc_kapaliyken_de_calisir(monkeypatch):
    for beyin in (True, False):
        monkeypatch.setattr(c, "BEYIN", beyin)
        iz = []
        for _ in range(2):
            d = Dunya(6, otcul=300, etcil=30)
            for _ in range(900):
                d.adim()
            iz.append(d.parmak_izi())
        assert iz[0] == iz[1] and d.dogumlar[OTCUL] > 0


def test_olcumler_ilk_beyinde_kurallari_verir_beyni_bozmaz():
    d, k, *_ = sahne(3, 0)
    no, once = np.arange(3), k.beyin.girdi.copy()
    assert kacan_payi(k.beyin, no) == 1
    assert esik(k.beyin, no, "aclik", YE) == pytest.approx(c.IHTIYAC_BASLA, abs=0.051)
    beyni_yaz(k, 1, (SABIT, YE, 9.0))
    assert kacan_payi(k.beyin, no) == pytest.approx(2 / 3)
    assert dene(k.beyin, no, aclik=0.5)[0, YE] == pytest.approx(0.5)
    assert (k.beyin.girdi == once).all()


# --- Ekran ---
def test_kartta_beyin_cizilir():
    u = Uygulama(9, tam_ekran=False)
    k = u.dunya.canlilar
    rng = np.random.default_rng(0)
    for tur in (OTCUL, ETCIL):
        i = int(np.flatnonzero(k.tur == tur)[0])
        for _ in range(60):
            k.beyin._dugum_ekle(rng, i), k.beyin._bag_ekle(rng, i)
        u.takip, u._takip_kimlik, u._takip_turu = i, int(k.kimlik[i]), "x"
        u.kare(1 / 60)
        assert u.kartlar.alan.h > 494 or u.kartlar.alan.w > 340
        assert not u.kartlar.alan.colliderect(u.mini.alan)
        assert pygame.Rect(0, 0, u.kam.en, u.kam.boy).contains(u.kartlar.alan)
    u.panel.sekme = 1
    u.kare(1 / 60)

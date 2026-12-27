"""Çöl sıcağı, çayırın uzun otu ve yoncaya göre başlangıç."""
import numpy as np
import pytest

import config as c
from sim.ada import CAYIR, COL
from sim.canlilar import BOYUT, ETCIL, OTCUL
from sim.demet import KOVALA
from sim.dunya import Dunya


def sahne(bolge, otcul, etcil):
    """Bölgenin içinde, sudan ve ağaçtan uzak bir yer: (dünya, x, y)."""
    d = Dunya(21, otcul=otcul, etcil=etcil)
    a, k = d.ada, d.canlilar
    s, u = np.nonzero((a.agirlik[bolge] > 0.999) & (a.su_mesafe > 200))
    x, y = (u + 0.5) * a.hucre, (s + 0.5) * a.hucre
    i = x.size // 2
    k.x[:], k.y[:], k.yon[:] = x[i], y[i], 0.0
    k.su[:], k.yas[:], k.ureme_bekle[:], k.enerji[:] = 1.0, 0.0, 1e9, k.enerji_kap
    d.yonca.boy[:] = 0
    d._izgarayi_kur()
    return d, x[i], y[i]


def test_baslangic_yoncaya_gore():
    toplam = sum(Dunya(s).bolge_ozeti()[0] for s in range(1, 5))
    pay = np.array(c.YONCA_KAPASITE) / sum(c.YONCA_KAPASITE)
    assert np.allclose(toplam[OTCUL] / toplam[OTCUL].sum(), pay, atol=0.05)
    assert toplam.sum() == 4 * (c.BASLANGIC_OTCUL + c.BASLANGIC_ETCIL)


@pytest.mark.parametrize("tur", (OTCUL, ETCIL))
def test_colde_hareket_pahali_iri_cabuk_susar(tur):
    harcanan, susama = {}, {}
    for b in (COL, CAYIR):
        d, *_ = sahne(b, 2 * (tur == OTCUL), 2 * (tur == ETCIL))
        k = d.canlilar
        k.genler[1, BOYUT] = 1.5
        k.bedeni_hesapla()
        k.enerji[:], k.hiz_an[:] = 0.8 * k.enerji_kap, 80.0
        e = k.enerji.copy()
        d.adim()
        harcanan[b], susama[b] = e - k.enerji, 1 - k.su
    assert (harcanan[COL] > harcanan[CAYIR]).all()
    assert susama[COL][1] > susama[COL][0] > susama[CAYIR][0]
    assert susama[CAYIR][1] == pytest.approx(susama[CAYIR][0])


@pytest.mark.parametrize("bolge, hiz, gorur", ((CAYIR, 0, False), (CAYIR, 80, True), (COL, 0, True)))
def test_uzun_ot_durani_saklar(monkeypatch, bolge, hiz, gorur):
    monkeypatch.setattr(c, "CAYIR_OT", 0.5)     # oyunda kapalı duruyor
    d, x, y = sahne(bolge, 1, 1)
    k = d.canlilar
    k.x[0], k.hiz_an[0], k.enerji[1] = x + 0.8 * k.gorus[1], hiz, 0.4 * k.enerji_kap[1]
    k.yon[0] = 0
    d._izgarayi_kur()
    for _ in range(3):
        k.hiz_an[0] = hiz
        d.adim()
    assert (k.niyet[1] == KOVALA) == gorur

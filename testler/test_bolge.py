"""Bölge geçişi: kapalı sınır su gibi davranır, açıkken hiçbir etkisi yoktur."""
import numpy as np
import pytest

import config as c
from sim.ada import CAYIR, COL
from sim.canlilar import OTCUL
from sim.demet import ETE, KAC, KOVALA, YONCA
from sim.dunya import Dunya


def kos(d, saniye):
    for _ in range(round(saniye / c.ADIM_SURESI)):
        d.adim()


def sinirda(otcul, etcil, gecis, ara=60):
    """Çöl-çayır sınırının iki yanında, sudan ve ağaçtan uzak iki nokta: (dünya, çöldeki, çayırdaki)."""
    d = Dunya(21, otcul=otcul, etcil=etcil, gecis=gecis)
    a, k = d.ada, d.canlilar
    yakin = (abs(a.sinir_mesafe[COL]) < a.hucre) & (a.sinir_mesafe[0] < -400)
    s, u = np.unravel_index(np.where(yakin, a.su_mesafe, 0).argmax(), a.sekil)
    gy, gx = (np.gradient(a.sinir_mesafe[COL], axis=e)[s, u] for e in (0, 1))
    n = np.array([gx, gy]) / np.hypot(gx, gy)
    m = np.array([u + 0.5, s + 0.5]) * a.hucre
    col, cayir = m + n * ara, m - n * ara
    assert a.bolge_no(*col) == COL and a.bolge_no(*cayir) == CAYIR
    k.su[:], k.yas[:], k.ureme_bekle[:] = 1.0, 0.0, 1e9
    k.enerji[:] = 0.4 * k.enerji_kap
    d.yonca.boy[:] = 0
    return d, col, cayir


def koy(d, i, yer, hedef):
    """i. canlıyı `yer`e, yüzü `hedef`e dönük koyar."""
    k = d.canlilar
    (k.x[i], k.y[i]), k.yon[i] = yer, np.arctan2(hedef[1] - yer[1], hedef[0] - yer[0])
    if not d.gecis_acik:
        k.kat[i] = 1 + d.ada.bolge_no(*yer)
    d._izgarayi_kur()


def test_kapaliyken_kimse_gecemez_yavrular_da():
    d = Dunya(3003, gecis=False)
    k = d.canlilar
    bolge = dict(zip(k.kimlik.tolist(), k.kat.tolist()))
    for _ in range(90):
        kos(d, 2)
        y = np.flatnonzero(k.yasiyor)
        assert (1 + d.ada.bolge_no(k.x[y], k.y[y]) == k.kat[y]).all()
        assert d.ada.suya_uzaklik(k.x[y], k.y[y]).min() > 0
        for i in y:
            assert bolge.setdefault(int(k.kimlik[i]), bolge.get(int(k.ebeveyn[i]))) == k.kat[i]
    assert d.dogumlar[OTCUL] > 100


def test_acikken_gecerler_kapatinca_oldugu_yerde_kalir():
    d = Dunya(7, gecis=True)
    k = d.canlilar
    ilk = dict(zip(k.kimlik.tolist(), d.ada.bolge_no(k.x, k.y).tolist()))
    kos(d, 40)
    y = np.flatnonzero(k.yasiyor)
    simdi = d.ada.bolge_no(k.x[y], k.y[y])
    assert sum(ilk.get(int(n), b) != b for n, b in zip(k.kimlik[y], simdi)) > 10
    x = k.x.copy()
    d.gecisi_sec(False)
    assert np.array_equal(k.x, x) and np.array_equal(d.bolgeler()[y], simdi)       # kimse ışınlanmaz
    kos(d, 20)
    kalan = y[k.yasiyor[y] & (k.yavru[y] >= 0)]
    assert np.array_equal(d.bolgeler()[kalan], d.ada.bolge_no(k.x[kalan], k.y[kalan]))
    d.gecisi_sec(True)
    assert (k.kat == 0).all()


@pytest.mark.parametrize("gecis", (True, False))
def test_sinirin_otesindeki_av_ve_avci(gecis):
    d, col, cayir = sinirda(1, 1, gecis)
    koy(d, 0, cayir, col)
    koy(d, 1, col, cayir)
    kos(d, 0.1)
    k = d.canlilar
    assert (k.niyet[0] == KAC) == gecis and (k.niyet[1] == KOVALA) == gecis
    if not gecis:
        k.enerji[1] = 0.1 * k.enerji_kap[1]
        kos(d, 20)
        assert k.yasiyor[0] and k.can[0] == pytest.approx(k.can_kap[0])


@pytest.mark.parametrize("gecis", (True, False))
def test_sinirin_otesindeki_yonca_ve_et(gecis):
    d, col, cayir = sinirda(1, 0, gecis)
    koy(d, 0, cayir, col)
    n = int(np.hypot(d.yonca.x - col[0], d.yonca.y - col[1]).argmin())
    d.yonca.boy[n] = 1
    kos(d, 0.1)
    k = d.canlilar
    assert (k.niyet[0] == YONCA and k.hedef[0] == n) == gecis
    d, col, cayir = sinirda(0, 1, gecis)
    koy(d, 0, cayir, col)
    d.etler.ekle(*col, 60.0, -1, 1 + COL)
    kos(d, 0.1)
    assert (d.canlilar.niyet[0] == ETE and d.canlilar.hedef[0] == 0) == gecis


def test_ortadaki_golden_her_bolge_kendi_kiyisindan_icer():
    d = Dunya(21, otcul=3, etcil=0, gecis=False)
    k, a, g = d.canlilar, d.ada, d.ada.goller[0]
    k.yas[:], k.ureme_bekle[:], k.enerji[:] = 0, 1e9, k.enerji_kap
    aday = np.arange(a.kara.size).reshape(a.sekil)
    for b in range(3):
        uygun = (a.engel[1 + b] > 60) & (a.icme[1 + b] < 110) & (d.agaclar.bosluk(
            (aday % a.sekil[1] + 0.5).ravel() * a.hucre, (aday // a.sekil[1] + 0.5).ravel() * a.hucre
        ).reshape(a.sekil) > 40)
        s, u = np.nonzero(uygun)
        x, y = (u + 0.5) * a.hucre, (s + 0.5) * a.hucre
        i = np.hypot(x - g.x, y - g.y).argmin()
        koy(d, b, (x[i], y[i]), (g.x, g.y))
    k.su[:] = 0.3
    kos(d, 15)
    assert (k.su > 0.8).all()
    assert np.array_equal(a.bolge_no(k.x, k.y), [0, 1, 2])
    assert (np.hypot(k.x - g.x, k.y - g.y) < 500).all()


def test_ortadaki_golun_uc_kiyisi_da_var():
    a = Dunya(5, 1, 1).ada
    g = a.goller[0]
    y, x = np.mgrid[0:a.sekil[0], 0:a.sekil[1]] * a.hucre + a.hucre / 2
    kiyi = (np.hypot(x - g.x, y - g.y) < 400) & (a.su_mesafe > 15) & (a.su_mesafe < 30)
    for b in range(3):
        assert ((a.icme[1 + b] < 35) & kiyi & (a.engel[1 + b] > 15)).sum() > 10


def test_ayni_seed_ayni_sonuc_ve_ozet():
    def bir():
        d = Dunya(11, gecis=False)
        kos(d, 6)
        d.gecisi_sec(True)
        kos(d, 6)
        d.gecisi_sec(False)
        kos(d, 6)
        return d
    a, b = bir(), bir()
    assert a.parmak_izi() == b.parmak_izi()
    sayi, gen = a.bolge_ozeti()
    assert tuple(sayi.sum(axis=1)) == a.sayilar()[:2]
    agirlikli = (gen[:, :, :5] * sayi[:, :, None]).sum(axis=1) / sayi.sum(axis=1)[:, None]
    assert np.allclose(agirlikli, a.gen_ortalamalari()[:, :5])

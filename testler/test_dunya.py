import subprocess
import sys
from pathlib import Path

import numpy as np

import config as c
from sim.canlilar import RENK
from sim.dunya import Dunya
from sim.izgara import Izgara


def kos(seed, adim, **k):
    d = Dunya(seed, **k)
    for _ in range(adim):
        d.adim()
    return d


def test_ayni_seed_ayni_sonuc():
    a, b = kos(11, 400), kos(11, 400)
    assert a.parmak_izi() == b.parmak_izi()
    assert a.parmak_izi() != kos(12, 400).parmak_izi()


def test_cekirdek_pygame_yuklemez():
    kod = "import sys; from sim.dunya import Dunya; Dunya(1).adim(); assert 'pygame' not in sys.modules"
    subprocess.run([sys.executable, "-c", kod], check=True, cwd=Path(__file__).parent.parent)


def test_baslangicta_herkes_ayni():
    k = Dunya(3).canlilar
    assert (np.bincount(k.tur) == [c.BASLANGIC_OTCUL, c.BASLANGIC_ETCIL]).all()
    for t in (0, 1):
        assert (np.ptp(k.genler[k.tur == t], axis=0) == 0).all()


def test_kimse_suya_girmez_ve_takilip_kalmaz():
    d = Dunya(5, otcul=2700, etcil=300)
    d.genleri_dagit()
    k = d.canlilar
    for _ in range(20):
        duran = np.zeros(len(k), int)
        for _ in range(300):
            d.adim()
            duran = np.pad(duran, (0, len(k) - duran.size))     # doğumla dizi büyüyebilir
            duran += k.yasiyor & ~k.mesgul & (np.hypot(k.x - k.eski_x, k.y - k.eski_y) < 0.02)
        y = k.yasiyor
        assert d.ada.suya_uzaklik(k.x[y], k.y[y]).min() > 0
        assert (duran[y] > 150).mean() < 0.005      # yemeden içmeden yarı süre duran yok gibi
    # G ile ağaç arasında aniden büyüyenler de zamanla çıkmış olmalı.
    assert (d.agaclar.bosluk(k.x[y], k.y[y]) < 0.95 * k.yaricap[y]).sum() <= 1


def test_kimse_agaca_girmez():               # yavrular doğup büyürken de
    d = Dunya(8)
    k = d.canlilar
    for _ in range(1500):
        d.adim()
        if d.adim_no % 50 == 0:
            y = k.yasiyor
            assert (d.agaclar.bosluk(k.x[y], k.y[y]) > 0.98 * k.yaricap[y]).all()


def test_yonca_kapasiteyi_gecmez_ve_yogunluk_sirasi():
    d = Dunya(4, otcul=0, etcil=0)
    onceki = d.yonca.sayi.sum()
    for _ in range(1200):
        d.yonca.guncelle(d._rng_yonca, 0.5)
        assert (d.yonca.sayi <= d.yonca.kapasite).all()
    orman, col, cayir = d.yonca.sayi
    assert orman > cayir > col and d.yonca.sayi.sum() > onceki
    dolu = d.yonca.dolu
    assert d.ada.suya_uzaklik(d.yonca.x[dolu], d.yonca.y[dolu]).min() > 0


def test_izgara_hepsine_bakmakla_ayni():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(0, c.DUNYA_EN, 3000), rng.uniform(0, c.DUNYA_BOY, 3000)
    g = Izgara()
    g.kur(x, y)
    for px, py, r in rng.uniform([-100, -100, 1], [c.DUNYA_EN, c.DUNYA_BOY, 900], (200, 3)):
        beklenen = np.flatnonzero((x - px) ** 2 + (y - py) ** 2 <= r * r)
        assert np.array_equal(np.sort(g.yakinlar(px, py, r)), beklenen)


def test_gen_testi_geri_alinir():
    d = Dunya(6)
    ilk = d.canlilar.genler.copy()
    d.genleri_dagit()
    assert (np.std(d.canlilar.genler[:, :RENK], axis=0) > 0.2).all()
    d.genleri_sifirla()
    assert np.array_equal(d.canlilar.genler, ilk)

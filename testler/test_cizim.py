import numpy as np
import pygame
import pytest

import config as c
from cizim.canli_cizim import beden_olculeri
from cizim.kamera import Kamera
from cizim.uygulama import Uygulama
from sim.canlilar import BOYUT, GORME, HIZ
from sim.dunya import Dunya


def beden(gen, deger):
    g = np.array([c.OTCUL_GENLER])
    g[0, gen] = deger
    r = np.array([c.YARICAP[0]]) * g[:, BOYUT]
    return [float(v[0]) for v in beden_olculeri(np.array([0]), g, r)]


def test_genler_bedene_yansir():
    boy0, en0, goz0 = beden(BOYUT, 1)
    boy, en, goz = beden(BOYUT, 1.5)
    assert boy > boy0 and en > en0
    boy, en, goz = beden(HIZ, 1.5)
    assert boy > boy0 and en < en0
    boy, en, goz = beden(GORME, 1.5)
    assert goz > goz0 and (boy, en) == (boy0, en0)


def test_kamera():
    k = Kamera(1480, 1200)
    assert np.allclose(k.dunyaya(*k.ekrana(4100, 3300)), (4100, 3300))
    once = k.dunyaya(300, 200)
    k.yakinlas(3, 300, 200)
    for _ in range(200):
        k.guncelle(1 / 60)
    assert np.allclose(k.dunyaya(300, 200), once, atol=1.5)        # imlecin altı yerinde kalır
    k.yakinlas(-50, 300, 200)
    for _ in range(300):
        k.guncelle(1 / 60)
    x0, y0 = k.dunyaya(0, 0)
    x1, y1 = k.dunyaya(1480, 1200)
    assert x0 <= 1 and y0 <= 1 and x1 >= c.DUNYA_EN - 1 and y1 >= c.DUNYA_BOY - 1


@pytest.fixture(scope="module")
def uyg():
    return Uygulama(9, tam_ekran=False)


def tikla(u, yer):
    for tip in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        u.olay(pygame.Event(tip, button=1, pos=yer))


def test_cizim_simulasyonu_degistirmez(uyg):
    uyg.hiz_sec(5)
    for i in range(80):
        uyg.kare(1 / 60 if i % 3 else 1 / 35)
    d = Dunya(9)
    for _ in range(uyg.dunya.adim_no):
        d.adim()
    assert uyg.dunya.adim_no > 100
    assert d.parmak_izi() == uyg.dunya.parmak_izi()


def test_tikla_takip_surukle_birak(uyg):
    uyg.hiz_sec(1)
    k = uyg.dunya.canlilar
    i = int(np.hypot(k.x - 3000, k.y - 3000).argmin())
    uyg.kam.git(k.x[i], k.y[i])
    yer = tuple(int(v) for v in uyg.kam.ekrana(k.x[i], k.y[i]))
    tikla(uyg, yer)
    assert uyg.takip is not None
    for _ in range(120):
        uyg.kare(1 / 60)
    t = uyg.takip
    assert np.hypot(uyg.kam.x - k.x[t], uyg.kam.y - k.y[t]) < 15
    uyg.olay(pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(900, 500)))
    x = uyg.kam.x
    uyg.olay(pygame.Event(pygame.MOUSEMOTION, pos=(860, 500), rel=(-40, 0), buttons=(1, 0, 0)))
    uyg.olay(pygame.Event(pygame.MOUSEBUTTONUP, button=1, pos=(860, 500)))
    assert uyg.takip is None and uyg.kam.x - x == pytest.approx(40 / uyg.kam.zoom, abs=1)


def test_mini_harita_ve_dugmeler(uyg):
    a = uyg.mini.alan
    tikla(uyg, (a.x + a.w // 4, a.y + a.h // 2))
    assert uyg.kam.x == pytest.approx(c.DUNYA_EN / 4, abs=30)
    for h in c.HIZLAR:
        tikla(uyg, uyg.panel.dugmeler[h].center)
        assert uyg.hiz == h
    uyg._tus(pygame.K_SPACE)
    n = uyg.dunya.adim_no
    uyg.kare(0.1)
    assert uyg.hiz == 0 and uyg.dunya.adim_no == n
    uyg._tus(pygame.K_SPACE)
    assert uyg.hiz == 20


def test_bolge_gecisi_dugme_tus_ve_tablo(uyg):
    d = uyg.dunya
    assert d.gecis_acik == c.BOLGE_GECISI_ACIK
    tikla(uyg, uyg.panel.gecis.center)
    assert not d.gecis_acik
    zoom = uyg.kam.zoom
    uyg._tus(pygame.K_TAB)
    for z in (0.2, 1):                                  # sınır çizgisi ve bölge tablosu
        uyg.kam.zoom = uyg.kam.hedef_zoom = z
        uyg.kam.git(c.DUNYA_EN / 2, c.DUNYA_BOY / 2)
        uyg.kare(1 / 60)
        piksel = pygame.surfarray.array3d(uyg.ekran)[:int(uyg.kam.en)]
        assert (piksel == c.RENK_SINIR).all(axis=2).sum() > 100
    uyg.panel.kaydir(-100)
    assert uyg.panel._kayma == uyg.panel._en_cok_kayma > 0      # küçük pencerede kayar
    uyg.kare(1 / 60)
    uyg.panel.kaydir(100)
    assert uyg.panel._kayma == 0
    uyg._tus(pygame.K_TAB)
    uyg._tus(pygame.K_s)
    assert d.gecis_acik
    uyg.kare(1 / 60)
    piksel = pygame.surfarray.array3d(uyg.ekran)[:int(uyg.kam.en)]
    assert not (piksel == c.RENK_SINIR).all(axis=2).any()
    uyg.kam.zoom = uyg.kam.hedef_zoom = zoom


def test_takip_edilenin_yeri_yavruya_gecince_birakir(uyg):
    k = uyg.dunya.canlilar
    i = int(np.flatnonzero(k.yasiyor)[0])
    uyg.takip, uyg._takip_kimlik, uyg._takip_turu = i, int(k.kimlik[i]), "otçul"
    uyg._takibi_denetle()
    assert uyg.takip == i
    uyg.dunya._oldur(i, 1)
    while not k.yasiyor[i]:
        k.bol(np.random.default_rng(0), i + 1, np.random.default_rng(1))
    uyg._takibi_denetle()
    assert uyg.takip is None and "avlandı" in uyg._takip_notu


@pytest.mark.parametrize("zoom", (0.3, 1, 3))
def test_bolunen_canli_cizilir(uyg, zoom):
    k = uyg.dunya.canlilar
    no = [int(np.flatnonzero(k.yasiyor & (k.tur == t))[0]) for t in (0, 1)]
    uyg.hiz_sec(0)
    uyg.kam.zoom = uyg.kam.hedef_zoom = zoom
    for kalan in np.linspace(c.BOLUNME_SURESI, 0.01, 7):
        for i in no:
            k.bolunme[i] = kalan
            uyg.kam.git(k.x[i], k.y[i])
            uyg.kare(1 / 60)
    k.bolunme[no] = 0

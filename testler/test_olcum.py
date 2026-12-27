"""4. aşama: geçmiş kaydı, etin kaynağı, inceleme kartı ve grafikler."""
import numpy as np
import pygame
import pytest

import config as c
from cizim.grafik import yuvarla_yukari
from cizim.uygulama import Uygulama
from sim.canlilar import ETCIL, OTCUL, RENK
from sim.dunya import Dunya
from test_cizim import tikla
from test_kurallar import kos, sahne, yerlestir


# --- Geçmiş ---
def test_gecmis_bastan_bugune_uzanir_ve_sinirli_kalir(monkeypatch):
    monkeypatch.setattr(c, "GECMIS_EN_COK", 20)
    monkeypatch.setattr(c, "GECMIS_ARALIK", 5)
    d = Dunya(3, otcul=50, etcil=5)
    beklenen = {0.0: d.sayilar()}
    for _ in range(1000):
        d.adim()
        beklenen[d.sure] = d.sayilar()
    g = d.gecmis
    assert 10 <= len(g) <= 20 and len(g.sure) == len(g.sayilar) == len(g.genler)
    assert g.sure[0] == 0 and d.sure - g.sure[-1] <= g.aralik * c.ADIM_SURESI
    assert np.allclose(np.diff(g.sure), g.aralik * c.ADIM_SURESI)       # aralıklar eşit
    assert all(tuple(s) == beklenen[t] for t, s in zip(g.sure, g.sayilar))


def test_gen_ortalamalari_ve_biten_tur():
    d = Dunya(3, otcul=2, etcil=1)
    k = d.canlilar
    k.genler[:2, 0] = 1.0, 2.0
    k.genler[:2, RENK] = 350, 20                # çember üstünde ortası 5
    ort = d.gen_ortalamalari()
    assert ort[OTCUL, 0] == pytest.approx(1.5) and ort[OTCUL, RENK] == pytest.approx(5)
    d._oldur(2, 2)
    assert np.isnan(d.gen_ortalamalari()[ETCIL]).all()


# --- Etin kaynağı ---
def test_kendi_avi_ile_buldugu_et_ayri_sayilir():
    d, k, x, y = sahne(1, 2, tok=False)
    yerlestir(d, 0, x + 60, y)
    yerlestir(d, 1, x, y)
    yerlestir(d, 2, x + 60, y + 150, -np.pi / 2)        # avı görür, ete sonradan gelir
    k.isirik_bekle[2] = 1e9                             # ısıramaz, yalnızca leş yiyebilir
    kos(d, 12)
    assert d.olumler[OTCUL, 1] == 1
    assert k.av_enerjisi[1] > 0 and k.les_enerjisi[1] == 0
    assert k.les_enerjisi[2] > 0 and k.av_enerjisi[2] == 0


def test_avlanmadan_olenin_eti_kimsenin_avi_degil():
    d, k, x, y = sahne(1, 1, tok=False)
    yerlestir(d, 0, x + 60, y)
    d._oldur(0, 4)
    kos(d, 6)
    assert k.les_enerjisi[1] > 0 and k.av_enerjisi[1] == 0


# --- Ekran ---
@pytest.fixture(scope="module")
def uyg():
    u = Uygulama(9, tam_ekran=False)
    for _ in range(2400):
        u.dunya.adim()
    u.kare(1 / 60)
    return u


@pytest.mark.parametrize("n, ust", [(0, 4), (4, 4), (74, 80), (740, 800), (1000, 1000), (1001, 1500)])
def test_eksen_ucu(n, ust):
    assert yuvarla_yukari(n) == ust


def test_tiklayinca_kart_acilir_kapaninca_birakir(uyg):
    uyg.hiz_sec(0) if uyg.hiz else None
    k = uyg.dunya.canlilar
    for tur in (OTCUL, ETCIL):
        i = int(np.flatnonzero(k.yasiyor & (k.tur == tur))[0])
        uyg.takip = None
        uyg.kam.zoom = uyg.kam.hedef_zoom = 3
        uyg.kam.git(k.x[i], k.y[i])
        uyg.kare(1 / 60)
        assert not uyg.kartlar.alan.w
        tikla(uyg, tuple(int(v) for v in uyg.kam.ekrana(k.x[i], k.y[i])))
        uyg.kare(1 / 60)
        assert uyg.takip is not None and uyg.kartlar.alan.w
        kart = uyg.kartlar.alan
        assert not kart.colliderect(uyg.mini.alan)
        t = uyg.takip
        tikla(uyg, kart.center)                         # karta tıklamak takibi bozmaz
        assert uyg.takip == t
        tikla(uyg, uyg.kartlar.kapat.center)
        uyg.kare(1 / 60)
        assert uyg.takip is None and not uyg.kartlar.alan.w


def test_sekmeler_ve_grafik_ipucu(uyg, monkeypatch):
    assert uyg.panel.sekme == 0
    uyg.kare(1 / 60)
    p = uyg.panel.alan
    uzak = pygame.image.tobytes(uyg.ekran.subsurface(p), "RGB")
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (p.x + 200, 180))
    uyg.kare(1 / 60)
    assert pygame.image.tobytes(uyg.ekran.subsurface(p), "RGB") != uzak
    tikla(uyg, uyg.panel.sekmeler[1].center)
    assert uyg.panel.sekme == 1
    uyg.kare(1 / 60)
    uyg._tus(pygame.K_TAB)
    assert uyg.panel.sekme == 0


def test_tur_bitince_grafik_ve_kart_calisir(uyg):
    k = uyg.dunya.canlilar
    for i in np.flatnonzero(k.yasiyor & (k.tur == ETCIL)):
        uyg.dunya._oldur(int(i), 2)
    for _ in range(90):
        uyg.dunya.adim()
    uyg.kare(1 / 60)
    assert np.isnan(uyg.dunya.gecmis.genler[-1, ETCIL]).all()

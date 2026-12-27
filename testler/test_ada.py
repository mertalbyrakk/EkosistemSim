import numpy as np
import pytest

import config as c
from sim.ada import Ada
from sim.alan import baglantili


@pytest.fixture(scope="module", params=[1, 2, 3, 4, 5, 6])
def ada(request):
    return Ada(np.random.default_rng(request.param))


def test_bolgeler_esit(ada):
    alan = np.array([(ada.kara & (ada.bolge == b)).sum() for b in range(3)])
    assert np.allclose(alan / alan.sum(), 1 / 3, atol=0.002)


def test_her_bolge_tek_buyuk_parca(ada):
    for b in range(3):
        # Göller parçayı bölmüş sayılmasın diye yalnızca denize göre bak.
        m = (ada.deniz_mesafe > 0) & (ada.bolge == b)
        kalan, en_buyuk = m.copy(), 0
        while kalan.sum() > en_buyuk:
            y, x = np.argwhere(kalan)[len(np.argwhere(kalan)) // 2]
            parca = baglantili(kalan, y, x)
            en_buyuk = max(en_buyuk, parca.sum())
            kalan &= ~parca
        assert en_buyuk / m.sum() > 0.97


def test_ucu_ortada_bulusur_ve_orada_gol_var(ada):
    s, k = ada.sekil[0] // 2, ada.sekil[1] // 2
    assert set(np.unique(ada.bolge[s - 5:s + 5, k - 5:k + 5])) == {0, 1, 2}
    assert ada.su_mesafe[s, k] < 0 < ada.deniz_mesafe[s, k]


def test_her_bolgede_iki_gol(ada):
    assert sorted(g.bolge for g in ada.goller) == [-1, 0, 0, 1, 1, 2, 2]
    for g in ada.goller[1:]:
        s, k = int(g.y / ada.hucre), int(g.x / ada.hucre)
        assert ada.gol_mesafe[s, k] < 0 and ada.bolge[s, k] == g.bolge


def test_dunyanin_kenari_deniz_ve_ada_tek_parca(ada):
    for kenar in (ada.kara[0], ada.kara[-1], ada.kara[:, 0], ada.kara[:, -1]):
        assert not kenar.any()
    kara = ada.deniz_mesafe > 0
    assert baglantili(kara, ada.sekil[0] // 2, ada.sekil[1] // 2).sum() / kara.sum() > 0.999
    assert 0.45 < kara.mean() < 0.75


def test_gorus_ormanda_kisa(ada):
    orman = ada.agirlik[0] > 0.99
    assert np.allclose(ada.gorus_carpani[orman], c.BOLGE_GORUS_CARPANI[0], atol=0.02)

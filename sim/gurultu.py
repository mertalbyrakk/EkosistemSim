"""Yumuşak rastgele desen (değer gürültüsü)."""
import numpy as np


def _eksen(uzunluk, hucre, dalga):
    t = (np.arange(uzunluk) + 0.5) * hucre / dalga
    i = t.astype(np.int64)
    f = t - i
    return i, f * f * f * (f * (f * 6 - 15) + 10)


def gurultu(rng, sekil, hucre, dalga):
    """[-1, 1] arası, verilen dalga boyunda 2B desen."""
    boy, en = sekil
    iy, fy = _eksen(boy, hucre, dalga)
    ix, fx = _eksen(en, hucre, dalga)
    k = rng.uniform(-1, 1, (iy[-1] + 2, ix[-1] + 2))
    satir = k[:, ix] * (1 - fx) + k[:, ix + 1] * fx
    return satir[iy] * (1 - fy)[:, None] + satir[iy + 1] * fy[:, None]


def katmanli(rng, sekil, hucre, katmanlar):
    """(dalga boyu, genlik) listesindeki desenlerin toplamı."""
    toplam = np.zeros(sekil)
    for dalga, genlik in katmanlar:
        toplam += genlik * gurultu(rng, sekil, hucre, dalga)
    return toplam

"""Uzamsal ızgara: bir noktanın çevresindeki canlıları hepsine bakmadan bulur."""
import numpy as np
from numba import njit

import config as c
from sim.demet import IzgaraD


@njit(cache=True)
def _kur(x, y, var, hucre, sutun, satir):
    n = x.size
    bas = np.zeros(sutun * satir + 1, np.int64)
    kod = np.empty(n, np.int64)
    for i in range(n):
        if not var[i]:
            continue
        a = min(max(int(x[i] / hucre), 0), sutun - 1)
        b = min(max(int(y[i] / hucre), 0), satir - 1)
        kod[i] = b * sutun + a
        bas[kod[i] + 1] += 1
    for k in range(sutun * satir):
        bas[k + 1] += bas[k]
    yer = bas[:-1].copy()
    sirali = np.empty(bas[-1], np.int64)
    for i in range(n):
        if not var[i]:
            continue
        sirali[yer[kod[i]]] = i
        yer[kod[i]] += 1
    return bas, sirali


@njit(cache=True)
def _yakinlar(x, y, bas, sirali, hucre, sutun, satir, px, py, r):
    sonuc = np.empty(sirali.size, np.int64)
    n = 0
    a0, a1 = max(int((px - r) // hucre), 0), min(int((px + r) // hucre), sutun - 1)
    b0, b1 = max(int((py - r) // hucre), 0), min(int((py + r) // hucre), satir - 1)
    for b in range(b0, b1 + 1):
        for a in range(a0, a1 + 1):
            k = b * sutun + a
            for s in range(bas[k], bas[k + 1]):
                i = sirali[s]
                if (x[i] - px) ** 2 + (y[i] - py) ** 2 <= r * r:
                    sonuc[n] = i
                    n += 1
    return sonuc[:n]


class Izgara:
    def __init__(self):
        self.hucre = float(c.IZGARA_HUCRE)
        self.sutun = int(np.ceil(c.DUNYA_EN / self.hucre))
        self.satir = int(np.ceil(c.DUNYA_BOY / self.hucre))

    def kur(self, x, y, var=None):
        """`var`: hesaba katılacaklar (ölüler ızgaraya girmez)."""
        if var is None:
            var = np.ones(x.size, np.bool_)
        self._x, self._y = x, y
        self._bas, self._sirali = _kur(x, y, var, self.hucre, self.sutun, self.satir)
        self.demet = IzgaraD(self._bas, self._sirali, self.hucre, self.sutun, self.satir)

    def yakinlar(self, px, py, r):
        return _yakinlar(self._x, self._y, self._bas, self._sirali, self.hucre,
                         self.sutun, self.satir, float(px), float(py), float(r))

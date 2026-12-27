"""Ağaçlar: ormanda geçilmez yuvarlak engeller."""
import numpy as np
from numba import njit

import config as c
from sim.ada import ORMAN


class Agaclar:
    def __init__(self, rng, ada):
        orman = ada.kara & (ada.bolge == ORMAN)
        n = int(orman.sum() * ada.hucre ** 2 / 1e6 * c.AGAC_YOGUNLUK)
        r0, r1 = c.AGAC_YARICAP
        # Bölgesiz adada aynı sayıda ağaç bütün karaya dağılır.
        uygun = np.flatnonzero((ada.bolgesiz | (ada.agirlik[ORMAN] > 0.6))
                               & (ada.su_mesafe > r1 + c.AGAC_KIYI_PAYI))
        satir, sutun = np.divmod(rng.choice(uygun, n * 12), ada.sekil[1])
        adaylar = (np.column_stack([sutun, satir]) + rng.random((n * 12, 2))) * ada.hucre
        yer = _seyrelt(adaylar, float(c.AGAC_ARALIK), n)
        self.x, self.y = yer[:, 0].copy(), yer[:, 1].copy()
        self.r = rng.uniform(r0, r1, len(yer))

        # Hücre listesi: bir noktanın yakınındaki ağaçları hızlı bulmak için.
        self.hucre = float(c.AGAC_HUCRE)
        self.sutun = int(np.ceil(c.DUNYA_EN / self.hucre))
        self.satir = int(np.ceil(c.DUNYA_BOY / self.hucre))
        kod = (self.y / self.hucre).astype(int) * self.sutun + (self.x / self.hucre).astype(int)
        sira = np.argsort(kod, kind="stable")
        self.x, self.y, self.r = self.x[sira], self.y[sira], self.r[sira]
        self.bas = np.searchsorted(kod[sira], np.arange(self.sutun * self.satir + 1))

    def __len__(self):
        return self.r.size

    def bosluk(self, xs, ys):
        """Her noktanın en yakın ağaç kenarına uzaklığı (ağacın içi eksi)."""
        return _bosluk(np.asarray(xs, float), np.asarray(ys, float), self.x, self.y, self.r)


@njit(cache=True)
def _seyrelt(adaylar, aralik, n):
    alinan = np.empty((n, 2))
    m = 0
    for a in adaylar:
        uygun = True
        for j in range(m):
            if (alinan[j, 0] - a[0]) ** 2 + (alinan[j, 1] - a[1]) ** 2 < aralik ** 2:
                uygun = False
                break
        if uygun:
            alinan[m] = a
            m += 1
            if m == n:
                break
    return alinan[:m]


@njit(cache=True)
def _bosluk(xs, ys, ax, ay, ar):
    sonuc = np.full(xs.size, 1e9)
    for i in range(xs.size):
        for j in range(ar.size):
            sonuc[i] = min(sonuc[i], np.hypot(ax[j] - xs[i], ay[j] - ys[i]) - ar[j])
    return sonuc

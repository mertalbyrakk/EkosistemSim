"""Et: ölen canlının yerinde belirir, yenir ya da çürüyüp toprağı besler."""
import numpy as np

import config as c
from sim.demet import EtD


class Etler:
    def __init__(self, yer=256):
        self.x, self.y = np.zeros(yer), np.zeros(yer)
        self.enerji, self.ilk = np.zeros(yer), np.ones(yer)     # enerji 0: boş yer
        self.avci = np.full(yer, -1)            # avlayanın kimliği, avlanmadan öldüyse -1
        self.kat = np.zeros(yer, np.int64)      # 1 + düştüğü bölge
        self._demetle()

    def _demetle(self):
        self.demet = EtD(self.x, self.y, self.enerji, self.avci, self.kat)

    def ekle(self, x, y, enerji, avci=-1, kat=0):
        bos = np.flatnonzero(self.enerji <= 0)
        if not bos.size:
            n = self.x.size
            for ad in ("x", "y", "enerji", "ilk", "avci", "kat"):
                a = getattr(self, ad)
                setattr(self, ad, np.concatenate([a, np.zeros(n, a.dtype)]))
            self._demetle()
            bos = [n]
        i = bos[0]
        self.x[i], self.y[i], self.enerji[i], self.ilk[i] = x, y, enerji, enerji
        self.avci[i], self.kat[i] = avci, kat

    def curut(self, dt):
        """Her et sabit sürede tümüyle çürür. (yer numaraları, çürüyen enerji) döndürür."""
        var = np.flatnonzero(self.enerji > 0)
        giden = np.minimum(self.enerji[var], self.ilk[var] / c.ET_CURUME_SURESI * dt)
        self.enerji[var] -= giden
        self.enerji[self.enerji < 0.01] = 0
        return var, giden

    @property
    def sayi(self):
        return int(np.count_nonzero(self.enerji > 0))

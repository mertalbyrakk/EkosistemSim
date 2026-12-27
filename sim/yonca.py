"""Yonca: her bölgede sınırlı hızda çoğalır ve bölgenin kapasitesini geçmez."""
import numpy as np

import config as c
from sim.demet import YoncaD


class Yonca:
    """Dünya küçük hücrelere bölünür, her hücrede en çok bir yonca bulunur."""

    def __init__(self, rng, ada, agaclar):
        h = c.YONCA_HUCRE
        satir, sutun = np.mgrid[0:c.DUNYA_BOY // h, 0:c.DUNYA_EN // h]
        # Her hücrenin yoncası baştan belli, sabit bir noktada çıkar.
        self.x = (sutun.ravel() + rng.uniform(0.15, 0.85, sutun.size)) * h
        self.y = (satir.ravel() + rng.uniform(0.15, 0.85, sutun.size)) * h
        self.boy = np.zeros(sutun.size)             # 0: boş, 1: tam boy
        self.gubre = np.zeros(sutun.size)           # çürüyen etin bıraktığı ek büyüme
        self.kat = 1 + ada.bolge_no(self.x, self.y)
        self.demet = YoncaD(self.x, self.y, self.boy, self.kat, sutun.shape[1], sutun.shape[0])

        iy = (self.y / ada.hucre).astype(int)
        ix = (self.x / ada.hucre).astype(int)
        # Hücrenin bölgesi geçiş ağırlığına göre seçilir, yoğunluk sınırda yumuşak değişir.
        birikim = np.cumsum(ada.agirlik[:, iy, ix], axis=0)
        self.bolge = np.minimum((rng.random(sutun.size) * birikim[-1] > birikim).sum(axis=0), 2)
        self.bolge[(ada.suya_uzaklik(self.x, self.y) < c.YONCA_KIYI_PAYI)
                   | (agaclar.bosluk(self.x, self.y) < c.YEME_PAYI)] = -1

        self._hucreler = [np.flatnonzero(self.bolge == b) for b in range(3)]
        yogunluk = [np.mean(c.YONCA_KAPASITE)] * 3 if ada.bolgesiz else c.YONCA_KAPASITE
        self.kapasite = [min(int(yogunluk[b] * hc.size * h * h / 1e6), hc.size)
                         for b, hc in enumerate(self._hucreler)]
        for hc, k in zip(self._hucreler, self.kapasite):
            ilk = rng.choice(hc, int(k * c.YONCA_BASLANGIC_ORAN), replace=False)
            self.boy[ilk] = rng.uniform(c.YONCA_FILIZ_BOY, 1, ilk.size)
        self._say()

    def _say(self):
        self.dolu = np.flatnonzero(self.boy > 0)
        self.sayi = np.bincount(self.bolge[self.dolu], minlength=3)

    def guncelle(self, rng, sure):
        self._say()                 # son güncellemeden beri yenenler düşülsün
        hiz = 1 + self.gubre[self.dolu]
        self.boy[self.dolu] = np.minimum(
            self.boy[self.dolu] + sure / c.YONCA_BUYUME_SURESI * hiz, 1)
        for b, (hc, k) in enumerate(zip(self._hucreler, self.kapasite)):
            n = self.sayi[b]
            if n >= k:
                continue
            beklenen = (c.YONCA_COGALMA * n * (1 - n / k) + c.YONCA_TOHUM * (k - n)) * sure
            yeni = min(int(rng.poisson(beklenen)), k - n)
            if yeni:
                bos = hc[self.boy[hc] == 0]
                self.boy[rng.choice(bos, yeni, replace=False)] = c.YONCA_FILIZ_BOY
        self._gubreli_filiz(rng, sure)
        self._say()

    def _gubreli_filiz(self, rng, sure):
        """Et çürüyen yerde ek filiz çıkar, yine bölgenin kapasitesini geçmeden."""
        yer = np.flatnonzero((self.gubre > 0) & (self.boy == 0) & (self.bolge >= 0))
        yer = yer[rng.random(yer.size) < c.GUBRE_TOHUM * self.gubre[yer] * sure]
        self._say()
        for b in range(3):
            self.boy[yer[self.bolge[yer] == b][:self.kapasite[b] - self.sayi[b]]] = c.YONCA_FILIZ_BOY
        self.gubre *= np.exp(-sure / c.GUBRE_SONUM)
        self.gubre[self.gubre < 0.01] = 0

    def besle(self, x, y, enerji):
        """(x, y) çevresini çürüyen et kadar gübreler."""
        h, r = c.YONCA_HUCRE, c.GUBRE_YARICAP
        en, boy = self.demet.sutun, self.demet.satir
        for b in range(max(int((y - r) / h), 0), min(int((y + r) / h), boy - 1) + 1):
            for a in range(max(int((x - r) / h), 0), min(int((x + r) / h), en - 1) + 1):
                n = b * en + a
                if (self.x[n] - x) ** 2 + (self.y[n] - y) ** 2 <= r * r:
                    self.gubre[n] = min(self.gubre[n] + enerji * c.GUBRE_GUCU, c.GUBRE_EN_COK)

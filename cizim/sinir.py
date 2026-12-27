"""Kapalı bölge sınırları: haritada ve mini haritada ince parlak çizgi."""
import numpy as np
import pygame
from numba import njit

import config as c

_ADIM = 2               # kaç ada hücresinde bir bakılır, çizgi pürüzsüz kalır


@njit(cache=True)
def _parcalar(alan, su, hucre, adim):
    """Bölgelerin karada buluştuğu yerdeki kısa çizgiler: [n, (x0, y0, x1, y1)]."""
    sonuc = []
    boy, en = su.shape
    kose = ((0, 0), (0, 1), (1, 1), (1, 0))
    n = np.empty((4, 2))
    for j in range(0, boy - adim, adim):
        for i in range(0, en - adim, adim):
            if min(su[j, i], su[j + adim, i], su[j, i + adim], su[j + adim, i + adim]) <= 0:
                continue
            for a, b in ((0, 1), (0, 2), (1, 2)):
                digeri = 3 - a - b
                if alan[digeri, j, i] > max(alan[a, j, i], alan[b, j, i]):
                    continue
                m = 0
                for t in range(4):              # farkın işaret değiştirdiği kenarlar
                    (y0, x0), (y1, x1) = kose[t], kose[(t + 1) % 4]
                    ja, ia, jb, ib = j + y0 * adim, i + x0 * adim, j + y1 * adim, i + x1 * adim
                    f0 = alan[a, ja, ia] - alan[b, ja, ia]
                    f1 = alan[a, jb, ib] - alan[b, jb, ib]
                    if (f0 > 0) != (f1 > 0):
                        p = f0 / (f0 - f1)
                        n[m] = (ia + (ib - ia) * p + 0.5) * hucre, (ja + (jb - ja) * p + 0.5) * hucre
                        m += 1
                if m == 2:
                    sonuc.append((n[0, 0], n[0, 1], n[1, 0], n[1, 1]))
    return sonuc


class Sinir:
    def __init__(self, ada):
        self.parca = np.array(_parcalar(ada.sinir_mesafe, ada.su_mesafe, float(ada.hucre), _ADIM)).reshape(-1, 4)

    def ciz(self, ekran, kam):
        p = self.parca * kam.zoom - (kam.kx, kam.ky, kam.kx, kam.ky)
        gorunen = ((np.maximum(p[:, 0], p[:, 2]) > 0) & (np.minimum(p[:, 0], p[:, 2]) < kam.en)
                   & (np.maximum(p[:, 1], p[:, 3]) > 0) & (np.minimum(p[:, 1], p[:, 3]) < kam.boy))
        p = p[gorunen].tolist()
        for x0, y0, x1, y1 in p:
            pygame.draw.line(ekran, c.RENK_SINIR_KENAR, (x0, y0), (x1, y1), 5)
        for x0, y0, x1, y1 in p:
            pygame.draw.line(ekran, c.RENK_SINIR, (x0, y0), (x1, y1), 2)

    def ciz_mini(self, yuzey, olcek):
        for x0, y0, x1, y1 in (self.parca * olcek).tolist():
            pygame.draw.line(yuzey, c.RENK_SINIR, (x0, y0), (x1, y1))

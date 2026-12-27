"""Sol alttaki mini harita: canlılar nokta, bakılan yer çerçeve, tıklayınca oraya gider."""
import numpy as np
import pygame

import config as c
from sim.canlilar import ETCIL


class MiniHarita:
    def __init__(self, zemin, sinir):
        self.en = c.MINI_EN
        self.boy = round(c.MINI_EN * c.DUNYA_BOY / c.DUNYA_EN)
        self.olcek = self.en / c.DUNYA_EN
        self._zemin = zemin.kucuk((self.en, self.boy)).convert()
        self._yuzey = self._zemin.copy()
        self._sinirli = self._zemin.copy()          # kapalı bölge sınırları çizili kopya
        sinir.ciz_mini(self._sinirli, self.olcek)
        self._renk = [self._zemin.map_rgb(r) for r in (c.RENK_NOKTA_OTCUL, c.RENK_NOKTA_ETCIL)]
        self.yerlestir(self.boy + 2 * c.MINI_KENAR)

    def yerlestir(self, ekran_boy):
        self.alan = pygame.Rect(c.MINI_KENAR, ekran_boy - c.MINI_KENAR - self.boy, self.en, self.boy)

    def dunyaya(self, sx, sy):
        return (sx - self.alan.x) / self.olcek, (sy - self.alan.y) / self.olcek

    def ciz(self, ekran, kam, k, sinirli=False):
        y = self._yuzey
        y.blit(self._sinirli if sinirli else self._zemin, (0, 0))
        mx = np.clip((k.x * self.olcek).astype(int), 0, self.en - 2)
        my = np.clip((k.y * self.olcek).astype(int), 0, self.boy - 2)
        piksel = pygame.surfarray.pixels2d(y)
        for tur, renk in enumerate(self._renk):
            s = k.yasiyor & (k.tur == tur)
            piksel[mx[s], my[s]] = renk
            if tur == ETCIL:        # sayıca az, seçilsin diye iri nokta
                piksel[mx[s] + 1, my[s]] = piksel[mx[s], my[s] + 1] = renk
                piksel[mx[s] + 1, my[s] + 1] = renk
        del piksel

        x0, y0 = kam.dunyaya(0, 0)
        x1, y1 = kam.dunyaya(kam.en, kam.boy)
        cerceve = pygame.Rect(x0 * self.olcek, y0 * self.olcek,
                              (x1 - x0) * self.olcek, (y1 - y0) * self.olcek)
        pygame.draw.rect(y, (255, 255, 255), cerceve.clip(y.get_rect()), 2)
        ekran.blit(y, self.alan)
        pygame.draw.rect(ekran, c.RENK_MINI_KENAR, self.alan.inflate(4, 4), 2, border_radius=8)

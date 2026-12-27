"""Harita zemini: bir kez çizilip saklanır, her karede yalnızca görünen parçası kopyalanır."""
import math

import numpy as np
import pygame
from numba import njit, prange

import config as c
from sim.alan import ornek


@njit(cache=True, inline="always")
def _gecis(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


@njit(cache=True, inline="always")
def _leke(kafes, dalga, x, y):
    u, v = x / dalga, y / dalga
    i, j = int(u), int(v)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    return ((kafes[j, i] * (1 - fu) + kafes[j, i + 1] * fu) * (1 - fv)
            + (kafes[j + 1, i] * (1 - fu) + kafes[j + 1, i + 1] * fu) * fv)


@njit(cache=True, parallel=True)
def _boya(hedef, deniz, gol, agirlik, hucre, k0, k1, k2, leke, bolge_renk,
          derin, sig, kum, kumsal, sig_en, gol_kum, gol_sig):
    boy, en = hedef.shape
    for py in prange(boy):
        y = py + 0.5
        for px in range(en):
            x = px + 0.5
            dd = ornek(deniz, hucre, x, y)
            dg = ornek(gol, hucre, x, y)
            n0 = _leke(k0, leke[0, 0], x, y)
            kara = _gecis(-0.8, 0.8, min(dd, dg))
            r = g = b = 0.0
            if kara > 0:
                isik = 1 + n0 * leke[0, 1] + _leke(k1, leke[1, 0], x, y) * leke[1, 1] \
                    + _leke(k2, leke[2, 0], x, y) * leke[2, 1]
                top = 0.0
                for m in range(3):
                    w = ornek(agirlik[m], hucre, x, y)
                    top += w
                    r += w * bolge_renk[m, 0]
                    g += w * bolge_renk[m, 1]
                    b += w * bolge_renk[m, 2]
                r, g, b = r / top * isik, g / top * isik, b / top * isik
                en_kum = kumsal * (1 + 0.45 * n0)
                s = max(1 - _gecis(en_kum * 0.45, en_kum, dd),
                        1 - _gecis(gol_kum * 0.5, gol_kum, dg))
                r += (kum[0] - r) * s
                g += (kum[1] - g) * s
                b += (kum[2] - b) * s
            if kara < 1:
                if dg < dd:         # göl
                    s = 1 - _gecis(0.0, gol_sig, -dg)
                else:               # deniz, dünyanın kenarına doğru koyulaşır
                    kenar = min(min(x, en - x), min(y, boy - y))
                    s = (1 - _gecis(0.0, sig_en * (1 + 0.2 * n0), -dd)) * _gecis(0.0, 260.0, kenar)
                r = r * kara + (derin[0] + (sig[0] - derin[0]) * s) * (1 - kara)
                g = g * kara + (derin[1] + (sig[1] - derin[1]) * s) * (1 - kara)
                b = b * kara + (derin[2] + (sig[2] - derin[2]) * s) * (1 - kara)
            hedef[py, px] = (int(min(r, 255.0)) << 16) | (int(min(g, 255.0)) << 8) | int(min(b, 255.0))


def _agac_resmi(r):
    """Üstten görünen yuvarlak ağaç, yumuşak gölgesiyle."""
    pay = int(r * 0.25) + 2
    n = 2 * (r + pay) + 1
    y, x = np.mgrid[0:n, 0:n] - (r + pay)
    d = np.hypot(x, y)
    isik = np.clip(np.hypot(x + 0.15 * r, y + 0.2 * r) / (1.15 * r), 0, 1)[..., None]
    renk = np.array(c.RENK_AGAC_ACIK) * (1 - isik) + np.array(c.RENK_AGAC_KOYU) * isik
    govde = np.clip(r - d + 0.5, 0, 1)
    golge = np.clip((r - np.hypot(x - 0.10 * r, y - 0.13 * r)) / 4 + 0.5, 0, 1) * 0.32
    alfa = govde + golge * (1 - govde)
    rgb = renk * (govde / np.maximum(alfa, 1e-6))[..., None]
    veri = np.dstack([rgb, alfa * 255]).astype(np.uint8)
    return pygame.image.frombytes(veri.tobytes(), (n, n), "RGBA").convert_alpha()


class Zemin:
    def __init__(self, ada, agaclar, seed):
        rng = np.random.default_rng([seed, 1])      # yalnızca süs, simülasyonu etkilemez
        boyut = (c.DUNYA_EN, c.DUNYA_BOY)
        tam = pygame.Surface(boyut, 0, 32)
        kafes = [rng.uniform(-1, 1, (int(boyut[1] / d) + 3, int(boyut[0] / d) + 3))
                 for d, _ in c.ZEMIN_LEKE]
        hedef = pygame.surfarray.pixels2d(tam)
        _boya(hedef.T, ada.deniz_mesafe, ada.gol_mesafe, ada.agirlik, float(ada.hucre), *kafes,
              np.array(c.ZEMIN_LEKE, float),
              np.array([c.RENK_ORMAN, c.RENK_COL, c.RENK_CAYIR], float),
              np.array(c.RENK_DERIN, float), np.array(c.RENK_SIG, float),
              np.array(c.RENK_KUM, float), float(c.KUMSAL_EN), float(c.SIG_DENIZ_EN),
              float(c.GOL_KUM_EN), float(c.GOL_SIG_EN))
        del hedef
        # Mini haritada ağaçlar canlı noktalarıyla karışmasın diye ağaçsız kopya.
        self._mini = pygame.transform.smoothscale(tam, (c.MINI_EN * 2, c.MINI_EN * 2 * boyut[1] // boyut[0]))
        self._agaclari_dik(tam, agaclar)
        # Uzaktan bakış için yarı yarıya küçültülmüş kopyalar.
        self.katlar = [tam]
        for _ in range(3):
            son = self.katlar[-1]
            self.katlar.append(pygame.transform.smoothscale(
                son, (son.get_width() // 2, son.get_height() // 2)))
        self._parca = None

    @staticmethod
    def _agaclari_dik(yuzey, agaclar):
        resimler = {}
        for i in np.argsort(agaclar.y, kind="stable"):
            r = round(float(agaclar.r[i]))
            if r not in resimler:
                resimler[r] = _agac_resmi(r)
            im = resimler[r]
            yuzey.blit(im, (agaclar.x[i] - im.get_width() / 2, agaclar.y[i] - im.get_height() / 2))

    def kucuk(self, boyut):
        return pygame.transform.smoothscale(self._mini, boyut)

    def ciz(self, ekran, kam):
        zoom, en, boy = kam.zoom, kam.en, kam.boy
        if abs(zoom - 1) < 1e-9:
            parca, sol, ust = self.katlar[0], 0, 0
        else:
            parca, sol, ust = self._olcekli(kam)
        px, py = round(sol * zoom) - kam.kx, round(ust * zoom) - kam.ky
        if px > 0 or py > 0 or px + parca.get_width() < en or py + parca.get_height() < boy:
            ekran.fill(c.RENK_DERIN, (0, 0, en, boy))
        ekran.blit(parca, (px, py))

    def _olcekli(self, kam):
        """Görünen parçanın büyütülmüş hâli. Yakınlık değişmedikçe yeniden kullanılır."""
        zoom = kam.zoom
        x0, y0 = max(kam.kx / zoom, 0), max(kam.ky / zoom, 0)
        x1 = min((kam.kx + kam.en) / zoom, c.DUNYA_EN)
        y1 = min((kam.ky + kam.boy) / zoom, c.DUNYA_BOY)
        p = self._parca
        if p and p[0] == zoom and p[1] <= x0 and p[2] <= y0 and p[3] >= x1 and p[4] >= y1:
            return p[5], p[1], p[2]
        kat = min(max(round(-math.log2(zoom)), 0), len(self.katlar) - 1)
        kaynak, adim = self.katlar[kat], 2 ** kat
        # Kaydırırken hep yeniden ölçeklememek için çevresinden pay al (zoom sürerken alma).
        pay = 0 if kam.zoom_suruyor else 0.15
        mx, my = (x1 - x0) * pay, (y1 - y0) * pay
        a0, b0 = max(int((x0 - mx) / adim), 0), max(int((y0 - my) / adim), 0)
        a1 = min(math.ceil((x1 + mx) / adim), kaynak.get_width())
        b1 = min(math.ceil((y1 + my) / adim), kaynak.get_height())
        parca = pygame.transform.smoothscale(
            kaynak.subsurface((a0, b0, a1 - a0, b1 - b0)),
            (max(round((a1 - a0) * adim * zoom), 1), max(round((b1 - b0) * adim * zoom), 1)))
        self._parca = (zoom, a0 * adim, b0 * adim, a1 * adim, b1 * adim, parca)
        return parca, a0 * adim, b0 * adim

"""Yazı: her metnin resmi bir kez üretilip saklanır."""
import pygame

import config as c


def sayi_yaz(n):
    return f"{int(n):,}".replace(",", ".")


def ondalik(n, hane=2):
    """1.25 -> "1,25". Değer yoksa (NaN) çizgi."""
    return "-" if n != n else f"{n:.{hane}f}".replace(".", ",")


def sure_yaz(saniye):
    dk, sn = divmod(int(saniye), 60)
    return f"{dk}:{sn:02d}"


class Yazici:
    def __init__(self):
        self._tipler, self._onbellek = {}, {}

    def __call__(self, ekran, metin, yer, boy=16, renk=c.RENK_YAZI, kalin=False, hiza="sol"):
        """`yer`: yazının sol, sağ ya da orta noktası. Kapladığı alanı döndürür."""
        anahtar = (metin, boy, renk, kalin)
        im = self._onbellek.get(anahtar)
        if im is None:
            if len(self._onbellek) > 1500:
                self._onbellek.clear()
            tip = self._tipler.get((boy, kalin))
            if tip is None:
                tip = self._tipler[boy, kalin] = pygame.font.SysFont(c.YAZI_TIPLERI, boy, bold=kalin)
            im = self._onbellek[anahtar] = tip.render(metin, True, renk)
        r = im.get_rect()
        setattr(r, {"sol": "midleft", "sag": "midright", "orta": "center"}[hiza], yer)
        ekran.blit(im, r)
        return r

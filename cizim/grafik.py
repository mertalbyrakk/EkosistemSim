"""Paneldeki grafikler. Resimleri saklanır, yalnızca yeni kayıt gelince yenilenir."""
import math
import time

import numpy as np
import pygame

import config as c
from cizim.yazi import ondalik, sayi_yaz, sure_yaz
from sim.canlilar import BOYUT, ETCIL, GORME, HIZ, OTCUL

# (başlık, renk, varsa nesli yazılacak tür)
MIKTARLAR = (("Otçul", c.RENK_OTCUL, OTCUL), ("Etçil", c.RENK_ETCIL, ETCIL),
             ("Yonca", c.RENK_YONCA, None), ("Et", c.RENK_UYARI, None))
GENLER = (("hız", c.RENK_HIZ, HIZ), ("görme", c.RENK_SISTEM, GORME), ("boyut", c.RENK_UYARI, BOYUT))
_ARALIK = 10                    # kartlar arası boşluk
_IZGARA = (52, 62, 74)
_KAT = 2                        # çizgiler büyük çizilip küçültülür, kenarları pürüzsüz olur


def yuvarla_yukari(n):
    """Eksenin üst ucu: 1, 2, 5 gibi yuvarlak bir sayı."""
    if n <= 4:
        return 4
    us = 10 ** math.floor(math.log10(n))
    return next(int(k * us) for k in (1, 1.5, 2, 3, 4, 5, 6, 8, 10) if k * us >= n)


def _cizim(en, boy, x, diziler, alt, ust, dolgu):
    """Saydam bir yüzeye çizgi grafik. `x`: 0-1 arası konumlar, `diziler`: (değerler, renk)."""
    w, h = en * _KAT, boy * _KAT
    tuval = pygame.Surface((w, h), pygame.SRCALPHA)
    pay = 2 * _KAT                                      # kalın çizgi kenarda kesilmesin
    for deger, renk in diziler:
        var = np.isfinite(deger)
        if var.sum() < 2:
            continue
        px = pay + x[var] * (w - 2 * pay)
        py = h - pay - (deger[var] - alt) / (ust - alt) * (h - 2 * pay)
        nokta = np.column_stack([px, py])
        if dolgu:
            alan = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.polygon(alan, (*renk, 255), [*nokta, (px[-1], h), (px[0], h)])
            gecis = pygame.Surface((1, 2), pygame.SRCALPHA)
            gecis.set_at((0, 0), (255, 255, 255, 135))
            gecis.set_at((0, 1), (255, 255, 255, 20))
            alan.blit(pygame.transform.smoothscale(gecis, (w, h)), (0, 0),
                      special_flags=pygame.BLEND_RGBA_MULT)
            tuval.blit(alan, (0, 0))
        pygame.draw.lines(tuval, renk, False, nokta, 2 * _KAT)
    return pygame.transform.smoothscale(tuval, (en, boy))


class Grafikler:
    def __init__(self, yaz, kart):
        self._yaz, self._kart = yaz, kart
        self._resimler = {}             # ad -> (anahtar, resim)
        self._veri = None               # hangi kayıtların çizildiği
        self._son_yenileme = 0.0
        self._cizildi = False           # bu karede bir grafik yenilendi mi

    def _veriyi_al(self, gecmis):
        """Kayıtlar yalnızca değişince diziye çevrilir."""
        anahtar = (id(gecmis), len(gecmis), gecmis.aralik)
        simdi = time.perf_counter()
        yeni_ada = self._veri is None or anahtar[0] != self._veri[0]
        if anahtar != self._veri and (yeni_ada or simdi - self._son_yenileme >= c.GRAFIK_YENILEME):
            self._veri, self._son_yenileme = anahtar, simdi
            self._sure, self._sayilar, self._genler = gecmis.sure, gecmis.sayilar, gecmis.genler
            son = max(self._sure[-1], 1e-9)
            self._x = self._sure / son

    def _resim(self, ad, alan, ciz):
        """Saklanan resim. Kare süresi sıçramasın diye bir karede en çok bir grafik yenilenir."""
        anahtar = (self._veri, alan.size)
        eski = self._resimler.get(ad)
        bekleyebilir = eski is not None and eski[0][1] == alan.size and self._cizildi
        if eski is None or (eski[0] != anahtar and not bekleyebilir):
            self._cizildi = True
            eski = self._resimler[ad] = (anahtar, ciz())
        return eski[1]

    def ciz(self, ekran, alan, d, fare):
        """`alan` içine alt alta dört miktar ve bir gen grafiği."""
        self._veriyi_al(d["gecmis"])
        self._cizildi = False
        n = len(MIKTARLAR)
        gen_boy = round((alan.h - n * _ARALIK) * 0.24)
        boy = (alan.h - gen_boy - n * _ARALIK) // n
        ipucu, y = None, alan.y
        for i, (ad, renk, tur) in enumerate(MIKTARLAR):
            r = self._kart(ekran, y, boy, renk)
            b = self._yaz(ekran, ad, (r.x + 16, r.y + 21), 17, kalin=True)
            if tur is not None:
                self._yaz(ekran, f"{d['nesil'][tur]}. nesil  ·  {d['turler'][tur]} tür",
                          (b.right + 10, r.y + 22), 14, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, sayi_yaz(d["sayilar"][i]), (r.right - 16, r.y + 21), 18, kalin=True,
                      hiza="sag")
            ipucu = self._miktar(ekran, self._cizim_alani(r), i, renk, fare) or ipucu
            y += boy + _ARALIK
        ipucu = self._genleri_ciz(ekran, self._kart(ekran, y, gen_boy, c.RENK_SISTEM), fare) or ipucu
        if ipucu:
            self._ipucu(ekran, alan, *ipucu)

    @staticmethod
    def _cizim_alani(r):
        return pygame.Rect(r.x + 14, r.y + 40, r.w - 28, r.h - 50)

    def _miktar(self, ekran, p, i, renk, fare):
        deger = self._sayilar[:, i].astype(float)
        ust = yuvarla_yukari(deger.max())
        for k in range(3):
            yy = p.y + round(k * (p.h - 1) / 2)
            pygame.draw.line(ekran, _IZGARA, (p.x, yy), (p.right - 1, yy))
        ekran.blit(self._resim(i, p, lambda: _cizim(*p.size, self._x, ((deger, renk),), 0, ust, True)), p)
        self._yaz(ekran, sayi_yaz(ust), (p.x + 2, p.y + 9), 12, c.RENK_YAZI_SOLUK)
        n = self._isaret(ekran, p, ((deger, renk),), 0, ust, fare)
        return n is not None and (fare, self._sure[n], ((renk, MIKTARLAR[i][0], sayi_yaz(deger[n])),))

    def _genleri_ciz(self, ekran, r, fare):
        """Solda otçul, sağda etçil. İkisinin ekseni aynı, kesik çizgi başlangıç değeri 1."""
        self._yaz(ekran, "Gen ortalamaları", (r.x + 16, r.y + 21), 17, kalin=True)
        x = r.right - 14
        for ad, renk, _ in reversed(GENLER):
            b = self._yaz(ekran, ad, (x, r.y + 22), 14, c.RENK_YAZI_SOLUK, hiza="sag")
            pygame.draw.aacircle(ekran, renk, (b.x - 9, r.y + 22), 5)
            x = b.x - 24
        sec = self._genler[:, :, [no for *_, no in GENLER]]
        var = sec[np.isfinite(sec)]
        alt = min(0.9, var.min(initial=1) - 0.03)
        ust = max(1.1, var.max(initial=1) + 0.03)
        ic, ipucu = self._cizim_alani(r), None
        en = (ic.w - 16) // 2
        for tur, ad in ((OTCUL, "otçul"), (ETCIL, "etçil")):
            p = pygame.Rect(ic.x + tur * (en + 16), ic.y, en, ic.h - 16)
            for yy in (p.y, p.bottom - 1):
                pygame.draw.line(ekran, _IZGARA, (p.x, yy), (p.right - 1, yy))
            bir = round(p.bottom - (1 - alt) / (ust - alt) * p.h)
            for xx in range(p.x, p.right - 4, 9):
                pygame.draw.line(ekran, (92, 104, 118), (xx, bir), (xx + 4, bir))
            diziler = [(sec[:, tur, g], renk) for g, (_, renk, _) in enumerate(GENLER)]
            ekran.blit(self._resim(("gen", tur), p,
                                   lambda: _cizim(*p.size, self._x, diziler, alt, ust, False)), p)
            self._yaz(ekran, ondalik(ust), (p.x + 2, p.y + 9), 12, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, ondalik(alt), (p.x + 2, p.bottom - 9), 12, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, ad, (p.centerx, p.bottom + 9), 14, c.RENK_YAZI_SOLUK, hiza="orta")
            n = self._isaret(ekran, p, diziler, alt, ust, fare)
            if n is not None:
                ipucu = fare, self._sure[n], [(renk, g, ondalik(dizi[n]))
                                              for (g, renk, _), (dizi, _) in zip(GENLER, diziler)]
        return ipucu

    def _isaret(self, ekran, p, diziler, alt, ust, fare):
        """Fare grafiğin üstündeyse en yakın kaydı işaretler ve numarasını döndürür."""
        if not p.collidepoint(fare):
            return None
        n = int(np.abs(self._x - (fare[0] - p.x) / p.w).argmin())
        x = p.x + 2 + self._x[n] * (p.w - 4)
        pygame.draw.line(ekran, (120, 132, 146), (x, p.y), (x, p.bottom - 1))
        for deger, renk in diziler:
            if np.isfinite(deger[n]):
                y = p.bottom - 2 - (deger[n] - alt) / (ust - alt) * (p.h - 4)
                pygame.draw.aacircle(ekran, c.RENK_KART, (x, y), 6)
                pygame.draw.aacircle(ekran, renk, (x, y), 4)
        return n

    def _ipucu(self, ekran, alan, fare, sure, satirlar):
        r = pygame.Rect(0, 0, 150, 34 + 20 * len(satirlar))
        r.midright = fare[0] - 14, fare[1]
        if r.x < alan.x + 8:
            r.x = fare[0] + 14
        r.clamp_ip(alan)
        pygame.draw.rect(ekran, (21, 28, 36), r, border_radius=8)
        pygame.draw.rect(ekran, (92, 104, 118), r, 1, border_radius=8)
        self._yaz(ekran, sure_yaz(sure), (r.x + 12, r.y + 16), 14, c.RENK_YAZI_SOLUK)
        for i, (renk, ad, deger) in enumerate(satirlar):
            y = r.y + 37 + 20 * i
            pygame.draw.aacircle(ekran, renk, (r.x + 16, y), 4)
            self._yaz(ekran, ad, (r.x + 27, y), 14, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, deger, (r.right - 12, y), 15, kalin=True, hiza="sag")

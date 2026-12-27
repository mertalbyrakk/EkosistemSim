"""Takip edilen canlının beyni: solda gördükleri, sağda istekleri, arada bağlar."""
import math

import numpy as np
import pygame

import config as c
from sim.beyin import C, CIKTILAR, G, GEZME, GIRDILER, HIZ_ISTEGI, IC, KACIS, YE
from sim.canlilar import OTCUL
from sim.demet import ARA, ETE, GEZ, KAC, KOVALA, SINDIR, SU, YONCA

EN, BOY = 340, 284
_ISTEK = {YONCA: YE, KOVALA: YE, ETE: YE, ARA: YE, SU: IC, KAC: KACIS, GEZ: GEZME, SINDIR: GEZME}
_BOS = (70, 80, 92)


def _girdi_adi(n, tur):
    ad = GIRDILER[n]
    if ad.startswith("karşı tür"):
        ad = ad.replace("karşı tür", "avcı" if tur == OTCUL else "av")
    return ad


def beyin_ciz(ekran, yaz, x, y, k, i):
    """(x, y): kartın sol üst köşesi."""
    b = k.beyin
    r = pygame.Rect(x, y, EN, BOY)
    pygame.draw.rect(ekran, (21, 28, 36), r, border_radius=10)
    pygame.draw.rect(ekran, c.RENK_SISTEM, r, 2, border_radius=10)
    n, gizli = int(b.sayi[i]), int(b.dugum[i])
    yaz(ekran, "Beyin", (x + 16, y + 22), 15, kalin=True)
    yaz(ekran, f"{n} bağ, {gizli} ara düğüm", (r.right - 16, y + 22), 13, c.RENK_YAZI_SOLUK, hiza="sag")

    sol, sag, ust, alt = x + 118, r.right - 66, y + 50, r.bottom - 20
    yer = np.zeros((G + C + gizli, 2))
    yer[:G] = np.column_stack([np.full(G, sol), np.linspace(ust, alt, G)])
    yer[G:G + C] = np.column_stack([np.full(C, sag), np.linspace(ust + 24, alt - 24, C)])
    kaynak, hedef, w = b.kaynak[i, :n], b.hedef[i, :n], b.agirlik[i, :n]
    # Ara düğüm, bağlandığı düğümlerin ortasına konur. Üst üste binmesin diye biraz kaydırılır.
    for d in np.argsort(b.derinlik[i, G + C:G + C + gizli], kind="stable") + G + C:
        komsu = np.concatenate([kaynak[hedef == d], hedef[kaynak == d]])
        komsu = komsu[(komsu < G + C)]
        yy = yer[komsu, 1].mean() if komsu.size else (ust + alt) / 2
        yer[d] = sol + (sag - sol) * b.derinlik[i, d], yy + 13 * ((d % 3) - 1)

    for a, h, agirlik in zip(kaynak, hedef, w):
        renk = np.array(c.RENK_YONCA if agirlik > 0 else c.RENK_ETCIL)
        guc = 0.35 + 0.65 * min(abs(agirlik), 1)
        renk = (renk * guc + np.array((21, 28, 36)) * (1 - guc)).astype(int)
        pygame.draw.line(ekran, renk, yer[a], yer[h], 1 + min(round(1.5 * abs(agirlik)), 3))

    secilen = _ISTEK[int(k.niyet[i])]
    for d in range(G):
        deger = min(max(float(b.girdi[i, d]), 0), 1)
        _dugum(ekran, yer[d], deger, c.RENK_YAZI)
        yaz(ekran, _girdi_adi(d, k.tur[i]), (sol - 12, yer[d, 1]), 12, c.RENK_YAZI_SOLUK, hiza="sag")
    for d in range(C):
        etkin = d == secilen
        deger = min(max(float(b.cikti[i, d]), 0), 1) if d == HIZ_ISTEGI else float(etkin)
        _dugum(ekran, yer[G + d], deger, c.RENK_NIYET)
        yaz(ekran, CIKTILAR[d], (sag + 13, yer[G + d, 1]), 14, c.RENK_NIYET if etkin else c.RENK_YAZI_SOLUK)
    for d in range(G + C, G + C + gizli):
        _dugum(ekran, yer[d], 1.0, c.RENK_SISTEM)
    return r


def _dugum(ekran, yer, deger, renk):
    rgb = [round(b + (r - b) * deger) for b, r in zip(_BOS, renk)]
    pygame.draw.aacircle(ekran, rgb, (math.floor(yer[0]), math.floor(yer[1])), 6)

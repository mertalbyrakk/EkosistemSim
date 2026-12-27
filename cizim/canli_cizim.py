"""Canlılar ve yonca: görünüş genlerden hesaplanır, üretilen resimler saklanır."""
import colorsys
import math

import numpy as np
import pygame

import config as c
from sim.beden import YARIM_BOY
from sim.canlilar import ETCIL, GORME, HIZ, RENK
from sim.demet import KAC

_ORAN = np.array(c.GOVDE_ORAN)
_GOZ = np.array(c.GOZ_YARICAP)
_ILERI = np.array(c.GOZ_ILERI)
_YANA = np.array(c.GOZ_YANA)


class ResimDeposu:
    """Son kullanılan resimleri tutar. Yarısı dolunca eskiler tek seferde bırakılır."""

    def __init__(self):
        self._yeni, self._eski, self._piksel = {}, {}, 0

    def al(self, anahtar):
        r = self._yeni.get(anahtar)
        if r is None:
            r = self._eski.get(anahtar)
            if r is not None:
                self.koy(anahtar, r)
        return r

    def koy(self, anahtar, resim):
        self._yeni[anahtar] = resim
        self._piksel += resim.get_width() * resim.get_height()
        if self._piksel > c.RESIM_BELLEK_PIKSEL:
            self._eski, self._yeni, self._piksel = self._yeni, {}, 0


def _kademe(deger, adim=c.BOYUT_KADEME):
    """Değeri yüzdelik kademelere yuvarlar, böylece saklanan resimler ortak kullanılır."""
    return np.exp(np.round(np.log(deger) / adim) * adim)


def beden_olculeri(tur, genler, yaricap):
    """Genlerden gövde ölçüleri: yarı boy, yarı en ve göz yarıçapı (dünya birimi)."""
    oran = _kademe(_ORAN[tur] * genler[:, HIZ] ** c.HIZ_INCELTME)      # hızlı: ince uzun
    boy = yaricap * np.sqrt(oran)
    en = yaricap / np.sqrt(oran)
    goz = yaricap * _GOZ[tur] * genler[:, GORME] ** c.GOZ_BUYUTME
    return boy, en, goz


def _yuvarlak(r, renk, kenar=None):
    """Kenarı yumuşak daire resmi."""
    n = 2 * math.ceil(r + 1) + 1
    y, x = np.mgrid[0:n, 0:n] - n // 2
    d = np.hypot(x, y)
    alfa = np.clip(r - d + 0.5, 0, 1)
    rgb = np.empty((n, n, 3))
    rgb[:] = renk
    if kenar is not None:
        t = np.clip(d - (r - 1.2), 0, 1)[..., None] * 0.55
        rgb = rgb * (1 - t) + np.array(kenar) * t
    veri = np.dstack([rgb, alfa * 255]).astype(np.uint8)
    return pygame.image.frombytes(veri.tobytes(), (n, n), "RGBA").convert_alpha()


class CanliCizer:
    def __init__(self):
        self._depo = ResimDeposu()
        self._usta, self._goz, self._bebek = {}, {}, {}
        self._yonca, self._yonca_usta = {}, [self._yonca_ustasi(a) for a in range(0, 120, 20)]
        self._et = {}
        self.uretilen = 0

    # --- Resim üretimi ---
    @staticmethod
    def _tonlar(tur, renk):
        """Gövdenin ana, açık ve koyu rengi."""
        ton, solma = divmod(renk, c.SOLMA_KADEME + 1)
        ana = np.array(colorsys.hsv_to_rgb((ton + 0.5) / c.RENK_KADEME, c.GOVDE_DOYGUNLUK[tur],
                                           c.GOVDE_PARLAKLIK[tur])) * 255
        ana += (np.array(c.SOLUK_RENK) - ana) * 0.85 * solma / c.SOLMA_KADEME
        return ana, ana * 0.68 + 255 * 0.32, ana * 0.62

    @staticmethod
    def _disler(tuval, tur, mx, my, a, b, uzun=1.0):
        """Etçilin iki dişi. `a` eksiyse yüz sola bakar."""
        if tur != ETCIL or not uzun:
            return
        disi = c.DIS_BOY * a * uzun
        for yan in (-1, 1):
            yy = my + yan * 0.21 * b
            pygame.draw.polygon(tuval, (255, 255, 255), [
                (mx + 0.88 * a, yy - 0.11 * b), (mx + 0.88 * a, yy + 0.11 * b),
                (mx + a + disi * 0.85, yy + yan * 0.02 * b)])

    @staticmethod
    def _gozler(tuval, tur, mx, my, a, b, r):
        for yan in (-1, 1):
            gx, gy = mx + _ILERI[tur] * a, my + yan * _YANA[tur] * b
            pygame.draw.circle(tuval, (255, 255, 255), (gx, gy), r)
            pygame.draw.circle(tuval, (12, 16, 24),
                               (gx + math.copysign(r * c.GOZ_BEBEGI_KAYMA, a), gy), r * c.GOZ_BEBEGI)

    def _govde_ustasi(self, tur, renk):
        """Bu rengin büyük gövde dairesi. Diğer boyutlar bundan küçültülür."""
        im = self._usta.get((tur, renk))
        if im is None:
            n = 192
            y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
            d = np.hypot(x, y)
            t = np.hypot(x - 0.16, y + 0.28)[..., None]
            ana, acik, koyu = self._tonlar(tur, renk)
            a = np.clip(t / 0.62, 0, 1)
            b = np.clip((t - 0.55) / 0.75, 0, 1)
            rgb = (acik * (1 - a) + ana * a) * (1 - b) + koyu * b
            alfa = np.clip((1 - d) * n / 2 + 0.5, 0, 1) * 255
            veri = np.dstack([rgb, alfa]).astype(np.uint8)
            im = pygame.image.frombytes(veri.tobytes(), (n, n), "RGBA").convert_alpha()
            self._usta[(tur, renk)] = im
        return im

    def _duz_govde(self, tur, renk, boy, en, buyut, goz):
        """Sağa bakan, `buyut` kat büyük gövde. Bir kez çizilir, sonra yalnızca döndürülür."""
        anahtar = ("düz", tur, renk, boy, en, goz)
        tuval = self._depo.al(anahtar)
        if tuval is not None:
            return tuval
        a, b = boy * buyut, en * buyut
        disi = c.DIS_BOY * a if tur == ETCIL else 0
        kenar = max(disi, goz * buyut) + 2
        w, h = 2 * math.ceil(a + kenar), 2 * math.ceil(b + kenar)
        tuval = pygame.Surface((w, h), pygame.SRCALPHA)
        mx, my = w / 2, h / 2
        self._disler(tuval, tur, mx, my, a, b)
        govde = pygame.transform.smoothscale(self._govde_ustasi(tur, renk),
                                             (max(round(2 * a), 2), max(round(2 * b), 2)))
        tuval.blit(govde, (mx - govde.get_width() / 2, my - govde.get_height() / 2))
        if goz:
            self._gozler(tuval, tur, mx, my, a, b, goz * buyut)
        self._depo.koy(anahtar, tuval)
        return tuval

    def _govde(self, tur, renk, boy, en, derece, buyut=2, goz=0.0):
        """Dönmüş ve gölgeli gövde. `goz` verilirse gözler de resme işlenir."""
        return self._dondur(self._duz_govde(tur, renk, boy, en, buyut, goz),
                            math.sqrt(boy * en), derece, buyut)

    def _dondur(self, duz, r, derece, buyut):
        """Büyük çizilmiş düz resmi döndürüp küçültür, r yarıçapına uygun gölge ekler."""
        resim = pygame.transform.rotozoom(duz, -derece, 1 / buyut)
        kx, ky = round(c.GOLGE_KAYMA[0] * r), round(c.GOLGE_KAYMA[1] * r)
        golge = resim.copy()
        golge.fill((0, 0, 0, c.GOLGE_KOYULUK), special_flags=pygame.BLEND_RGBA_MULT)
        son = pygame.Surface((resim.get_width() + 2 * kx, resim.get_height() + 2 * ky),
                             pygame.SRCALPHA)
        son.blit(golge, (2 * kx, 2 * ky))
        son.blit(resim, (kx, ky))
        self.uretilen += 1
        return son

    def _daire(self, depo, r, renk, kenar=None):
        k = max(round(r * 4), 3)
        im = depo.get(k)
        if im is None:
            im = depo[k] = _yuvarlak(k / 4, renk, kenar)
        return im

    # --- Canlılar ---
    def ciz(self, ekran, kam, k, ara, kaba=False):
        """`ara`: iki simülasyon adımı arasındaki yer (0-1). `kaba`: görüntü zaten hızla
        değişirken daha az çeşit resim üret."""
        self.uretilen = 0
        x = k.eski_x + (k.x - k.eski_x) * ara
        y = k.eski_y + (k.y - k.eski_y) * ara
        sx, sy = kam.ekrana(x, y)
        pay = 2.5 * k.yaricap * kam.zoom + 4
        gor = np.flatnonzero(k.yasiyor & (sx > -pay) & (sx < kam.en + pay) & (sy > -pay) & (sy < kam.boy + pay))
        if not gor.size:
            return 0
        gor = gor[np.argsort(-k.yaricap[gor], kind="stable")]       # küçükler üstte kalsın
        sx, sy, tur, gen = sx[gor], sy[gor], k.tur[gor], k.genler[gor]
        pi2 = 2 * np.pi
        fark = (k.yon[gor] - k.eski_yon[gor] + np.pi) % pi2 - np.pi
        yon = k.eski_yon[gor] + fark * ara
        faz = k.eski_faz[gor] + ((k.faz[gor] - k.eski_faz[gor]) % pi2) * ara
        yaricap = _kademe(k.yaricap[gor] * kam.zoom,
                          c.KABA_BOYUT_KADEME if kaba else c.BOYUT_KADEME)
        boy, en, goz = beden_olculeri(tur, gen, yaricap)
        goz = goz * np.where(k.niyet[gor] == KAC, c.KORKU_GOZ, 1)      # korkunca gözler büyür
        ton = (gen[:, RENK] / 360 * c.RENK_KADEME).astype(np.int64) % c.RENK_KADEME
        # Acıkınca renk solar. Renk numarası: ton ve solma kademesi birlikte.
        solma = np.clip((k.aclik[gor] - c.SOLMA_BASLA) / (1 - c.SOLMA_BASLA), 0, 1)
        renk = ton * (c.SOLMA_KADEME + 1) + np.round(solma * c.SOLMA_KADEME).astype(np.int64)
        t = np.where(k.bolunme[gor] > 0, 1 - (k.bolunme[gor] - ara * c.ADIM_SURESI) / c.BOLUNME_SURESI, 0)
        bolunen = t > 0
        # Göz bebekleri hedefe, hedef yoksa gidilen yöne bakar.
        hedefli = (k.hedef[gor] >= 0) | (k.niyet[gor] == KAC)
        bakis = np.where(hedefli, np.arctan2(k.hedef_y[gor] - y[gor], k.hedef_x[gor] - x[gor]),
                         yon + k.donus[gor] * c.BAKIS_DONUSE)
        sade = (yaricap < c.SADE_CIZIM_SINIRI) & ~bolunen
        if sade.any():
            self._sade(ekran, sx[sade], sy[sade], tur[sade], renk[sade], boy[sade], en[sade],
                       goz[sade], yon[sade])
        ay = ~sade & ~bolunen
        if ay.any():
            kademe = np.where(yaricap[ay] < c.IRI_CIZIM_SINIRI, *c.ESNEME_KADEME)
            esneme = 1.0 if kaba else 1 + c.ESNEME * np.round(np.sin(faz[ay]) * kademe) / kademe
            self._ayrintili(ekran, sx[ay], sy[ay], tur[ay], renk[ay], boy[ay] * esneme,
                            en[ay] / esneme, goz[ay], yon[ay], bakis[ay], yaricap[ay], kaba)
        b = bolunen
        if b.any():
            self._bolunenler(ekran, sx[b], sy[b], tur[b], renk[b], boy[b], en[b], goz[b], yon[b],
                             np.clip(t[b], 0, 1))
        return gor.size

    # --- Bölünme ---
    def _bolunen_govde(self, tur, renk, boy, en, goz, t, buyut):
        """Sağa bakan, bölünmekte olan gövde. t=0 tek gövde, t=1 birbirinden ayrılmış iki yarı.

        İki daire merkezden uzaklaşırken yarı kütleye küçülür. Aralarındaki boyun, uzaklıkların
        yumuşak birleşimiyle oluşur ve sonda kopar. Öndeki parça ebeveyn, arkadaki yavrudur."""
        kucuk = 1 - (1 - YARIM_BOY) * t
        uzak = c.BOLUNME_ARALIK * math.sqrt(boy * en) * t / boy         # yarı boy cinsinden
        a, b = boy * buyut, en * buyut
        w = 2 * math.ceil(a * (uzak + kucuk + 0.45) + goz * buyut + 2)
        h = 2 * math.ceil(b * 1.1 + goz * buyut + 2)
        y, x = np.mgrid[0:h, 0:w]
        x, y = (x + 0.5 - w / 2) / a, (y + 0.5 - h / 2) / b
        on, arka = np.hypot(x - uzak, y) - kucuk, np.hypot(x + uzak, y) - kucuk
        k = max(c.BOLUNME_BOYUN * 4 * t * (1 - t), 1e-3)
        pay = np.clip(0.5 + 0.5 * (arka - on) / k, 0, 1)                # 1: öndeki parça
        sinir = arka + (on - arka) * pay - k * pay * (1 - pay)          # eksi: gövdenin içi
        ana, acik, koyu = self._tonlar(tur, renk)
        gx = (x - uzak * (2 * pay - 1)) / kucuk
        isik = np.hypot(gx - 0.16 * (2 * pay - 1), y / kucuk + 0.28)[..., None]
        p, q = np.clip(isik / 0.62, 0, 1), np.clip((isik - 0.55) / 0.75, 0, 1)
        rgb = (acik * (1 - p) + ana * p) * (1 - q) + koyu * q
        alfa = np.clip(0.5 - sinir * min(a, b), 0, 1) * 255
        veri = np.dstack([rgb, alfa]).astype(np.uint8)
        govde = pygame.image.frombytes(veri.tobytes(), (w, h), "RGBA")
        tuval = pygame.Surface((w, h), pygame.SRCALPHA)
        # Yavrunun yüzü bölünmenin ikinci yarısında belirir ve arkaya bakar.
        for yon, ac in ((1, 1.0), (-1, max(2 * t - 1, 0.0))):
            self._disler(tuval, tur, w / 2 + yon * uzak * a, h / 2, yon * a * kucuk, b * kucuk * ac, ac)
        tuval.blit(govde, (0, 0))
        for yon, ac in ((1, 1.0), (-1, max(2 * t - 1, 0.0))):
            r = goz * buyut * kucuk * ac
            if r >= 0.5:
                self._gozler(tuval, tur, w / 2 + yon * uzak * a, h / 2, yon * a * kucuk, b * kucuk, r)
        return tuval

    def _bolunenler(self, ekran, sx, sy, tur, renk, boy, en, goz, yon, t):
        cizilecek = []
        for x, y, tr, rk, a, b, g, yn, ta in zip(*(v.tolist() for v in (
                sx, sy, tur, renk, boy, en, goz, yon, t))):
            buyuk = a >= c.SADE_CIZIM_SINIRI
            kare = round(ta * (c.BOLUNME_KARE if buyuk else c.BOLUNME_KARE // 3))
            yonler = c.AYRINTI_YON if buyuk else c.SADE_YON
            yk = round(yn / (2 * math.pi) * yonler) % yonler
            a2, b2, g2 = max(round(a * 2), 3), max(round(b * 2), 3), max(round(g * 2), 1)
            anahtar = ("böl", tr, rk, a2, b2, g2, yk, yonler, kare)
            im = self._depo.al(anahtar)
            if im is None:
                a, b, g = a2 / 2, b2 / 2, g2 / 2
                # Çok yakından bakınca resim küçük hesaplanıp büyütülür, kare takılmaz.
                buyut = min(2 if buyuk else 4, c.BOLUNME_EN_COK_PIKSEL / a)
                duz = self._bolunen_govde(tr, rk, a, b, g, kare / (
                    c.BOLUNME_KARE if buyuk else c.BOLUNME_KARE // 3), buyut)
                im = self._dondur(duz, math.sqrt(a * b), yk * 360 / yonler, buyut)
                self._depo.koy(anahtar, im)
            cizilecek.append((im, (round(x) - im.get_width() // 2, round(y) - im.get_height() // 2)))
        ekran.fblits(cizilecek)

    def _sade(self, ekran, sx, sy, tur, renk, boy, en, goz, yon):
        """Uzaktan bakış: her canlı tek küçük resim."""
        yonler = np.round(yon / (2 * np.pi) * c.SADE_YON).astype(np.int64) % c.SADE_YON
        # Yarım piksellik kademeler gözle ayırt edilmez, saklanan resim sayısını azaltır.
        b2 = np.maximum(np.round(boy * 2), 3).astype(np.int64)
        e2 = np.maximum(np.round(en * 2), 3).astype(np.int64)
        g2 = np.maximum(np.round(goz * 2), 2).astype(np.int64)
        kod = ((((b2 * 64 + e2) * 32 + g2) * c.RENK_KADEME * (c.SOLMA_KADEME + 1) + renk) * 2 + tur) * c.SADE_YON + yonler
        al, cizilecek = self._depo.al, []
        for i, (a, px, py) in enumerate(zip(kod.tolist(), sx.tolist(), sy.tolist())):
            im = al(a)
            if im is None:
                if self.uretilen >= c.RESIM_BUTCESI:
                    # Bu karenin payı doldu: sıradaki karelerde kendi resmini alacak.
                    im = self._daire(self._usta, max(boy[i], 1.5),
                                     c.RENK_ETCIL if tur[i] else c.RENK_OTCUL)
                else:
                    im = self._govde(int(tur[i]), int(renk[i]), b2[i] / 2, e2[i] / 2,
                                     int(yonler[i]) * 360 / c.SADE_YON, 4, g2[i] / 2)
                    self._depo.koy(a, im)
            cizilecek.append((im, (px - im.get_width() / 2, py - im.get_height() / 2)))
        ekran.fblits(cizilecek)

    def _ayrintili(self, ekran, sx, sy, tur, renk, boy, en, goz, yon, bakis, yaricap, kaba):
        """Yakından bakış: gövde saklı resimden, gözler ve bebekler ayrı."""
        # Büyük çizilen canlıda dönüş daha ince kademeli, yoksa sıçrar.
        yon_sayi = np.where(yaricap < 25, c.AYRINTI_YON, np.where(
            yaricap < 60, c.AYRINTI_YON * 2, c.AYRINTI_YON * 4))
        if kaba:
            yon_sayi[:] = c.KABA_YON
        yonler = np.round(yon / (2 * np.pi) * yon_sayi).astype(np.int64) % yon_sayi
        aci = yonler * 2 * np.pi / yon_sayi
        b2 = np.maximum(np.round(boy * 2), 2).astype(np.int64)
        e2 = np.maximum(np.round(en * 2), 2).astype(np.int64)
        ca, sa = np.cos(aci), np.sin(aci)
        ileri, yana = _ILERI[tur] * b2 / 2, _YANA[tur] * e2 / 2
        kay = goz * c.GOZ_BEBEGI_KAYMA
        px, py = np.round(sx), np.round(sy)
        sol = np.stack([px + ca * ileri + sa * yana, py + sa * ileri - ca * yana], 1)
        sag = np.stack([px + ca * ileri - sa * yana, py + sa * ileri + ca * yana], 1)
        bkx, bky = np.cos(bakis) * kay, np.sin(bakis) * kay

        depo, cizilecek = self._depo, []
        veriler = zip(tur.tolist(), renk.tolist(), b2.tolist(), e2.tolist(), yonler.tolist(),
                      yon_sayi.tolist(), px.tolist(), py.tolist(), goz.tolist(),
                      sol.tolist(), sag.tolist(), bkx.tolist(), bky.tolist())
        for t, rk, b, e, yn, ys, x, y, g, gs, gd, bx, by in veriler:
            anahtar = (t, rk, b, e, yn, ys)
            im = depo.al(anahtar)
            if im is None:
                im = self._govde(t, rk, b / 2, e / 2, yn * 360 / ys)
                depo.koy(anahtar, im)
            cizilecek.append((im, (x - im.get_width() // 2, y - im.get_height() // 2)))
            ak = self._daire(self._goz, g, (255, 255, 255), (30, 50, 75))
            be = self._daire(self._bebek, g * c.GOZ_BEBEGI, (12, 16, 24))
            wa, wb = ak.get_width() // 2, be.get_width() // 2
            for gx, gy in (gs, gd):
                cizilecek.append((ak, (round(gx) - wa, round(gy) - wa)))
                cizilecek.append((be, (round(gx + bx) - wb, round(gy + by) - wb)))
        ekran.fblits(cizilecek)

    # --- Et ---
    def et_ciz(self, ekran, kam, etler):
        """Küçük, parlak bir top. Yendikçe ve çürüdükçe küçülür."""
        no = np.flatnonzero(etler.enerji > 0)
        sx, sy = kam.ekrana(etler.x[no], etler.y[no])
        r = np.maximum(c.ET_YARICAP * np.sqrt(etler.enerji[no] / 80) * kam.zoom, 1.5)
        cizilecek = []
        for x, y, q in zip(sx.tolist(), sy.tolist(), np.round(r * 2).astype(int).tolist()):
            if not (-99 < x < kam.en + 99 and -99 < y < kam.boy + 99):
                continue
            im = self._et.get(q)
            if im is None:
                im = self._et[q] = self._et_resmi(q / 2)
            cizilecek.append((im, (round(x) - im.get_width() // 2, round(y) - im.get_height() // 2)))
        ekran.fblits(cizilecek)

    @staticmethod
    def _et_resmi(r):
        isik = 2.2 * r                          # çevresindeki parıltının yarıçapı
        n = 2 * math.ceil(isik) + 1
        y, x = np.mgrid[0:n, 0:n] - n // 2
        d = np.hypot(x, y)
        top = np.clip(r - d + 0.5, 0, 1)
        t = np.clip(np.hypot(x + 0.3 * r, y + 0.3 * r) / (1.3 * r), 0, 1)[..., None]
        rgb = np.array(c.RENK_ET_ACIK) * (1 - t) + np.array(c.RENK_ET) * t
        rgb = rgb * top[..., None] + np.array(c.RENK_ET) * (1 - top[..., None])
        alfa = np.maximum(top, 0.5 * np.clip(1 - d / isik, 0, 1) ** 1.5)
        veri = np.dstack([rgb, alfa * 255]).astype(np.uint8)
        return pygame.image.frombytes(veri.tobytes(), (n, n), "RGBA").convert_alpha()

    # --- Yonca ---
    @staticmethod
    def _yonca_ustasi(derece):
        """Üç yürek yapraklı yonca (büyük çizilir, küçültülerek kullanılır)."""
        n = 192
        im = pygame.Surface((n, n), pygame.SRCALPHA)
        im.fill((*c.RENK_YONCA_KOYU, 0))
        m = n / 2
        for sisme, renk in ((7, c.RENK_YONCA_KOYU), (0, c.RENK_YONCA)):
            for yaprak in range(3):
                t = math.radians(derece - 90 + 120 * yaprak)
                u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))

                def nokta(i, j):
                    return m + u[0] * i + v[0] * j, m + u[1] * i + v[1] * j
                for yan in (-1, 1):
                    pygame.draw.circle(im, renk, nokta(58, yan * 17), 21 + sisme)
                pygame.draw.polygon(im, renk, [nokta(8 - sisme, 0), nokta(48, 36 + sisme),
                                               nokta(62, 0), nokta(48, -36 - sisme)])
        return im

    def yonca_ciz(self, ekran, kam, yonca):
        dolu = yonca.dolu[yonca.boy[yonca.dolu] > 0]
        sx, sy = kam.ekrana(yonca.x[dolu], yonca.y[dolu])
        pay = c.YONCA_YARICAP * kam.zoom + 2
        gor = (sx > -pay) & (sx < kam.en + pay) & (sy > -pay) & (sy < kam.boy + pay)
        no = dolu[gor]
        cap = np.maximum(np.round(2.3 * c.YONCA_YARICAP * kam.zoom * np.sqrt(yonca.boy[no])), 3)
        cizilecek = []
        for x, y, n, d in zip(sx[gor].tolist(), sy[gor].tolist(), cap.astype(int).tolist(),
                              (no % len(self._yonca_usta)).tolist()):
            im = self._yonca.get((n, d))
            if im is None:
                im = self._yonca[(n, d)] = pygame.transform.smoothscale(
                    self._yonca_usta[d], (n, n)).convert_alpha()
            cizilecek.append((im, (round(x) - n // 2, round(y) - n // 2)))
        ekran.fblits(cizilecek)

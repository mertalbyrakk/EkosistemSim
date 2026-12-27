"""Sağdaki panel: grafikler sekmesi, ayrıntılar sekmesi ve hız düğmeleri."""
import pygame

import config as c
from cizim.grafik import Grafikler
from cizim.kart import GEN_YAZILARI
from cizim.yazi import ondalik, sayi_yaz, sure_yaz
from sim.beden import ACLIK, AV, SUSUZLUK, YASLILIK

TUSLAR = (
    ("Boşluk", "duraklat / devam"),
    ("1  2  3", "hız: 1x, 5x, 20x"),
    ("Tekerlek", "yakınlaş, paneli kaydır"),
    ("Sürükle", "haritayı kaydır"),
    ("Tıkla", "canlıyı incele, takip et"),
    ("Esc", "takibi bırak"),
    ("Tab", "grafikler / ayrıntılar"),
    ("S", "bölge geçişini aç / kapat"),
    ("G", "TEST: genleri dağıt"),
    ("B", "TEST: başlangıç genleri"),
    ("F11", "pencere / tam ekran"),
)

SEKMELER = ("Grafikler", "Ayrıntılar")
BOLGELER = ("Orman", "Çöl", "Çayır")
_UST = 60                       # sekmelerin altı


class Panel:
    def __init__(self, yaz):
        self._yaz = yaz
        self._grafikler = Grafikler(yaz, self._kart)
        self.sekme = 0
        self.dugmeler = {}
        self._kayma, self._en_cok_kayma = 0, 0      # ayrıntılar ekrana sığmazsa tekerlekle kayar

    def yerlestir(self, ekran_en, ekran_boy):
        self.alan = pygame.Rect(ekran_en - c.PANEL_EN, 0, c.PANEL_EN, ekran_boy)
        x, y = self.alan.x + 20, ekran_boy - 72
        self.dugmeler = {0: pygame.Rect(x, y, 118, 44)}
        x += 128
        for h in c.HIZLAR:
            self.dugmeler[h] = pygame.Rect(x, y, 84, 44)
            x += 94
        self.gecis = pygame.Rect(self.alan.x + 20, y - 46, c.PANEL_EN - 40, 36)
        self.kapat = pygame.Rect(self.alan.right - 50, 18, 30, 30)
        x = self.alan.x + 178
        self.sekmeler = [pygame.Rect(x + 102 * i, 18, 100, 30) for i in range(len(SEKMELER))]

    def kaydir(self, tik):
        if self.sekme == 1:
            self._kayma = min(max(self._kayma - 60 * tik, 0), self._en_cok_kayma)

    def _kart(self, ekran, y, boy, renk):
        r = pygame.Rect(self.alan.x + 20, y, c.PANEL_EN - 40, boy)
        pygame.draw.rect(ekran, c.RENK_KART, r, border_radius=12)
        pygame.draw.rect(ekran, renk, r, 3, border_radius=12)
        return r

    def ciz(self, ekran, d):
        """`d`: uygulamanın hazırladığı durum sözlüğü."""
        ekran.fill(c.RENK_PANEL, self.alan)
        sol = self.alan.x + 24
        self._yaz(ekran, "Ekosistem", (sol, 33), 23, kalin=True)
        for i, r in enumerate(self.sekmeler):
            secili = i == self.sekme
            if secili:
                pygame.draw.rect(ekran, c.RENK_DUGME, r, border_radius=8)
            self._yaz(ekran, SEKMELER[i], r.center, 15, c.RENK_YAZI if secili else c.RENK_YAZI_SOLUK,
                      hiza="orta")
        fare = self.kapat.collidepoint(pygame.mouse.get_pos())
        cx, cy = self.kapat.center
        for i in (-1, 1):
            pygame.draw.line(ekran, c.RENK_YAZI if fare else c.RENK_YAZI_SOLUK,
                             (cx - 7, cy - 7 * i), (cx + 7, cy + 7 * i), 2)

        alt = self.gecis.y - 12 - 24 * len(d["notlar"])       # notların üstü
        if self.sekme == 0:
            renk = c.RENK_UYARI if d["yetismiyor"] else c.RENK_YAZI_SOLUK
            self._yaz(ekran, f"{sure_yaz(d['sure'])}  ·  seed {d['seed']}", (sol, alt - 12), 15,
                      c.RENK_YAZI_SOLUK)
            self._yaz(ekran, f"{d['hiz_yazisi']}  ·  {d['fps']:.0f} FPS", (self.alan.right - 24, alt - 12),
                      15, renk, hiza="sag")
            self._grafikler.ciz(ekran, pygame.Rect(self.alan.x + 20, 64, c.PANEL_EN - 40, alt - 28 - 64),
                                d, pygame.mouse.get_pos())
        else:
            self._ayrintilar(ekran, d, alt - 12)
        self._alt_kisim(ekran, d, sol)

    def _ayrintilar(self, ekran, d, alt):
        """Sayılar, tablolar ve tuşlar. `alt`: görünen en alt çizgi, fazlası tekerlekle kayar."""
        otcul, etcil, yonca, et = d["sayilar"]
        gorunen = pygame.Rect(self.alan.x, _UST, self.alan.w, max(alt - _UST, 1))
        self._kayma = min(self._kayma, self._en_cok_kayma)
        ekran.set_clip(gorunen)
        ust = y = _UST + 4 - self._kayma
        en = (c.PANEL_EN - 50) // 2
        for i, (ad, n, renk) in enumerate((("Otçul", otcul, c.RENK_OTCUL), ("Etçil", etcil, c.RENK_ETCIL),
                                           ("Yonca", yonca, c.RENK_YONCA), ("Et", et, c.RENK_UYARI))):
            r = pygame.Rect(self.alan.x + 20 + i % 2 * (en + 10), y + i // 2 * 56, en, 46)
            pygame.draw.rect(ekran, c.RENK_KART, r, border_radius=12)
            pygame.draw.rect(ekran, renk, r, 3, border_radius=12)
            self._yaz(ekran, ad, (r.x + 14, r.centery), 17, kalin=True)
            self._yaz(ekran, sayi_yaz(n), (r.right - 14, r.centery), 22, kalin=True, hiza="sag")
        y = self._bolge_tablosu(ekran, y + 112, d)
        y = self._tur_tablosu(ekran, y, d)

        hiz_renk = c.RENK_UYARI if d["yetismiyor"] else c.RENK_YAZI
        satirlar = (("FPS", f"{d['fps']:.0f}", c.RENK_YAZI), ("Hız", d["hiz_yazisi"], hiz_renk),
                    ("Seed", str(d["seed"]), c.RENK_YAZI), ("Geçen süre", sure_yaz(d["sure"]), c.RENK_YAZI),
                    ("Yakınlık", ondalik(d["zoom"]) + "x", c.RENK_YAZI))
        r = self._kart(ekran, y, 24 + 28 * len(satirlar), c.RENK_SISTEM)
        for i, (ad, deger, renk) in enumerate(satirlar):
            yy = r.y + 26 + 28 * i
            self._yaz(ekran, ad, (r.x + 18, yy), 17, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, deger, (r.right - 18, yy), 17, renk, hiza="sag")
        r = self._kart(ekran, r.bottom + 10, 22 + 23 * len(TUSLAR), (62, 74, 88))
        for i, (tus, is_) in enumerate(TUSLAR):
            yy = r.y + 22 + 23 * i
            self._yaz(ekran, tus, (r.x + 18, yy), 16)
            self._yaz(ekran, is_, (r.x + 130, yy), 16, c.RENK_YAZI_SOLUK)
        ekran.set_clip(None)

        boy = r.bottom - ust + 4
        self._en_cok_kayma = max(boy - gorunen.h, 0)
        if self._en_cok_kayma:                      # nerede olduğunu gösteren ince çubuk
            cubuk = max(gorunen.h * gorunen.h // boy, 30)
            yy = gorunen.y + (gorunen.h - cubuk) * self._kayma // self._en_cok_kayma
            pygame.draw.rect(ekran, (92, 104, 118), (self.alan.right - 11, yy, 4, cubuk), border_radius=2)

    def _alt_kisim(self, ekran, d, sol):
        """Notlar ve hız düğmeleri."""
        for i, (yazi, renk) in enumerate(reversed(d["notlar"])):
            self._yaz(ekran, yazi, (sol, self.gecis.y - 22 - 24 * i), 16, renk)
        acik, r = d["gecis_acik"], self.gecis
        pygame.draw.rect(ekran, (58, 70, 84) if r.collidepoint(pygame.mouse.get_pos()) else c.RENK_DUGME,
                         r, border_radius=10)
        if not acik:
            pygame.draw.rect(ekran, c.RENK_SINIR, r, 2, border_radius=10)
        self._yaz(ekran, f"Bölge geçişi: {'Açık' if acik else 'Kapalı'}", r.center, 16,
                  c.RENK_YAZI if acik else c.RENK_SINIR, hiza="orta")
        for h, r in self.dugmeler.items():
            secili = h == d["hiz"]
            renk = c.RENK_OTCUL if secili else c.RENK_DUGME
            if not secili and r.collidepoint(pygame.mouse.get_pos()):
                renk = (58, 70, 84)
            pygame.draw.rect(ekran, renk, r, border_radius=10)
            self._yaz(ekran, f"{h}x" if h else "Duraklat", r.center, 16, kalin=False, hiza="orta")

    def _bolge_tablosu(self, ekran, y, d):
        """Her bölgenin nüfusu ve gen ortalamaları: üstte otçul, altta etçil."""
        sayi, gen = d["bolgeler"]
        satir = 2 + len(GEN_YAZILARI)
        r = self._kart(ekran, y, 24 + 21 * 2 * satir, c.RENK_SINIR if not d["gecis_acik"] else (62, 74, 88))
        sutun = [r.right - 18 - 82 * (2 - b) for b in range(3)]
        yy = r.y + 19
        for t, (ad, renk) in enumerate((("Otçul", c.RENK_OTCUL), ("Etçil", c.RENK_ETCIL))):
            self._yaz(ekran, ad, (r.x + 18, yy), 16, renk, kalin=True)
            for x, bolge in zip(sutun, BOLGELER):
                self._yaz(ekran, bolge, (x, yy), 15, renk, hiza="sag")
            satirlar = [("sayı", [sayi_yaz(n) for n in sayi[t]])]
            satirlar += [(f"gen: {g}", [ondalik(v) for v in gen[t, :, i]]) for i, g in enumerate(GEN_YAZILARI)]
            for ad, degerler in satirlar:
                yy += 21
                self._yaz(ekran, ad, (r.x + 18, yy), 15, c.RENK_YAZI_SOLUK)
                for x, yazi in zip(sutun, degerler):
                    self._yaz(ekran, yazi, (x, yy), 15, hiza="sag")
            yy += 29
        return r.bottom + 10

    def _tur_tablosu(self, ekran, y, d):
        """Nesil, doğum, ölüm sebepleri ve gen ortalamaları. Sütunlar tür."""
        olum = d["olumler"]
        satirlar = [("tür sayısı", d["turler"]), ("en ileri nesil", d["nesil"]), ("doğan yavru", d["dogumlar"])]
        satirlar += [(ad, olum[:, sebep]) for ad, sebep in (
            ("ölen: avlanma", AV), ("ölen: açlık", ACLIK),
            ("ölen: susuzluk", SUSUZLUK), ("ölen: yaşlılık", YASLILIK))]
        satirlar = [(ad, [sayi_yaz(n) for n in ikili]) for ad, ikili in satirlar]
        # Oran genleri: 1,00 türün başlangıç değeridir.
        satirlar += [(f"gen: {ad}", [ondalik(n) for n in ikili])
                     for ad, ikili in zip(GEN_YAZILARI, d["genler"].T)]
        if d["beyinler"] is not None:
            satirlar += [(f"beyin: {ad}", [ondalik(n) for n in ikili])
                         for ad, ikili in zip(("bağ", "ara düğüm"), d["beyinler"].T)]

        r = self._kart(ekran, y, 22 + 23 * (len(satirlar) + 1), (62, 74, 88))
        s1, s2 = r.right - 110, r.right - 18
        self._yaz(ekran, "Otçul", (s1, r.y + 22), 16, c.RENK_OTCUL, hiza="sag")
        self._yaz(ekran, "Etçil", (s2, r.y + 22), 16, c.RENK_ETCIL, hiza="sag")
        for i, (ad, ikili) in enumerate(satirlar):
            yy = r.y + 45 + 23 * i
            self._yaz(ekran, ad, (r.x + 18, yy), 16, c.RENK_YAZI_SOLUK)
            for x, yazi in zip((s1, s2), ikili):
                self._yaz(ekran, yazi, (x, yy), 16, hiza="sag")
        return r.bottom + 10

    def tiklanan_hiz(self, yer):
        return next((h for h, r in self.dugmeler.items() if r.collidepoint(yer)), None)

    def tiklanan_sekme(self, yer):
        return next((i for i, r in enumerate(self.sekmeler) if r.collidepoint(yer)), None)

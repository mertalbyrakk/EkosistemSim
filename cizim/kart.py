"""Canlı kartları: üstüne gelince küçük bilgi kutusu, tıklayınca inceleme kartı."""
import colorsys

import pygame

import config as c
from cizim import beyin_cizim
from cizim.yazi import ondalik, sayi_yaz, sure_yaz
from sim.canlilar import ETCIL, RENK
from sim.demet import MESGUL_ADLARI, NIYET_ADLARI

# Orandaki genlerin ekrandaki adları (sıra config.GEN_ADLARI ile aynı, renk ayrı gösterilir).
GEN_YAZILARI = ("boyut", "hız", "görme", "metabolizma", "üreme eşiği")
_ZEMIN = (21, 28, 36)
_OLUK = (48, 57, 68)


def _tur_adi(k, i):
    return "Etçil" if k.tur[i] == ETCIL else "Otçul"


def _tur_rengi(k, i):
    return c.RENK_ETCIL if k.tur[i] == ETCIL else c.RENK_OTCUL


def _niyet(k, i):
    if k.bolunme[i] > 0:
        return "bölünüyor"
    niyet = int(k.niyet[i])
    return (MESGUL_ADLARI.get(niyet) if k.mesgul[i] else None) or NIYET_ADLARI[niyet]


def _yavru_mu(k, i):
    """Bölünen ebeveyn de küçülür ama yavru sayılmaz."""
    return k.buyume[i] < 1 and k.ebeveyn[i] >= 0 and k.yavru[i] == 0


def _ihtiyaclar(k, i):
    return (("Açlık", k.aclik[i], c.RENK_UYARI), ("Susuzluk", 1 - k.su[i], c.RENK_SU),
            ("Hız", k.hiz_an[i] / k.kosma[i], c.RENK_HIZ))


class Kartlar:
    def __init__(self, yaz):
        self._yaz = yaz
        self.alan = pygame.Rect(0, 0, 0, 0)         # açık inceleme kartı, kapalıysa boş
        self.kapat = pygame.Rect(0, 0, 0, 0)

    def _cerceve(self, ekran, r, renk):
        pygame.draw.rect(ekran, _ZEMIN, r, border_radius=10)
        pygame.draw.rect(ekran, renk, r, 2, border_radius=10)

    def _cubuk(self, ekran, r, y, ad, oran, renk, x=106):
        self._yaz(ekran, ad, (r.x + 16, y), 15, c.RENK_YAZI_SOLUK)
        oluk = pygame.Rect(r.x + x, y - 5, r.w - x - 16, 11)
        pygame.draw.rect(ekran, _OLUK, oluk, border_radius=5)
        dolu = round(oluk.w * min(max(oran, 0), 1))
        if dolu >= 3:
            pygame.draw.rect(ekran, renk, (oluk.x, oluk.y, dolu, oluk.h), border_radius=5)

    def bilgi_kutusu(self, ekran, alan, merkez, halka, k, i):
        """Canlının yanında açlık, susuzluk, hız ve niyet. `alan`: taşmaması gereken bölge."""
        r = pygame.Rect(0, 0, 268, 150)
        r.midtop = merkez[0], merkez[1] + halka + 16
        if r.bottom > alan.bottom - 8:
            r.bottom = merkez[1] - halka - 16
        r.clamp_ip(alan.inflate(-16, -16))
        self._cerceve(ekran, r, _tur_rengi(k, i))
        yavru = " yavrusu" if _yavru_mu(k, i) else ""
        self._yaz(ekran, f"{_tur_adi(k, i)}{yavru} · {k.nesil[i]}. nesil", (r.x + 16, r.y + 23), 17,
                  kalin=True)
        self._yaz(ekran, _niyet(k, i), (r.x + 16, r.y + 49), 15, c.RENK_NIYET)
        for n, (ad, oran, renk) in enumerate(_ihtiyaclar(k, i)):
            self._cubuk(ekran, r, r.y + 79 + 24 * n, ad, oran, renk)

    # --- İnceleme kartı ---
    def kapali(self):
        self.alan = self.kapat = pygame.Rect(0, 0, 0, 0)

    def inceleme(self, ekran, dunya, i, sinir):
        """Takip edilen canlının kartı, haritanın sol üstünde. Beyni, `sinir` alanında yer varsa
        kartın altında, yoksa yanında durur."""
        k = dunya.canlilar
        etcil = k.tur[i] == ETCIL
        r = self.alan = pygame.Rect(20, 20, 340, 494 if etcil else 422)
        self._cerceve(ekran, r, _tur_rengi(k, i))
        self.kapat = pygame.Rect(r.right - 38, r.y + 9, 28, 28)
        cx, cy = self.kapat.center
        for s in (-1, 1):
            pygame.draw.line(ekran, c.RENK_YAZI_SOLUK, (cx - 6, cy - 6 * s), (cx + 6, cy + 6 * s), 2)
        self._yaz(ekran, f"{_tur_adi(k, i)} no {k.kimlik[i] + 1}", (r.x + 16, r.y + 24), 18, kalin=True)
        self._yaz(ekran, _niyet(k, i), (r.x + 16, r.y + 50), 15, c.RENK_NIYET)

        y = r.y + 78
        yas = sure_yaz(k.yas[i])
        if _yavru_mu(k, i):
            yas += " (yavru)"
        for ad, deger in (("Tür", f"{_tur_adi(k, i)} {k.grup[i]}"), ("Yaş", yas), ("Nesil", str(k.nesil[i])), ("Yavru sayısı", str(k.yavru[i])),
                          ("Ebeveyn", self._ebeveyn(k, k.ebeveyn[i]))):
            self._yaz(ekran, ad, (r.x + 16, y), 15, c.RENK_YAZI_SOLUK)
            self._yaz(ekran, deger, (r.right - 16, y), 15, hiza="sag")
            y += 22
        y += 8
        for ad, oran, renk in (*_ihtiyaclar(k, i)[:2], ("Can", k.can[i] / k.can_kap[i], c.RENK_YONCA)):
            self._cubuk(ekran, r, y, ad, oran, renk, 126)
            y += 22
        y = self._genler(ekran, r, y + 6, k, i, dunya.tur_ortalamasi(i))
        if etcil:
            self._et_kaynagi(ekran, r, y + 4, k, i)
        if c.BEYIN:
            altta = r.bottom + 10 + beyin_cizim.BOY <= sinir.bottom
            yer = (r.x, r.bottom + 10) if altta else (r.right + 10, r.y)
            self.alan = r.union(beyin_cizim.beyin_ciz(ekran, self._yaz, *yer, k, i))

    @staticmethod
    def _ebeveyn(k, kimlik):
        if kimlik < 0:
            return "yok, ilk nesil"
        yasiyor = (k.kimlik[k.yasiyor] == kimlik).any()
        return f"{kimlik + 1} ({'yaşıyor' if yasiyor else 'öldü'})"

    def _genler(self, ekran, r, y, k, i, ortalama):
        """Her gen için türün ortalamasından fark: sağa uzayan çubuk ortalamadan yüksek."""
        self._yaz(ekran, "Genler", (r.x + 16, y), 15, kalin=True)
        self._yaz(ekran, "türün ortalamasına göre", (r.right - 16, y), 13, c.RENK_YAZI_SOLUK, hiza="sag")
        orta, yari = r.x + 186, 52
        ust = y + 13
        for ad, deger, ort in zip(GEN_YAZILARI, k.genler[i], ortalama):
            y += 22
            fark = deger / ort - 1
            self._yaz(ekran, ad, (r.x + 16, y), 15, c.RENK_YAZI_SOLUK)
            pygame.draw.rect(ekran, _OLUK, (orta - yari, y - 5, 2 * yari, 11), border_radius=5)
            uzun = round(min(abs(fark) / c.KART_GEN_FARKI, 1) * yari)
            if uzun:
                pygame.draw.rect(ekran, c.RENK_SISTEM if fark > 0 else c.RENK_UYARI,
                                 (orta if fark > 0 else orta - uzun, y - 5, uzun, 11), border_radius=3)
            self._yaz(ekran, ondalik(deger), (r.right - 62, y), 15, hiza="sag")
            yuzde = round(100 * fark)
            isaret = "+" if yuzde > 0 else "−" if yuzde < 0 else ""
            self._yaz(ekran, f"{isaret}%{abs(yuzde)}", (r.right - 14, y), 13, c.RENK_YAZI_SOLUK,
                      hiza="sag")
        pygame.draw.line(ekran, (150, 160, 171), (orta, ust), (orta, y + 7))
        y += 22
        fark = (k.genler[i, RENK] - ortalama[RENK] + 180) % 360 - 180
        self._yaz(ekran, "renk", (r.x + 16, y), 15, c.RENK_YAZI_SOLUK)
        tur = k.tur[i]
        for x, ton in ((orta - yari, k.genler[i, RENK]), (orta + 4, ortalama[RENK])):
            rgb = colorsys.hsv_to_rgb(ton / 360, c.GOVDE_DOYGUNLUK[tur], c.GOVDE_PARLAKLIK[tur])
            pygame.draw.rect(ekran, [round(255 * v) for v in rgb], (x, y - 6, yari - 4, 13),
                             border_radius=5)
        self._yaz(ekran, f"{round(fark):+d}°".replace("-", "−"), (r.right - 14, y), 13,
                  c.RENK_YAZI_SOLUK, hiza="sag")
        return y + 22

    def _et_kaynagi(self, ekran, r, y, k, i):
        """Yediği etin ne kadarı kendi avından, ne kadarı bulduğundan geldi."""
        av, les = k.av_enerjisi[i], k.les_enerjisi[i]
        self._yaz(ekran, "Yediği et", (r.x + 16, y), 15, kalin=True)
        toplam = av + les
        if toplam <= 0:
            self._yaz(ekran, "henüz et yemedi", (r.right - 16, y), 13, c.RENK_YAZI_SOLUK, hiza="sag")
            return
        yuzde = round(100 * av / toplam)
        self._yaz(ekran, f"{sayi_yaz(toplam)} enerji", (r.right - 16, y), 13, c.RENK_YAZI_SOLUK,
                  hiza="sag")
        oluk = pygame.Rect(r.x + 16, y + 14, r.w - 32, 11)
        bol = round(oluk.w * av / toplam)
        for bas, en, renk in ((0, bol - 1, c.RENK_ETCIL), (bol + 1, oluk.w - bol - 1, c.RENK_UYARI)):
            if en > 1:
                pygame.draw.rect(ekran, renk, (oluk.x + bas, oluk.y, en, oluk.h), border_radius=3)
        self._yaz(ekran, f"kendi avı %{yuzde}", (r.x + 16, y + 40), 14, c.RENK_YAZI)
        self._yaz(ekran, f"bulduğu et %{100 - yuzde}", (r.right - 16, y + 40), 14, c.RENK_YAZI, hiza="sag")

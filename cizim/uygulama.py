"""Ana döngü: olaylar, zaman ve çizim sırası."""
import ctypes
import gc
import math
import os
import sys
import time

import numpy as np
import pygame

import config as c
from cizim.canli_cizim import CanliCizer
from cizim.kamera import Kamera
from cizim.kart import Kartlar
from cizim.mini_harita import MiniHarita
from cizim.panel import Panel
from cizim.sinir import Sinir
from cizim.yazi import Yazici
from cizim.zemin import Zemin
from sim.beden import SEBEP_ADLARI
from sim.canlilar import ETCIL
from sim.demet import KAC
from sim.dunya import Dunya


def _gercek_piksel():
    """Windows ölçeklemesi (%125 gibi) pencereyi büyütüp bulanıklaştırmasın."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except OSError:
            pass


class Uygulama:
    def __init__(self, seed, otcul=None, etcil=None, tam_ekran=True):
        _gercek_piksel()
        os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
        pygame.init()
        self.tam_ekran = tam_ekran
        self._pencere_ac()
        self._bekleme_yazisi("Ada oluşturuluyor…")
        self.dunya = Dunya(seed, otcul, etcil)
        self.zemin = Zemin(self.dunya.ada, self.dunya.agaclar, self.dunya.seed)
        self.cizer = CanliCizer()
        self.sinir = Sinir(self.dunya.ada)
        self.mini = MiniHarita(self.zemin, self.sinir)
        yaz = Yazici()
        self.panel, self.kartlar = Panel(yaz), Kartlar(yaz)
        self.kam = Kamera(*self._gorunum())
        self._yerlestir()

        self.hiz, self._onceki_hiz = 1, 1
        self._biriken = 0.0             # henüz işlenmemiş simülasyon süresi
        self.takip = None               # takip edilen canlının yeri
        self._takip_kimlik = -1         # yeri sonra bir yavruya geçebilir, kimliği geçmez
        self._takip_notu = None         # takip edilen öldüyse ne olduğu
        self._basili = None             # "mini", "kaydir" ya da None
        self._basma_yeri = (0, 0)
        self._kaydi = False
        self._cizim_suresi = 0.0
        self.fps, self.gercek_hiz = 0.0, 1.0
        self._olcum_sifirla()
        self.calisiyor = True
        # Kalıcı nesneleri çöp taramasının dışına al, yoksa saniyede bir 20 ms takılma olur.
        gc.collect()
        gc.freeze()

    # --- Pencere ---
    def _pencere_ac(self):
        if self.tam_ekran:
            self.ekran = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.ekran = pygame.display.set_mode(c.PENCERE_BOYUTU, pygame.RESIZABLE)
        pygame.display.set_caption("Ekosistem")

    def _gorunum(self):
        en, boy = self.ekran.get_size()
        return max(en - c.PANEL_EN, 200), boy

    def _yerlestir(self):
        self.kam.boyutlan(*self._gorunum())
        self.panel.yerlestir(*self.ekran.get_size())
        self.mini.yerlestir(self.ekran.get_height())

    def _bekleme_yazisi(self, metin):
        self.ekran.fill(c.RENK_DERIN)
        yazi = pygame.font.SysFont(c.YAZI_TIPLERI, 28).render(metin, True, c.RENK_YAZI)
        self.ekran.blit(yazi, yazi.get_rect(center=self.ekran.get_rect().center))
        pygame.display.flip()
        pygame.event.pump()

    # --- Hız ---
    def hiz_sec(self, hiz):
        if hiz == 0 and self.hiz == 0:
            hiz = self._onceki_hiz          # duraklat düğmesi ikinci basışta devam ettirir
        if self.hiz:
            self._onceki_hiz = self.hiz
        self.hiz = hiz
        self._olcum_sifirla()

    def gecisi_degistir(self):
        self.dunya.gecisi_sec(not self.dunya.gecis_acik)

    def _olcum_sifirla(self):
        self._olcum_bas = time.perf_counter()
        self._olcum_kare = self._olcum_adim = 0
        self.gercek_hiz = float(getattr(self, "hiz", 1))

    def _olc(self, adim):
        self._olcum_kare += 1
        self._olcum_adim += adim
        gecen = time.perf_counter() - self._olcum_bas
        if gecen >= c.HIZ_OLCUM_SURESI:
            self.fps = self._olcum_kare / gecen
            gercek = self._olcum_adim * c.ADIM_SURESI / gecen
            self._olcum_sifirla()
            self.gercek_hiz = gercek

    def _simule_et(self, dt):
        """Geçen süre kadar sabit adım atar. Yetişemezse kalanı bırakır, ekran donmaz."""
        if not self.hiz:
            return 0
        self._biriken += dt * self.hiz
        # Hızlı modda ekran daha seyrek çizilir, artan süre simülasyona kalır.
        butce = c.SIM_BUTCE_1X if self.hiz == 1 else max(
            1 / c.EN_AZ_CIZIM_FPS - self._cizim_suresi, c.SIM_BUTCE_1X)
        son = time.perf_counter() + butce
        adim = 0
        while self._biriken >= c.ADIM_SURESI:
            self.dunya.adim()
            self._biriken -= c.ADIM_SURESI
            adim += 1
            if time.perf_counter() > son:
                self._biriken %= c.ADIM_SURESI
                break
        return adim

    # --- Olaylar ---
    def _fare_altindaki(self, yer):
        """Fareye en yakın canlının numarası ya da None."""
        if (yer[0] >= self.kam.en or self.mini.alan.collidepoint(yer)
                or self.kartlar.alan.collidepoint(yer)):
            return None
        k = self.dunya.canlilar
        x, y = self.kam.dunyaya(*yer)
        pay = c.SECIM_PAYI / self.kam.zoom
        no = self.dunya.yakindakiler(x, y, float(k.yaricap.max()) * 1.5 + pay)
        if not no.size:
            return None
        uzak = np.hypot(k.x[no] - x, k.y[no] - y) - k.yaricap[no]
        i = int(uzak.argmin())
        return int(no[i]) if uzak[i] <= pay else None

    def olay(self, o):
        if o.type == pygame.QUIT:
            self.calisiyor = False
        elif o.type == pygame.VIDEORESIZE:
            self.ekran = pygame.display.get_surface()
            self._yerlestir()
        elif o.type == pygame.KEYDOWN:
            self._tus(o.key)
        elif o.type == pygame.MOUSEWHEEL:
            yer = pygame.mouse.get_pos()
            if yer[0] < self.kam.en:
                self.kam.yakinlas(o.y, *yer)
            else:
                self.panel.kaydir(o.y)
        elif o.type == pygame.MOUSEBUTTONDOWN and o.button == 1:
            self._bas(o.pos)
        elif o.type == pygame.MOUSEMOTION and self._basili:
            self._surukle(o.pos, o.rel)
        elif o.type == pygame.MOUSEBUTTONUP and o.button == 1:
            if self._basili == "kaydir" and not self._kaydi:
                self.takip = self._fare_altindaki(o.pos)
                if self.takip is not None:
                    k = self.dunya.canlilar
                    self._takip_kimlik = int(k.kimlik[self.takip])
                    self._takip_turu = "etçil" if k.tur[self.takip] == ETCIL else "otçul"
                self._takip_notu = None
            self._basili = None

    def _tus(self, tus):
        if tus == pygame.K_SPACE:
            self.hiz_sec(0)
        elif tus in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.hiz_sec(c.HIZLAR[tus - pygame.K_1])
        elif tus in (pygame.K_KP1, pygame.K_KP2, pygame.K_KP3):
            self.hiz_sec(c.HIZLAR[tus - pygame.K_KP1])
        elif tus == pygame.K_ESCAPE:
            self.takip = None
        elif tus == pygame.K_TAB:
            self.panel.sekme = 1 - self.panel.sekme
        elif tus == pygame.K_s:
            self.gecisi_degistir()
        elif tus == pygame.K_g:
            self.dunya.genleri_dagit()
        elif tus == pygame.K_b:
            self.dunya.genleri_sifirla()
        elif tus == pygame.K_F11:
            self.tam_ekran = not self.tam_ekran
            self._pencere_ac()
            self._yerlestir()

    def _bas(self, yer):
        self._basma_yeri, self._kaydi = yer, False
        if self.panel.alan.collidepoint(yer):
            hiz, sekme = self.panel.tiklanan_hiz(yer), self.panel.tiklanan_sekme(yer)
            if hiz is not None:
                self.hiz_sec(hiz)
            elif sekme is not None:
                self.panel.sekme = sekme
            elif self.panel.gecis.collidepoint(yer):
                self.gecisi_degistir()
            elif self.panel.kapat.collidepoint(yer):
                self.calisiyor = False
        elif self.kartlar.alan.collidepoint(yer):
            if self.kartlar.kapat.collidepoint(yer):
                self.takip = None
        elif self.mini.alan.collidepoint(yer):
            self._basili = "mini"
            self._surukle(yer, (0, 0))
        else:
            self._basili = "kaydir"

    def _surukle(self, yer, fark):
        if self._basili == "mini":
            self.takip = None
            self.kam.git(*self.mini.dunyaya(*yer))
        elif self._kaydi:
            self.kam.kaydir(*fark)
        elif math.dist(yer, self._basma_yeri) >= c.SURUKLEME_ESIGI:
            self._kaydi = True
            self.takip = None
            self.kam.kaydir(yer[0] - self._basma_yeri[0], yer[1] - self._basma_yeri[1])

    # --- Çizim ---
    def _konum(self, i, ara):
        k = self.dunya.canlilar
        fark = (k.yon[i] - k.eski_yon[i] + math.pi) % (2 * math.pi) - math.pi
        return (k.eski_x[i] + (k.x[i] - k.eski_x[i]) * ara,
                k.eski_y[i] + (k.y[i] - k.eski_y[i]) * ara, k.eski_yon[i] + fark * ara)

    def _isaret(self, i, ara, koni):
        """İstenirse görüş konisini çizer, seçim halkasının yerini ve yarıçapını döndürür."""
        k = self.dunya.canlilar
        x, y, yon = self._konum(i, ara)
        sx, sy = self.kam.ekrana(x, y)
        if koni:
            r = k.gorus[i] * self.dunya.ada.gorus_orani(x, y) * self.kam.zoom
            yari = math.radians(c.GORUS_ACISI[k.tur[i]]) / 2
            n = 2 * math.ceil(r) + 5
            tuval = pygame.Surface((n, n), pygame.SRCALPHA)
            m = n / 2
            kenar = [(m, m)] + [(m + r * math.cos(t), m + r * math.sin(t))
                                for t in np.linspace(yon - yari, yon + yari, 33)]
            pygame.draw.polygon(tuval, (225, 235, 225, 45), kenar)
            pygame.draw.aalines(tuval, (235, 242, 235, 150), True, kenar)
            self.ekran.blit(tuval, (sx - m, sy - m))
        halka = max(k.yaricap[i] * self.kam.zoom * 1.75, 9)
        return (sx, sy), halka

    def _hedef_cizgisi(self, i, ara):
        """Canlıdan baktığı hedefe kesikli ince çizgi."""
        k = self.dunya.canlilar
        if k.hedef[i] < 0 and k.niyet[i] != KAC:
            return
        x, y, _ = self._konum(i, ara)
        bas = pygame.Vector2(self.kam.ekrana(x, y))
        yol = pygame.Vector2(self.kam.ekrana(k.hedef_x[i], k.hedef_y[i])) - bas
        uzunluk = yol.length()
        if uzunluk < 1:
            return
        yol /= uzunluk
        p = k.yaricap[i] * self.kam.zoom
        while p < uzunluk:
            pygame.draw.aaline(self.ekran, (240, 244, 240), bas + yol * p,
                               bas + yol * min(p + 8, uzunluk))
            p += 14

    def _takibi_denetle(self):
        """Takip edilen öldüyse kamera orada kalır, panelde sebebi yazar."""
        i, k = self.takip, self.dunya.canlilar
        if i is not None and not (k.yasiyor[i] and k.kimlik[i] == self._takip_kimlik):
            ad = self._takip_turu
            self._takip_notu = f"Takip ettiğin {ad} {SEBEP_ADLARI[self.dunya.son_sebep[i]]}"
            self.takip = None

    def ciz(self):
        bas = time.perf_counter()
        ekran, kam, d = self.ekran, self.kam, self.dunya
        ara = min(self._biriken / c.ADIM_SURESI, 1.0)
        ekran.set_clip((0, 0, kam.en, kam.boy))
        self.zemin.ciz(ekran, kam)
        if not d.gecis_acik:
            self.sinir.ciz(ekran, kam)
        self.cizer.yonca_ciz(ekran, kam, d.yonca)
        ustunde = None if self._basili else self._fare_altindaki(pygame.mouse.get_pos())
        self.cizer.et_ciz(ekran, kam, d.etler)
        halkalar = {i: self._isaret(i, ara, koni=i == ustunde)
                    for i in {self.takip, ustunde} - {None}}
        self.cizer.ciz(ekran, kam, d.canlilar, ara,
                       kaba=kam.zoom_suruyor or self.hiz >= c.KABA_CIZIM_HIZI)
        for merkez, r in halkalar.values():
            pygame.draw.aacircle(ekran, (255, 255, 255), merkez, r, 2)
        odak = ustunde if ustunde is not None else self.takip
        if odak is not None:
            self._hedef_cizgisi(odak, ara)
        self.mini.ciz(ekran, kam, d.canlilar, sinirli=not d.gecis_acik)
        if self.takip is not None:
            self.kartlar.inceleme(ekran, d, self.takip,
                                  pygame.Rect(0, 0, kam.en, self.mini.alan.top - 10))
        else:
            self.kartlar.kapali()
        if ustunde is not None:
            self.kartlar.bilgi_kutusu(ekran, pygame.Rect(0, 0, kam.en, kam.boy), *halkalar[ustunde],
                                      d.canlilar, ustunde)
        ekran.set_clip(None)

        yetismiyor = self.hiz > 0 and self.gercek_hiz < self.hiz * c.HIZ_YETISME_PAYI
        if not self.hiz:
            hiz_yazisi = "duraklatıldı"
        elif yetismiyor:
            hiz_yazisi = f"{self.hiz}x (gerçekte {self.gercek_hiz:.1f}x)".replace(".", ",")
        else:
            hiz_yazisi = f"{self.hiz}x"
        notlar = [(f"{int(t) // 60}:{int(t) % 60:02d}  {yazi}", c.RENK_UYARI)
                  for t, yazi in d.olaylar[-c.EN_COK_NOT:]]
        if self.takip is None and self._takip_notu:
            notlar.append((self._takip_notu, c.RENK_YAZI_SOLUK))
        self.panel.ciz(ekran, dict(
            sayilar=d.sayilar(), fps=self.fps, hiz=self.hiz, hiz_yazisi=hiz_yazisi,
            yetismiyor=yetismiyor, seed=d.seed, sure=d.sure, zoom=kam.zoom, notlar=notlar,
            olumler=d.olumler, dogumlar=d.dogumlar, nesil=d.son_nesil, turler=d.turler.sayilar,
            gecis_acik=d.gecis_acik, bolgeler=d.bolge_ozeti() if self.panel.sekme == 1 else None,
            genler=d.gen_ortalamalari(), beyinler=d.beyin_ortalamalari() if c.BEYIN else None, gecmis=d.gecmis))
        pygame.display.flip()
        self._cizim_suresi = time.perf_counter() - bas

    # --- Döngü ---
    def kare(self, dt):
        for o in pygame.event.get():
            self.olay(o)
        adim = self._simule_et(dt)
        self._takibi_denetle()
        ara = min(self._biriken / c.ADIM_SURESI, 1.0)
        self.kam.guncelle(dt, None if self.takip is None else self._konum(self.takip, ara)[:2])
        self.ciz()
        self._olc(adim)

    def calistir(self):
        saat = pygame.time.Clock()
        while self.calisiyor:
            self.kare(min(saat.tick(c.HEDEF_FPS) / 1000, 0.25))
        pygame.quit()

"""Simülasyonun tamamı. Çizimden habersizdir, tek başına da çalışır."""
import hashlib

import numpy as np

import config as c
from sim.ada import Ada
from sim.agac import Agaclar
from sim.beden import AV, SEBEP_ADLARI, bolunecekler, yasat
from sim.canlilar import ETCIL, OTCUL, RENK, Canlilar
from sim.davranis import beyinle_karar, karar_ver
from sim.demet import AdaD, AgacD, ayar
from sim.et import Etler
from sim.gecmis import Gecmis
from sim.hareket import ayir, carpistir, hareket_et, sikisani_coz
from sim.izgara import Izgara
from sim.turler import Turler
from sim.yonca import Yonca

TUR_ADLARI = ("Otçul", "Etçil")


class Dunya:
    def __init__(self, seed, otcul=None, etcil=None, bolgesiz=False, gecis=None):
        """`bolgesiz`: karşılaştırma adası, her yeri aynı. `gecis`: bölgeler arası geçiş açık mı."""
        self.seed = int(seed)
        # Her parçanın kendi rastgele akışı var: birindeki değişiklik diğerini kaydırmaz.
        akis = [np.random.default_rng(s) for s in np.random.SeedSequence(self.seed).spawn(7)]
        self._rng_canli, self._rng_yonca, self._rng_test = akis[1:4]
        self._rng_dogum, self._rng_beyin = akis[5:7]
        self.ada = Ada(akis[0], bolgesiz)
        self.agaclar = t = Agaclar(akis[4], self.ada)
        self.canlilar = Canlilar(self._rng_canli, self.ada, t,
                                 c.BASLANGIC_OTCUL if otcul is None else otcul,
                                 c.BASLANGIC_ETCIL if etcil is None else etcil)
        self.yonca = Yonca(self._rng_yonca, self.ada, t)
        self.etler = Etler()
        self.adim_no = 0
        self.olumler = np.zeros((2, len(SEBEP_ADLARI)), np.int64)     # [tür, sebep]
        self.dogumlar = np.zeros(2, np.int64)
        self.son_nesil = np.ones(2, np.int64)                         # görülen en ileri nesil
        self.olaylar = []                                             # (süre, yazı)
        self.son_sebep = np.zeros(len(self.canlilar), np.int64)

        self._ayar = ayar()
        self._ada_d = AdaD(self.ada.engel, self.ada.icme, self.ada.gorus_carpani, self.ada.kural_agirlik, float(self.ada.hucre))
        self._agac_d = AgacD(t.x, t.y, t.r, t.bas, t.hucre, t.sutun, t.satir)
        self.gecis_acik = True
        if not (c.BOLGE_GECISI_ACIK if gecis is None else gecis):
            self.gecisi_sec(False)
        self._izgara = Izgara()
        self._izgarayi_kur()
        self.turler = Turler()
        self.gecmis = Gecmis()
        self.gecmis.kaydet(self)

    @property
    def sure(self):
        return self.adim_no * c.ADIM_SURESI

    def gecisi_sec(self, acik):
        """Bölgeler arası geçişi açar ya da kapatır. Kapanınca herkes o an bulunduğu bölgede kalır."""
        if acik == self.gecis_acik:
            return
        k, self.gecis_acik = self.canlilar, acik
        if acik:
            k.kat[:] = 0
        else:
            k.kat[:] = 1 + self.ada.bolge_no(k.x, k.y)
            k.hedef[:] = k.hedef_kimlik[:] = -1     # sınırın ötesindeki hedefler bırakılsın
            k.mesgul[:] = False

    def bolgeler(self):
        """Her canlının (ölülerin de) bölgesi, 0-2."""
        k = self.canlilar
        return self.ada.bolge_no(k.x, k.y) if self.gecis_acik else k.kat - 1

    def _izgarayi_kur(self):
        k = self.canlilar
        self._izgara.kur(k.x, k.y, k.yasiyor)

    def adim(self):
        k, a, ada, agac = self.canlilar, self._ayar, self._ada_d, self._agac_d
        k.eskiyi_sakla()
        veri = a, ada, self._izgara.demet, self.yonca.demet, self.etler.demet, self.adim_no
        if c.BEYIN:
            beyinle_karar(k.demet, k.beyin.demet, *veri)
        else:
            karar_ver(k.demet, *veri)
        r = self._rng_canli.standard_normal((2, len(k)))
        hareket_et(k.demet, a, ada, agac, r[0], r[1])
        self._izgarayi_kur()
        carpistir(k.demet, a, ada, agac, self._izgara.demet)
        sikisani_coz(k.demet, a, ada, agac, self._izgara.demet)
        olum = yasat(k.demet, a, ada, self.yonca.demet, self.etler.demet)
        for i in np.flatnonzero(olum):
            self._oldur(int(i), int(olum[i]))
        for i in bolunecekler(k.demet, a, self._izgara.demet):
            self._bol(i)
        self._izgarayi_kur()
        self.adim_no += 1
        if self.adim_no % c.YONCA_ADIM_ARALIK == 0:
            sure = c.YONCA_ADIM_ARALIK * c.ADIM_SURESI
            for no, enerji in zip(*self.etler.curut(sure)):
                self.yonca.besle(self.etler.x[no], self.etler.y[no], enerji)
            self.yonca.guncelle(self._rng_yonca, sure)
            k.buyut()
        if self.adim_no % c.TUR_OLCUM_ARALIK == 0:
            self._turleri_olc()
        self.gecmis.kaydet(self)

    def _bol(self, i):
        k = self.canlilar
        y = k.bol(self._rng_dogum, i, self._rng_beyin)
        ayir(k.demet, i, y, self._ayar, self._ada_d, self._agac_d)
        if len(k) > self.son_sebep.size:
            self.son_sebep = np.concatenate(
                [self.son_sebep, np.zeros(len(k) - self.son_sebep.size, np.int64)])
        tur = k.tur[i]
        self.dogumlar[tur] += 1
        self.son_nesil[tur] = max(self.son_nesil[tur], k.nesil[y])

    def _turleri_olc(self):
        for t, olay, tur in self.turler.olc(self):
            ad = f"{TUR_ADLARI[t]} {tur.no}"
            if olay == "doğdu":
                self.olaylar.append((self.sure, f"Yeni tür doğdu: {ad} ({tur.nesil:.0f}. nesil)"))
            elif olay == "karıştı":
                self.olaylar.append((self.sure, f"{ad} yeniden diğerlerine benzedi"))
            elif self.turler.yasayan[t]:            # son tür bittiyse yok oluş zaten yazıldı
                self.olaylar.append((self.sure, f"{ad} türü yok oldu"))

    def _oldur(self, i, sebep):
        k = self.canlilar
        k.yasiyor[i] = False
        # Et, bedenin iriliğine ve ölürken kalan enerjiye bağlıdır.
        self.etler.ekle(k.x[i], k.y[i], c.ET_KUTLE_ENERJI * k.kutle[i]
                        + c.ET_DEPO_PAYI * (k.enerji[i] + k.mide[i]),
                        k.katil[i] if sebep == AV else -1,
                        k.kat[i] or 1 + int(self.ada.bolge_no(k.x[i], k.y[i])))
        self.son_sebep[i] = sebep
        self.olumler[k.tur[i], sebep] += 1
        if not (k.yasiyor & (k.tur == k.tur[i])).any():
            ad = "Etçiller" if k.tur[i] == ETCIL else "Otçullar"
            self.olaylar.append((self.sure, f"{ad} {self.son_nesil[k.tur[i]]}. nesilde yok oldu"))

    def yakindakiler(self, x, y, r):
        """Noktaya en çok r uzaklıktaki canlıların numaraları."""
        return self._izgara.yakinlar(x, y, r)

    def sayilar(self):
        """(otçul, etçil, yonca, et)"""
        n = np.bincount(self.canlilar.tur[self.canlilar.yasiyor], minlength=2)
        return int(n[OTCUL]), int(n[ETCIL]), int(self.yonca.sayi.sum()), self.etler.sayi

    def gen_ortalamalari(self):
        """[tür, gen] ortalamaları. Türden kimse yoksa NaN."""
        k = self.canlilar
        sonuc = np.full((2, len(c.GEN_ADLARI)), np.nan)
        for t in (OTCUL, ETCIL):
            gen = k.genler[k.yasiyor & (k.tur == t)]
            if len(gen):
                sonuc[t] = self._ortalama(gen)
        return sonuc

    def bolge_ozeti(self):
        """Bölge bölge (sayılar [tür, bölge], gen ortalamaları [tür, bölge, gen]). Kimse yoksa NaN."""
        k, bolge = self.canlilar, self.bolgeler()
        sayi, gen = np.zeros((2, 3), np.int64), np.full((2, 3, len(c.GEN_ADLARI)), np.nan)
        for t in (OTCUL, ETCIL):
            for b in range(3):
                g = k.genler[k.yasiyor & (k.tur == t) & (bolge == b)]
                sayi[t, b] = len(g)
                if len(g):
                    gen[t, b] = self._ortalama(g)
        return sayi, gen

    def beyin_ortalamalari(self):
        """[tür, (bağ, ara düğüm)] ortalamaları. Türden kimse yoksa NaN."""
        k = self.canlilar
        sonuc = np.full((2, 2), np.nan)
        for t in (OTCUL, ETCIL):
            no = k.yasiyor & (k.tur == t)
            if no.any():
                sonuc[t] = k.beyin.sayi[no].mean(), k.beyin.dugum[no].mean()
        return sonuc

    def tur_ortalamasi(self, i):
        """Canlının kendi türündekilerin gen ortalaması."""
        k = self.canlilar
        return self._ortalama(k.genler[k.yasiyor & (k.tur == k.tur[i]) & (k.grup == k.grup[i])])

    @staticmethod
    def _ortalama(gen):
        ort = gen.mean(axis=0)
        ton = np.radians(gen[:, RENK])              # renk tonu çember üstünde: 359 ile 1'in ortası 0
        ort[RENK] = np.degrees(np.arctan2(np.sin(ton).mean(), np.cos(ton).mean())) % 360
        return ort

    def genleri_dagit(self):
        self.canlilar.genleri_dagit(self._rng_test)

    def genleri_sifirla(self):
        self.canlilar.genleri_sifirla()

    def parmak_izi(self):
        """Bütün durumun özeti. Aynı seed ve aynı adımda hep aynı çıkmalı."""
        h = hashlib.sha256()
        for dizi in (self.ada.su_mesafe, self.ada.bolge, self.agaclar.x, self.agaclar.r,
                     *self.canlilar.demet, *self.canlilar.beyin.demet, self.canlilar.genler, self.yonca.boy,
                     self.yonca.gubre, self.etler.enerji, self.etler.x):
            h.update(np.ascontiguousarray(dizi).tobytes())
        return h.hexdigest()

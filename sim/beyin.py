"""Beyin: her canlının küçük sinir ağı. NEAT gibi hem ağırlıkları hem yapısı evrilir.

Ağ bugünkü davranışa yakın birkaç bağla başlar. Bölünürken yavruda ağırlıklar oynar, yeni bağ
ya da düğüm eklenebilir, bağ silinebilir. Üreme bölünmeyle olduğu için NEAT'in iki ebeveyni
eşleştiren kısmı (çaprazlama ve yenilik numaraları) yoktur. Seçilimi doğanın kendisi yapar."""
import math
from collections import namedtuple

import numpy as np
from numba import njit

import config as c

GIRDILER = ("sabit", "açlık", "susuzluk", "karşı tür var", "karşı tür yakın", "besin yakın",
            "su yakın", "mide dolu", "yiyordu", "içiyordu")
CIKTILAR = ("ye", "iç", "kaç", "gez", "hız")
SABIT, ACLIK, SUSUZLUK, KARSI_VAR, KARSI_YAKIN, BESIN, SU_YAKIN, MIDE, YIYORDU, ICIYORDU = range(10)
YE, IC, KACIS, GEZME, HIZ_ISTEGI = range(5)
G, C = len(GIRDILER), len(CIKTILAR)         # düğümler: önce girdiler, sonra çıktılar, sonra gizliler

# sayi: bağ sayısı, dugum: gizli düğüm sayısı. Bağlar hedefin derinliğine göre sıralıdır.
BeyinD = namedtuple("BeyinD", "sayi dugum kaynak hedef agirlik derinlik girdi cikti")


def _baslangic():
    """Sabit kuralların karşılığı olan bağlar: (kaynak, hedef, ağırlık)."""
    esik, surdur = c.IHTIYAC_BASLA, c.IHTIYAC_BASLA - c.IHTIYAC_BITIR
    return ((ACLIK, YE, 1.0), (YIYORDU, YE, surdur), (SUSUZLUK, IC, 1.0), (ICIYORDU, IC, surdur),
            (KARSI_VAR, KACIS, 2.0), (SABIT, GEZME, esik), (KARSI_VAR, HIZ_ISTEGI, 1.0))


class Beyinler:
    def __init__(self, n):
        bag, dugum = c.BEYIN_EN_COK_BAG, G + C + c.BEYIN_EN_COK_DUGUM
        self.sayi = np.zeros(n, np.int64)
        self.dugum = np.zeros(n, np.int64)
        self.kaynak = np.zeros((n, bag), np.int64)
        self.hedef = np.zeros((n, bag), np.int64)
        self.agirlik = np.zeros((n, bag))
        self.derinlik = np.zeros((n, dugum))    # girdi 0, çıktı 1, gizliler arada
        self.derinlik[:, G:G + C] = 1.0
        self.girdi = np.zeros((n, G))           # son karardaki değerler, yalnızca gösterim için
        self.cikti = np.zeros((n, C))
        ilk = _baslangic()
        self.sayi[:] = len(ilk)
        for i, (kaynak, hedef, w) in enumerate(ilk):
            self.kaynak[:, i], self.hedef[:, i], self.agirlik[:, i] = kaynak, G + hedef, w
        self._demetle()

    def _demetle(self):
        self.demet = BeyinD(*[getattr(self, ad) for ad in BeyinD._fields])

    def ikiye_katla(self):
        for ad in BeyinD._fields:
            a = getattr(self, ad)
            setattr(self, ad, np.concatenate([a, np.zeros_like(a)]))
        self._demetle()

    def buyukluk(self, no=slice(None)):
        """Enerji harcayan parçaların sayısı."""
        return self.sayi[no] + self.dugum[no]

    def aktar(self, rng, i, y):
        """i'nin beynini mutasyonla y'ye geçirir. i'ninki değişmez."""
        for ad in BeyinD._fields:
            getattr(self, ad)[y] = getattr(self, ad)[i]
        n = self.sayi[y]
        oynar = rng.random(n) < c.BEYIN_AGIRLIK_ORANI
        self.agirlik[y, :n] += oynar * rng.normal(0, c.BEYIN_AGIRLIK_MUTASYON, n)
        sans = rng.random(3)
        if sans[0] < c.BEYIN_DUGUM_EKLE:
            self._dugum_ekle(rng, y)
        if sans[1] < c.BEYIN_BAG_EKLE:
            self._bag_ekle(rng, y)
        if sans[2] < c.BEYIN_BAG_SIL:
            self._bag_sil(rng, y)

    def _sirala(self, y):
        n = self.sayi[y]
        sira = np.argsort(self.derinlik[y, self.hedef[y, :n]], kind="stable")
        for dizi in (self.kaynak, self.hedef, self.agirlik):
            dizi[y, :n] = dizi[y, sira]

    def _dugum_ekle(self, rng, y):
        """Bir bağın ortasına düğüm koyar: önce aynı işi görür, sonraki mutasyonlar ayrıştırır."""
        n, d = self.sayi[y], self.dugum[y]
        if not n or n >= c.BEYIN_EN_COK_BAG or d >= c.BEYIN_EN_COK_DUGUM:
            return
        b, yeni = rng.integers(n), G + C + d
        a, h = self.kaynak[y, b], self.hedef[y, b]
        self.derinlik[y, yeni] = (self.derinlik[y, a] + self.derinlik[y, h]) / 2
        self.kaynak[y, n], self.hedef[y, n], self.agirlik[y, n] = yeni, h, self.agirlik[y, b]
        self.hedef[y, b], self.agirlik[y, b] = yeni, 1.0
        self.dugum[y] += 1
        self.sayi[y] += 1
        self._sirala(y)

    def _bag_ekle(self, rng, y):
        """İleri doğru, henüz olmayan rastgele bir bağ."""
        n = self.sayi[y]
        if n >= c.BEYIN_EN_COK_BAG:
            return
        der = self.derinlik[y, :G + C + self.dugum[y]]
        ileri = der[:, None] < der[None, :]
        ileri[self.kaynak[y, :n], self.hedef[y, :n]] = False
        aday = np.argwhere(ileri)
        if len(aday):
            self.kaynak[y, n], self.hedef[y, n] = aday[rng.integers(len(aday))]
            self.agirlik[y, n] = rng.normal(0, c.BEYIN_YENI_BAG)
            self.sayi[y] += 1
            self._sirala(y)

    def _bag_sil(self, rng, y):
        """Bir bağı siler, girdisi ya da çıktısı kalmayan gizli düğümleri de kaldırır."""
        n = self.sayi[y]
        if n <= 1:
            return
        kal = np.arange(n) != rng.integers(n)
        kaynak, hedef = self.kaynak[y, :n], self.hedef[y, :n]
        while True:
            gizli = np.arange(G + C, G + C + self.dugum[y])
            bos = gizli[~(np.isin(gizli, kaynak[kal]) & np.isin(gizli, hedef[kal]))]
            yeni = kal & ~np.isin(kaynak, bos) & ~np.isin(hedef, bos)
            if (yeni == kal).all():
                break
            kal = yeni
        # Kalan düğümler yeniden numaralanır.
        yasar = np.concatenate([np.arange(G + C), np.setdiff1d(gizli, bos)])
        esle = np.zeros(self.derinlik.shape[1], np.int64)
        esle[yasar] = np.arange(yasar.size)
        m = int(kal.sum())
        w = self.agirlik[y, :n][kal]
        self.kaynak[y, :m], self.hedef[y, :m], self.agirlik[y, :m] = esle[kaynak[kal]], esle[hedef[kal]], w
        der = self.derinlik[y, yasar]
        self.derinlik[y, :] = 0
        self.derinlik[y, :yasar.size] = der
        self.sayi[y], self.dugum[y] = m, yasar.size - G - C


@njit(cache=True)
def dusun(b, i, deger):
    """i'nin girdilerinden çıktılarını hesaplar. `deger`: en az düğüm sayısı kadar geçici yer."""
    for n in range(deger.size):
        deger[n] = b.girdi[i, n] if n < G else 0.0
    for n in range(b.sayi[i]):
        a = b.kaynak[i, n]
        v = math.tanh(deger[a]) if a >= G + C else deger[a]
        deger[b.hedef[i, n]] += b.agirlik[i, n] * v
    for n in range(C):
        b.cikti[i, n] = deger[G + n]


# --- Ölçüm: bu beyin ne yapardı? ---
def dene(beyin, no, **girdiler):
    """Verilen durumda `no`daki beyinlerin çıktıları, [canlı, çıktı]. Kimseyi etkilemez.

    Örnek: dene(b, no, aclik=0.5, karsi_var=1). Verilmeyen girdiler 0'dır, sabit girdi 1."""
    adlar = dict(aclik=ACLIK, susuzluk=SUSUZLUK, karsi_var=KARSI_VAR, karsi_yakin=KARSI_YAKIN,
                 besin=BESIN, su=SU_YAKIN, mide=MIDE, yiyordu=YIYORDU, iciyordu=ICIYORDU)
    girdi = np.zeros((len(no), G))
    girdi[:, SABIT] = 1
    for ad, deger in girdiler.items():
        girdi[:, adlar[ad]] = deger
    kopya = BeyinD(*[getattr(beyin, ad)[no] for ad in BeyinD._fields[:-2]], girdi,
                   np.zeros((len(no), C)))
    deger = np.zeros(beyin.derinlik.shape[1])
    for i in range(len(no)):
        dusun(kopya, i, deger)
    return kopya.cikti


def esik(beyin, no, ihtiyac, cikti):
    """Canlının gezmeyi bırakıp işe koyulduğu en düşük açlık ya da susuzluk (ortanca)."""
    seviye = np.linspace(0.05, 1, 20)
    ister = np.array([(o := dene(beyin, no, **{ihtiyac: s}))[:, cikti] > o[:, GEZME] for s in seviye])
    return float(np.median(np.where(ister.any(axis=0), seviye[ister.argmax(axis=0)], 1.0)))


def kacan_payi(beyin, no):
    """Orta aç ve önünde yonca varken yakında bir avcı gören otçulların ne kadarı kaçardı."""
    o = dene(beyin, no, aclik=0.5, besin=0.5, karsi_var=1, karsi_yakin=0.7)
    return float((o[:, KACIS] > np.maximum(o[:, YE], o[:, GEZME])).mean())

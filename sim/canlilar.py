"""Canlıların verisi: her özellik ayrı bir dizi, i. eleman i. canlıya ait."""
from collections import namedtuple

import numpy as np

import config as c
from sim.beden import YARIM_BOY
from sim.beyin import Beyinler

OTCUL, ETCIL = 0, 1
BOYUT, HIZ, GORME, METABOLIZMA, UREME_ESIGI, RENK = range(6)

_BASLANGIC = np.array([c.OTCUL_GENLER, c.ETCIL_GENLER])

_ONDALIK = """
x y yon donus tempo faz hiz_an eski_x eski_y eski_yon eski_faz
yaricap kutle yurume kosma gorus enerji_kap can_kap
enerji mide su can yas omur korku kacis_yon hedef_x hedef_y isirik_bekle
sikisma cekilme_yon
buyume metabolizma harcama_kutle goz_harcama ureme_enerji
bolunme ureme_bekle hiz_istegi
av_enerjisi les_enerjisi
""".split()
_TAMSAYI = "tur kimlik niyet hedef hedef_kimlik nesil ebeveyn yavru katil grup kat".split()

# hiz_istegi: hedefe giderken yürüme (0) ile koşma (1) arasında nerede.
# sikisma: artıysa ilerleyemediği, eksiyse geri çekileceği süre.
# bolunme: gövdesi ayrılırken kalan süre (0: bölünmüyor). ureme_bekle: yeniden bölünmeye kalan.
# av_enerjisi, les_enerjisi: yediği etin ne kadarı kendi avından, ne kadarı bulduğundan.
# katil: avlandıysa son ısıranın kimliği. Üçü de yalnızca ölçümdür.
# grup: türünün numarası (sim/turler.py). Yavru, ilk ölçüme dek ebeveyninin türünde sayılır.
# kat: sınırlar kapalıyken 1 + kalacağı bölge, açıkken 0 (sim/ada.py katmanları).
# hedef: niyete göre yonca hücresi, canlı ya da et numarası; su için 0; hedef yoksa -1.
CanliD = namedtuple("CanliD", _ONDALIK + _TAMSAYI + ["yasiyor", "mesgul"])


class Canlilar:
    """Ölen canlının yeri boş kalır (yasiyor=False) ve sonra doğan bir yavruya verilir.
    Bir canlıyı zaman içinde tanımak için yeri değil `kimlik` kullanılır."""

    def __init__(self, rng, ada, agaclar, otcul, etcil):
        n = otcul + etcil
        for ad in _ONDALIK:
            setattr(self, ad, np.zeros(n))
        for ad in _TAMSAYI:
            setattr(self, ad, np.zeros(n, np.int64))
        self.yasiyor = np.ones(n, np.bool_)
        self.mesgul = np.zeros(n, np.bool_)         # şu an yiyor ya da içiyor
        self.genler = np.empty((n, len(c.GEN_ADLARI)))
        self.beyin = Beyinler(n)
        self._demetle()

        self.tur[otcul:] = ETCIL
        self.kimlik[:] = np.arange(n)
        self._sonraki_kimlik = n
        self.hedef[:] = self.hedef_kimlik[:] = self.ebeveyn[:] = -1
        self.nesil[:] = self.grup[:] = 1
        self.buyume[:] = 1.0                        # başlangıçtakiler yetişkin
        self.genler[:] = _BASLANGIC[self.tur]
        self.bedeni_hesapla()

        self.x[:], self.y[:] = self._yer_sec(rng, ada, agaclar, n)
        self.yon[:] = rng.uniform(-np.pi, np.pi, n)
        self.tempo[:] = rng.uniform(*c.TEMPO_ARALIK, n)         # yürüme hızının oranı
        self.faz[:] = rng.uniform(0, 2 * np.pi, n)              # esneme döngüsü
        self.enerji[:] = self.enerji_kap * rng.uniform(*c.ENERJI_BASLANGIC, n)
        self.su[:] = rng.uniform(*c.SU_BASLANGIC, n)            # 1: suya kanmış, 0: susuz
        self.can[:] = self.can_kap
        self.omur[:] = c.OMUR * (1 + rng.uniform(-c.OMUR_OYNAMA, c.OMUR_OYNAMA, n))
        self.yas[:] = self.omur * rng.uniform(0, c.BASLANGIC_YAS, n)
        # Başta herkes aynı anda bölünmesin.
        self.ureme_bekle[:] = np.array(c.BOLUNME_BEKLEME)[self.tur] * rng.uniform(0, 1, n)
        self.eskiyi_sakla()

    def _demetle(self):
        self.demet = CanliD(*[getattr(self, ad) for ad in CanliD._fields])

    def _bos_yer(self):
        """Boş bir yer bulur, yoksa dizileri iki katına çıkarır."""
        bos = np.flatnonzero(~self.yasiyor)
        if bos.size:
            return int(bos[0])
        n = len(self)
        for ad in (*CanliD._fields, "genler"):
            a = getattr(self, ad)
            setattr(self, ad, np.concatenate([a, np.zeros_like(a)]))
        self.beyin.ikiye_katla()
        self._demetle()
        return n

    def bol(self, rng, i, rng_beyin):
        """i. canlıyı ikiye ayırır ve yavrunun numarasını döndürür.

        Beden, enerji, mide ve can yarı yarıya paylaşılır, bedel önce düşülür. Ebeveyn kendi
        genleriyle sürer, yavru onları küçük mutasyonlarla alır."""
        tur = self.tur[i]
        self.enerji[i] -= c.UREME_BEDELI[tur] * self.enerji_kap[i]
        y = self._bos_yer()
        for ad in CanliD._fields:                   # yerin eski sahibinden iz kalmasın
            getattr(self, ad)[y] = 0
        gen = self.genler[i].copy()
        gen[:RENK] *= np.exp(rng.normal(0, c.MUTASYON, RENK))
        gen[RENK] = (gen[RENK] + rng.normal(0, c.RENK_MUTASYON)) % 360
        self.genler[y] = gen
        self.beyin.aktar(rng_beyin, i, y)
        self.tur[y] = tur
        self.kimlik[y] = self._sonraki_kimlik
        self._sonraki_kimlik += 1
        self.hedef[y] = self.hedef_kimlik[y] = -1
        self.ebeveyn[y] = self.kimlik[i]
        self.nesil[y] = self.nesil[i] + 1
        self.grup[y] = self.grup[i]
        self.kat[y] = self.kat[i]                   # yavru da aynı bölgede kalır
        self.yavru[i] += 1
        self.x[y], self.y[y] = self.x[i], self.y[i]
        self.yon[y] = (self.yon[i] + 2 * np.pi) % (2 * np.pi) - np.pi       # arkaya bakar
        self.tempo[y] = c.TEMPO_ORTALAMA
        self.omur[y] = c.OMUR * (1 + rng.uniform(-c.OMUR_OYNAMA, c.OMUR_OYNAMA))
        self.su[y] = self.su[i]
        self.yasiyor[y] = True
        for ad in ("enerji", "mide", "can"):
            dizi = getattr(self, ad)
            dizi[i] = dizi[y] = dizi[i] / 2
        # İki parça da tam yarı kütlede: yavrunun boyut geni farklıysa büyümesi ona göre başlar.
        self.buyume[y] = min(YARIM_BOY * self.buyume[i] * self.genler[i, BOYUT] / gen[BOYUT], 1.0)
        self.buyume[i] *= YARIM_BOY
        self.ureme_bekle[[i, y]] = c.BOLUNME_BEKLEME[tur]
        self.bedeni_hesapla(np.array([i, y]))
        return y

    @staticmethod
    def _yer_sec(rng, ada, agaclar, n):
        uygun = np.flatnonzero(ada.su_mesafe > c.DOGUM_KIYI_PAYI)
        aday = 3 * n if ada.bolgesiz or not c.BASLANGIC_YONCAYA_GORE else 12 * n
        satir, sutun = np.divmod(rng.choice(uygun, aday), ada.sekil[1])
        x = (sutun + rng.random(aday)) * ada.hucre
        y = (satir + rng.random(aday)) * ada.hucre
        bos = np.flatnonzero(agaclar.bosluk(x, y) > max(c.YARICAP))
        if aday > 3 * n:                        # her bölgeye yoncasının besleyeceği kadar canlı
            bolge = ada.bolge_no(x[bos], y[bos])
            pay = (np.array(c.YONCA_KAPASITE) / np.bincount(bolge, minlength=3))[bolge]
            bos = rng.choice(bos, n, replace=False, p=pay / pay.sum())
        bos = bos[:n]
        return x[bos], y[bos]

    def __len__(self):
        return self.tur.size

    def eskiyi_sakla(self):
        """Bir önceki adım, çizimde ara konum hesaplamak için."""
        self.eski_x[:], self.eski_y[:] = self.x, self.y
        self.eski_yon[:], self.eski_faz[:] = self.yon, self.faz

    @property
    def aclik(self):
        return np.clip(1 - (self.enerji + self.mide) / np.maximum(self.enerji_kap, 1e-9), 0, 1)

    # --- Genlerden bedene ---
    def bedeni_hesapla(self, no=slice(None)):
        """Genlerden ve büyümeden bedenin ölçüleri. `no`: hesaplanacak canlılar."""
        g, t = self.genler[no], self.tur[no]
        boy = g[:, BOYUT] * self.buyume[no]
        self.yaricap[no] = np.array(c.YARICAP)[t] * boy
        self.kutle[no] = kutle = boy ** 2
        hiz = g[:, HIZ] * boy ** c.BOYUT_HIZ                        # küçük beden, yavru da, yavaştır
        self.yurume[no] = np.array(c.YURUME_HIZI)[t] * hiz
        self.kosma[no] = np.array(c.KOSMA_HIZI)[t] * hiz
        self.gorus[no] = np.array(c.GORUS_MESAFESI)[t] * g[:, GORME]
        self.enerji_kap[no] = np.array(c.ENERJI_DEPOSU)[t] * kutle
        self.can_kap[no] = c.CAN_DEPOSU * kutle
        self.harcama_kutle[no] = kutle ** c.KUTLE_USSU
        self.goz_harcama[no] = c.GORME_HARCAMA * g[:, GORME] ** 2 \
            + (c.BEYIN_HARCAMA * self.beyin.buyukluk(no) if c.BEYIN else 0)
        self.metabolizma[no] = g[:, METABOLIZMA]
        self.ureme_enerji[no] = np.array(c.UREME_ESIGI)[t] * g[:, UREME_ESIGI] * self.enerji_kap[no]

    def buyut(self):
        """Yavruların bedenini yenile. Can oranı korunur, enerji aynı kalır."""
        no = np.flatnonzero(self.yasiyor & (self.enerji_kap < self._yetiskin_depo() * 0.9999))
        if no.size:
            can = self.can[no] / self.can_kap[no]
            self.bedeni_hesapla(no)
            self.can[no] = can * self.can_kap[no]

    def _yetiskin_depo(self):
        return np.array(c.ENERJI_DEPOSU)[self.tur] * self.genler[:, BOYUT] ** 2

    def _bedeni_yenile(self):
        """Genler değişince depoların doluluk oranı aynı kalsın."""
        y = np.flatnonzero(self.yasiyor)
        enerji, mide = self.enerji[y] / self.enerji_kap[y], self.mide[y] / self.enerji_kap[y]
        can = self.can[y] / self.can_kap[y]
        self.bedeni_hesapla(y)
        self.enerji[y], self.mide[y] = enerji * self.enerji_kap[y], mide * self.enerji_kap[y]
        self.can[y] = can * self.can_kap[y]

    def genleri_sifirla(self):
        self.genler[:] = _BASLANGIC[self.tur]
        self._bedeni_yenile()

    def genleri_dagit(self, rng):
        """Test tuşu: genleri başlangıç değerinin çevresine rastgele dağıtır."""
        n = len(self)
        alt, ust = np.log(c.TEST_GEN_ARALIK)
        self.genler[:] = _BASLANGIC[self.tur]
        self.genler[:, :RENK] *= np.exp(rng.uniform(alt, ust, (n, RENK)))
        self.genler[:, RENK] += rng.uniform(-c.TEST_RENK_YAYILIM, c.TEST_RENK_YAYILIM, n)
        self.genler[:, RENK] %= 360
        self._bedeni_yenile()

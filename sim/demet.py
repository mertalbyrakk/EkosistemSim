"""Hızlı döngülere (Numba) topluca verilen veri paketleri."""
from collections import namedtuple

import numpy as np

import config as c

# Canlının ne yaptığı.
GEZ, YONCA, SU, KAC, ARA, KOVALA, ETE, SINDIR = range(8)
NIYET_ADLARI = ("geziniyor", "yonca arıyor", "su arıyor", "avcıdan kaçıyor", "av arıyor",
                "av kovalıyor", "ete gidiyor", "sindiriyor")

MESGUL_ADLARI = {YONCA: "yonca yiyor", SU: "su içiyor", ETE: "et yiyor"}

_SAYILAR = """
ADIM_SURESI DONUS_SONUM DONUS_OYNAMA DONUS_EN_COK TEMPO_SONUM TEMPO_OYNAMA TEMPO_ORTALAMA
KIYI_BAKIS_SURESI KIYI_KACINMA KIYI_PAYI ADIM_BOYU HIZLANMA HEDEFE_DONUS HEDEF_DONUS_EN_COK
ARAMA_OYNAMA HEDEF_KIYI_KACINMA CARPISMA_PAYI SIKISMA_SURESI CEKILME_SURESI AGAC_BAKIS KARAR_ARALIK SUSAMA ICME_HIZI ICME_PAYI
IHTIYAC_BASLA IHTIYAC_BITIR IHTIYAC_SEBAT ACLIK_HASARI SUSUZLUK_HASARI TOPARLANMA YONCA_ENERJISI
YONCA_YEME_HIZI YEME_PAYI KACIS_SURESI ISIRIK ISIRIK_ARALIK ISIRIK_MESAFE HEDEF_SEBAT
KOVALAMA_FARK SINDIRIM SINDIRIM_TEMPO ET_YEME_HIZI ET_YARICAP YONCA_HUCRE
COL_HAREKET COL_SUSAMA CAYIR_OT CAYIR_OT_HIZ
ALAN_BEKLEME GORME_HARCAMA BUYUME_SURESI BOLUNME_SURESI BOLUNME_ARALIK
""".split()
_TUR_BASINA = "BAZAL_HARCAMA HAREKET_HARCAMA YURUME_HIZI TEMPO_ARALIK UREME_BEDELI ALAN_YARICAP ALAN_EN_COK".split()

Ayar = namedtuple("Ayar", _SAYILAR + _TUR_BASINA + ["COS_GORUS"])
AdaD = namedtuple("AdaD", "engel icme gorus agirlik hucre")
AgacD = namedtuple("AgacD", "x y r bas hucre sutun satir")
IzgaraD = namedtuple("IzgaraD", "bas sirali hucre sutun satir")
YoncaD = namedtuple("YoncaD", "x y boy kat sutun satir")
EtD = namedtuple("EtD", "x y enerji avci kat")


def ayar():
    return Ayar(*[float(getattr(c, a)) for a in _SAYILAR],
                *[np.array(getattr(c, a), float) for a in _TUR_BASINA],
                np.cos(np.radians(c.GORUS_ACISI) / 2))

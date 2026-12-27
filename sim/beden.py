"""Beden: enerji ve su harcama, yeme, içme, ısırma ve ölüm."""
import math

import numpy as np
from numba import njit

from sim.alan import ornek_kat
from sim.ada import COL
from sim.demet import ETE, KOVALA, SU, YONCA

# Yarı kütlenin boyu: bölünen canlı bu boydan başlayıp büyür.
YARIM_BOY = math.sqrt(0.5)

# Ölüm sebepleri (0: ölmedi).
AV, ACLIK, SUSUZLUK, YASLILIK = 1, 2, 3, 4
SEBEP_ADLARI = ("", "avlandı", "açlıktan öldü", "susuzluktan öldü", "yaşlılıktan öldü")


@njit(cache=True)
def _yanasti(k, i, x, y, ek):
    return math.hypot(x - k.x[i], y - k.y[i]) <= k.yaricap[i] + ek


@njit(cache=True)
def yasat(k, a, ada, yonca, et):
    """Bir adımlık beden işleri. Her canlının ölüm sebebini döndürür."""
    dt = a.ADIM_SURESI
    olum = np.zeros(k.x.size, np.int64)
    for i in range(k.x.size):
        if not k.yasiyor[i] or olum[i]:
            continue
        tur, m = k.tur[i], k.kutle[i]
        oran = k.hiz_an[i] / a.YURUME_HIZI[tur]
        metab = k.metabolizma[i]
        # Beden (metabolizma), hareket (hızın karesi) ve gözler (görme geni) enerji yakar.
        sicak = ornek_kat(ada.agirlik, COL, ada.hucre, k.x[i], k.y[i])
        k.enerji[i] -= ((a.BAZAL_HARCAMA[tur] * metab + a.HAREKET_HARCAMA[tur] * oran * oran
                         * (1 + (a.COL_HAREKET - 1) * sicak))
                        * k.harcama_kutle[i] + k.goz_harcama[i]) * dt
        if k.buyume[i] < 1:
            k.buyume[i] = min(k.buyume[i] + (1 - YARIM_BOY) * metab / a.BUYUME_SURESI * dt, 1.0)
        k.su[i] = max(k.su[i] - a.SUSAMA * (1 + a.COL_SUSAMA * m * sicak) * dt, 0.0)
        k.yas[i] += dt
        k.korku[i] = max(k.korku[i] - dt, 0.0)
        k.isirik_bekle[i] = max(k.isirik_bekle[i] - dt, 0.0)
        if k.mide[i] > 0:
            n = min(k.mide[i], a.SINDIRIM * metab * m * dt)
            k.mide[i] -= n
            k.enerji[i] += n

        # Hedefine ulaştıysa yer, içer ya da ısırır.
        k.mesgul[i] = False
        niyet, j = k.niyet[i], k.hedef[i]
        if j >= 0:
            if niyet == YONCA:
                if yonca.boy[j] > 0 and _yanasti(k, i, yonca.x[j], yonca.y[j], a.YEME_PAYI):
                    n = min(yonca.boy[j], a.YONCA_YEME_HIZI * dt)
                    yonca.boy[j] -= n
                    if yonca.boy[j] < 0.01:
                        yonca.boy[j] = 0.0
                    k.enerji[i] += n * a.YONCA_ENERJISI
                    k.mesgul[i] = True
            elif niyet == SU:
                if ornek_kat(ada.icme, k.kat[i], ada.hucre, k.x[i], k.y[i]) <= a.KIYI_PAYI * k.yaricap[i] + a.ICME_PAYI:
                    k.su[i] = min(k.su[i] + a.ICME_HIZI * dt, 1.0)
                    k.mesgul[i] = True
            elif niyet == ETE:
                r = a.ET_YARICAP * math.sqrt(max(et.enerji[j], 0.0) / 80)
                if et.enerji[j] > 0 and _yanasti(k, i, et.x[j], et.y[j], a.YEME_PAYI + r):
                    yer = k.enerji_kap[i] - k.enerji[i] - k.mide[i]
                    n = max(min(et.enerji[j], a.ET_YEME_HIZI * dt, yer), 0.0)
                    et.enerji[j] -= n
                    k.mide[i] += n
                    if et.avci[j] == k.kimlik[i]:
                        k.av_enerjisi[i] += n
                    else:
                        k.les_enerjisi[i] += n
                    k.mesgul[i] = True
            elif niyet == KOVALA:
                if (k.yasiyor[j] and k.kimlik[j] == k.hedef_kimlik[i] and not olum[j]
                        and k.isirik_bekle[i] <= 0
                        and _yanasti(k, i, k.x[j], k.y[j],
                                     k.yaricap[j] * a.ISIRIK_MESAFE
                                     + k.yaricap[i] * (a.ISIRIK_MESAFE - 1))):
                    k.can[j] -= a.ISIRIK * m
                    k.isirik_bekle[i] = a.ISIRIK_ARALIK
                    if k.can[j] <= 0:
                        olum[j] = AV
                        k.katil[j] = k.kimlik[i]
        k.enerji[i] = min(k.enerji[i], k.enerji_kap[i])

        # Enerji ya da su bitince can azalır, ikisi de varken yavaşça toparlanır.
        if k.enerji[i] <= 0:
            k.enerji[i] = 0.0
            k.can[i] -= a.ACLIK_HASARI * m * dt
            if k.can[i] <= 0:
                olum[i] = ACLIK
        if k.su[i] <= 0:
            k.can[i] -= a.SUSUZLUK_HASARI * m * dt
            if k.can[i] <= 0 and not olum[i]:
                olum[i] = SUSUZLUK
        if k.enerji[i] > 0 and k.su[i] > 0:
            k.can[i] = min(k.can[i] + a.TOPARLANMA * metab * m * dt, k.can_kap[i])
        if k.yas[i] > k.omur[i] and not olum[i]:
            olum[i] = YASLILIK
    return olum


@njit(cache=True)
def _alan_dolu(k, i, a, g):
    """Çevresinde kendi türünden çok canlı var mı (kapalı sınırın ötesi sayılmaz)."""
    x, y, r, kalan = k.x[i], k.y[i], a.ALAN_YARICAP[k.tur[i]], a.ALAN_EN_COK[k.tur[i]]
    a0, a1 = max(int((x - r) / g.hucre), 0), min(int((x + r) / g.hucre), g.sutun - 1)
    b0, b1 = max(int((y - r) / g.hucre), 0), min(int((y + r) / g.hucre), g.satir - 1)
    for b in range(b0, b1 + 1):
        for s in range(g.bas[b * g.sutun + a0], g.bas[b * g.sutun + a1 + 1]):
            j = g.sirali[s]
            if (j != i and k.tur[j] == k.tur[i] and k.yasiyor[j] and k.kat[j] == k.kat[i]
                    and (k.x[j] - x) ** 2 + (k.y[j] - y) ** 2 <= r * r):
                kalan -= 1
                if kalan <= 0:
                    return True
    return False


@njit(cache=True)
def bolunecekler(k, a, g):
    """Eşiği geçen ve çevresi kalabalık olmayan canlı bölünmeye başlar. Süresi dolanların numaralarını döndürür."""
    dt = a.ADIM_SURESI
    biten = []
    for i in range(k.x.size):
        if not k.yasiyor[i]:
            continue
        k.ureme_bekle[i] = max(k.ureme_bekle[i] - dt, 0.0)
        bedel = a.UREME_BEDELI[k.tur[i]] * k.enerji_kap[i]
        if k.bolunme[i] > 0:
            k.bolunme[i] = max(k.bolunme[i] - dt, 0.0)
            if k.bolunme[i] < 1e-9:
                k.bolunme[i] = 0.0
                if k.enerji[i] > bedel:         # bu arada bedeli ödeyemez olduysa vazgeçer
                    biten.append(i)
        elif (k.buyume[i] >= 1 and k.ureme_bekle[i] <= 0
              and k.enerji[i] >= max(k.ureme_enerji[i], bedel)):
            if _alan_dolu(k, i, a, g):
                k.ureme_bekle[i] = a.ALAN_BEKLEME
            else:
                k.bolunme[i] = a.BOLUNME_SURESI
    return biten

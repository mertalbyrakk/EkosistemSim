"""Karar: canlı yalnızca görebildiklerine bakıp en acil işini seçer."""
import math

import numpy as np
from numba import njit

from sim.ada import CAYIR
from sim.alan import ornek, ornek_kat
from sim.beyin import (ACLIK, BESIN, GEZME, HIZ_ISTEGI, IC, ICIYORDU, KACIS, KARSI_VAR, KARSI_YAKIN, MIDE,
                       SABIT, SU_YAKIN, SUSUZLUK, YE, YIYORDU, dusun)
from sim.canlilar import ETCIL, OTCUL
from sim.demet import ARA, ETE, GEZ, KAC, KOVALA, SINDIR, SU, YONCA


@njit(cache=True, inline="always")
def _gorur(dx, dy, menzil, cy, sy, cos_yari):
    """(dx, dy) uzaklığındaki nokta görüş konisinde mi?"""
    d2 = dx * dx + dy * dy
    return d2 <= menzil * menzil and dx * cy + dy * sy >= math.sqrt(d2) * cos_yari


@njit(cache=True)
def _ot_saklar(k, j, a, ada, d2, menzil):
    """Uzun otta duran ya da yavaş giden canlı uzaktan fark edilmez."""
    ot = ornek_kat(ada.agirlik, CAYIR, ada.hucre, k.x[j], k.y[j])
    pay = 1 - ot * (1 - a.CAYIR_OT) * (1 - min(k.hiz_an[j] / a.CAYIR_OT_HIZ, 1.0))
    return d2 > (menzil * pay) ** 2


@njit(cache=True)
def _avci_gor(k, i, a_, ada, g, menzil, cy, sy, cos_yari):
    """Görünen avcılardan uzağa yön ve en yakın avcı. Avcı yoksa -1."""
    x, y = k.x[i], k.y[i]
    en_yakin, en_d2, ux, uy = -1, 1e18, 0.0, 0.0
    a0, a1 = max(int((x - menzil) / g.hucre), 0), min(int((x + menzil) / g.hucre), g.sutun - 1)
    b0, b1 = max(int((y - menzil) / g.hucre), 0), min(int((y + menzil) / g.hucre), g.satir - 1)
    for b in range(b0, b1 + 1):
        for a in range(a0, a1 + 1):
            h = b * g.sutun + a
            for s in range(g.bas[h], g.bas[h + 1]):
                j = g.sirali[s]
                if k.tur[j] != ETCIL or k.kat[j] != k.kat[i]:     # kapalı sınırın ötesi sayılmaz
                    continue
                dx, dy = k.x[j] - x, k.y[j] - y
                if _gorur(dx, dy, menzil, cy, sy, cos_yari):
                    d2 = dx * dx + dy * dy + 1e-6
                    if _ot_saklar(k, j, a_, ada, d2, menzil):
                        continue
                    ux -= dx / d2           # yakındaki avcıdan daha çok kaçar
                    uy -= dy / d2
                    if d2 < en_d2:
                        en_yakin, en_d2 = j, d2
    return en_yakin, math.atan2(uy, ux)


@njit(cache=True)
def _su_gor(ada, kat, x, y, yon, menzil, cos_yari):
    """Koninin içinden geçen bakış çizgilerinden biri suya değiyor mu?"""
    yari = math.acos(cos_yari)
    for n in range(-3, 4):
        t = yon + yari * n / 3
        ct, st = math.cos(t), math.sin(t)
        yol = 0.0
        while yol <= menzil:
            d = ornek_kat(ada.icme, kat, ada.hucre, x + ct * yol, y + st * yol)
            if d <= 0:
                return True
            yol += max(d, 5.0)          # en yakın su d uzakta, arayı atlayabiliriz
    return False


@njit(cache=True)
def _yonca_gor(y_, kat, a, x, y, menzil, cy, sy, cos_yari):
    """Görünen en yakın yoncanın hücresi ya da -1."""
    h = a.YONCA_HUCRE
    en_iyi, en_d2 = -1, menzil * menzil
    for b in range(max(int((y - menzil) / h), 0), min(int((y + menzil) / h), y_.satir - 1) + 1):
        for s in range(max(int((x - menzil) / h), 0),
                       min(int((x + menzil) / h), y_.sutun - 1) + 1):
            n = b * y_.sutun + s
            if y_.boy[n] <= 0 or (kat and y_.kat[n] != kat):
                continue
            dx, dy = y_.x[n] - x, y_.y[n] - y
            d2 = dx * dx + dy * dy
            if d2 < en_d2 and _gorur(dx, dy, menzil, cy, sy, cos_yari):
                en_iyi, en_d2 = n, d2
    return en_iyi


@njit(cache=True)
def _av_ya_da_et(k, i, g, et, a, ada, menzil, cy, sy, cos_yari):
    """Görünen av ve etler içinde en az enerjiyle ulaşılan. (niyet, numara) döndürür."""
    x, y = k.x[i], k.y[i]
    niyet, no, en_az = ARA, -1, 1e18
    # Birim yolun enerjisi hızla orantılıdır: ete yürür, ava koşar.
    for j in range(et.enerji.size):
        if et.enerji[j] > 0 and (k.kat[i] == 0 or et.kat[j] == k.kat[i]):
            dx, dy = et.x[j] - x, et.y[j] - y
            if _gorur(dx, dy, menzil, cy, sy, cos_yari):
                maliyet = math.hypot(dx, dy) * k.yurume[i]
                if maliyet < en_az:
                    niyet, no, en_az = ETE, j, maliyet
    a0, a1 = max(int((x - menzil) / g.hucre), 0), min(int((x + menzil) / g.hucre), g.sutun - 1)
    b0, b1 = max(int((y - menzil) / g.hucre), 0), min(int((y + menzil) / g.hucre), g.satir - 1)
    for b in range(b0, b1 + 1):
        for s0 in range(a0, a1 + 1):
            h = b * g.sutun + s0
            for s in range(g.bas[h], g.bas[h + 1]):
                j = g.sirali[s]
                if k.tur[j] != OTCUL or k.kat[j] != k.kat[i]:
                    continue
                dx, dy = k.x[j] - x, k.y[j] - y
                if (not _gorur(dx, dy, menzil, cy, sy, cos_yari)
                        or _ot_saklar(k, j, a, ada, dx * dx + dy * dy, menzil)):
                    continue
                # Kaçan avı yakalamak için koşulacak yol, hız farkı azaldıkça uzar.
                fark = max(k.kosma[i] - k.hiz_an[j], a.KOVALAMA_FARK * k.kosma[i])
                maliyet = math.hypot(dx, dy) * k.kosma[i] / fark * k.kosma[i]
                if k.niyet[i] == KOVALA and k.hedef[i] == j and k.hedef_kimlik[i] == k.kimlik[j]:
                    maliyet *= a.HEDEF_SEBAT
                if maliyet < en_az:
                    niyet, no, en_az = KOVALA, j, maliyet
    return niyet, no


@njit(cache=True)
def _suyu_gor(k, i, a, ada, menzil, cos_yari):
    """Suyu görüyorsa en yakın kıyısını hedef yazar. (görüyor, uzaklık) döndürür."""
    x, y = k.x[i], k.y[i]
    kat = k.kat[i]
    d = ornek_kat(ada.icme, kat, ada.hucre, x, y)
    if d >= menzil:
        return False, d, x, y
    h = 2 * ada.hucre
    gx = ornek_kat(ada.icme, kat, ada.hucre, x + h, y) - ornek_kat(ada.icme, kat, ada.hucre, x - h, y)
    gy = ornek_kat(ada.icme, kat, ada.hucre, x, y + h) - ornek_kat(ada.icme, kat, ada.hucre, x, y - h)
    b = math.hypot(gx, gy) + 1e-9
    goruyor = (k.niyet[i] == SU and k.hedef[i] >= 0) or _su_gor(ada, kat, x, y, k.yon[i], menzil, cos_yari)
    return goruyor, d, x - gx / b * d, y - gy / b * d


@njit(cache=True)
def _yoncayi_sec(k, i, a, yonca, menzil, cy, sy, cos_yari):
    """Yöneldiği yonca duruyorsa o, yoksa görünen en yakını, o da yoksa -1."""
    x, y = k.x[i], k.y[i]
    n = k.hedef[i] if k.niyet[i] == YONCA else -1
    if n < 0 or yonca.boy[n] <= 0 or math.hypot(yonca.x[n] - x, yonca.y[n] - y) > menzil:
        n = _yonca_gor(yonca, k.kat[i], a, x, y, menzil, cy, sy, cos_yari)
    return n


@njit(cache=True)
def _yoncaya_git(k, i, yonca, n):
    k.niyet[i], k.hedef[i] = YONCA, n
    if n >= 0:
        k.hedef_x[i], k.hedef_y[i] = yonca.x[n], yonca.y[n]


@njit(cache=True)
def _ete_git(k, i, et, niyet, j):
    k.niyet[i], k.hedef[i] = niyet, j
    if niyet == KOVALA:
        k.hedef_kimlik[i] = k.kimlik[j]
        k.hedef_x[i], k.hedef_y[i] = k.x[j], k.y[j]
    elif niyet == ETE:
        k.hedef_x[i], k.hedef_y[i] = et.x[j], et.y[j]


@njit(cache=True)
def karar_ver(k, a, ada, g, yonca, et, adim_no):
    """Sabit kurallar (config.BEYIN = False)."""
    aralik = int(a.KARAR_ARALIK)
    for i in range(k.x.size):
        if not k.yasiyor[i] or (i + adim_no) % aralik:
            continue
        x, y, tur, eski = k.x[i], k.y[i], k.tur[i], k.niyet[i]
        cy, sy, cos_yari = math.cos(k.yon[i]), math.sin(k.yon[i]), a.COS_GORUS[tur]
        menzil = k.gorus[i] * ornek(ada.gorus, ada.hucre, x, y)
        k.hiz_istegi[i] = 0.0

        # Otçul: avcı her şeyden önce gelir.
        if tur == OTCUL:
            j, uzaga = _avci_gor(k, i, a, ada, g, menzil, cy, sy, cos_yari)
            if j >= 0:
                k.korku[i] = a.KACIS_SURESI
                k.kacis_yon[i] = uzaga
                k.hedef_x[i], k.hedef_y[i] = k.x[j], k.y[j]
            if k.korku[i] > 0:
                k.niyet[i], k.hedef[i], k.hiz_istegi[i] = KAC, -1, 1.0
                continue

        # En acil ihtiyaç: açlık mı, susuzluk mu?
        aclik = 1 - (k.enerji[i] + k.mide[i]) / k.enerji_kap[i]
        susuzluk = 1 - k.su[i]
        # Etçil başladığı kovalamacayı ve ağzındaki eti bitirir, ama tokken yenisini aramaz.
        yiyordu = eski == YONCA or eski == KOVALA or (eski == ETE and k.mesgul[i])
        if yiyordu and aclik > a.IHTIYAC_BITIR:
            aclik += a.IHTIYAC_SEBAT
        elif aclik < a.IHTIYAC_BASLA:
            aclik = -1.0
        if eski == SU and susuzluk > a.IHTIYAC_BITIR:
            susuzluk += a.IHTIYAC_SEBAT
        elif susuzluk < a.IHTIYAC_BASLA:
            susuzluk = -1.0

        if aclik < 0 and susuzluk < 0:
            k.niyet[i] = SINDIR if k.mide[i] > 0 else GEZ
            k.hedef[i] = -1
        elif susuzluk > aclik:
            goruyor, _, hx, hy = _suyu_gor(k, i, a, ada, menzil, cos_yari)
            if goruyor:
                k.hedef_x[i], k.hedef_y[i] = hx, hy
            k.niyet[i], k.hedef[i] = SU, (0 if goruyor else -1)
        elif tur == OTCUL:
            _yoncaya_git(k, i, yonca, _yoncayi_sec(k, i, a, yonca, menzil, cy, sy, cos_yari))
        else:
            # Yanı başındaki eti yerken başını çevirmesi gerekmez.
            j = k.hedef[i]
            if eski == ETE and j >= 0 and k.mesgul[i] and et.enerji[j] > 0:
                continue
            niyet, j = _av_ya_da_et(k, i, g, et, a, ada, menzil, cy, sy, cos_yari)
            k.hiz_istegi[i] = 1.0 if niyet == KOVALA else 0.0
            _ete_git(k, i, et, niyet, j)


@njit(cache=True)
def beyinle_karar(k, b, a, ada, g, yonca, et, adim_no):
    """Canlı görebildiklerini beynine verir, en güçlü isteği yapar.

    Beynin değiştiremediği sınırlar: görmediğine yönelemez, tok etçil avlanmaz, deposu dolu
    olan yemez, kaçmak için bir avcı görmüş olmak gerekir."""
    aralik = int(a.KARAR_ARALIK)
    deger = np.zeros(b.derinlik.shape[1])
    for i in range(k.x.size):
        if not k.yasiyor[i] or (i + adim_no) % aralik:
            continue
        x, y, tur, eski = k.x[i], k.y[i], k.tur[i], k.niyet[i]
        cy, sy, cos_yari = math.cos(k.yon[i]), math.sin(k.yon[i]), a.COS_GORUS[tur]
        menzil = k.gorus[i] * ornek(ada.gorus, ada.hucre, x, y)
        aclik = 1 - (k.enerji[i] + k.mide[i]) / k.enerji_kap[i]
        yiyordu = eski == YONCA or eski == KOVALA or (eski == ETE and k.mesgul[i])

        # Duyular
        karsi_var, karsi_yakin, besin_yakin = 0.0, 0.0, 0.0
        avci, no, besin = -1, -1, ARA
        if tur == OTCUL:
            avci, uzaga = _avci_gor(k, i, a, ada, g, menzil, cy, sy, cos_yari)
            if avci >= 0:
                k.korku[i], k.kacis_yon[i] = a.KACIS_SURESI, uzaga
                karsi_yakin = 1 - math.hypot(k.x[avci] - x, k.y[avci] - y) / menzil
            karsi_var = 1.0 if k.korku[i] > 0 else 0.0
            yiyebilir = aclik > a.IHTIYAC_BITIR
            if yiyebilir:
                no = _yoncayi_sec(k, i, a, yonca, menzil, cy, sy, cos_yari)
                if no >= 0:
                    besin_yakin = 1 - math.hypot(yonca.x[no] - x, yonca.y[no] - y) / menzil
        else:
            yiyebilir = aclik >= a.IHTIYAC_BASLA or (yiyordu and aclik > a.IHTIYAC_BITIR)
            if yiyebilir:
                j = k.hedef[i]
                if eski == ETE and j >= 0 and k.mesgul[i] and et.enerji[j] > 0:
                    besin, no = ETE, j          # yanı başındaki eti yerken başını çevirmez
                else:
                    besin, no = _av_ya_da_et(k, i, g, et, a, ada, menzil, cy, sy, cos_yari)
                if besin == ETE:
                    besin_yakin = 1 - math.hypot(et.x[no] - x, et.y[no] - y) / menzil
                elif besin == KOVALA:
                    besin_yakin = 1 - math.hypot(k.x[no] - x, k.y[no] - y) / menzil
                    karsi_var, karsi_yakin = 1.0, besin_yakin
        su_var, su_d, su_x, su_y = _suyu_gor(k, i, a, ada, menzil, cos_yari)

        s = b.girdi[i]
        s[SABIT], s[ACLIK], s[SUSUZLUK] = 1.0, aclik, 1 - k.su[i]
        s[KARSI_VAR], s[KARSI_YAKIN] = karsi_var, max(karsi_yakin, 0.0)
        s[BESIN], s[SU_YAKIN] = max(besin_yakin, 0.0), (1 - su_d / menzil if su_var else 0.0)
        s[MIDE] = k.mide[i] / k.enerji_kap[i]
        s[YIYORDU], s[ICIYORDU] = (1.0 if yiyordu else 0.0), (1.0 if eski == SU else 0.0)
        dusun(b, i, deger)

        # En güçlü istek
        o = b.cikti[i]
        sec, en = GEZME, o[GEZME]
        if yiyebilir and o[YE] > en:
            sec, en = YE, o[YE]
        if k.su[i] < 1 - a.IHTIYAC_BITIR and o[IC] > en:
            sec, en = IC, o[IC]
        if tur == OTCUL and k.korku[i] > 0 and o[KACIS] > en:
            sec = KACIS
        k.hiz_istegi[i] = min(max(o[HIZ_ISTEGI], 0.0), 1.0)
        if sec == KACIS:
            k.niyet[i], k.hedef[i] = KAC, -1
            if avci >= 0:
                k.hedef_x[i], k.hedef_y[i] = k.x[avci], k.y[avci]
        elif sec == IC:
            k.niyet[i], k.hedef[i] = SU, (0 if su_var else -1)
            if su_var:
                k.hedef_x[i], k.hedef_y[i] = su_x, su_y
        elif sec == YE and tur == OTCUL:
            _yoncaya_git(k, i, yonca, no)
        elif sec == YE:
            _ete_git(k, i, et, besin, no)
        else:
            k.niyet[i], k.hedef[i] = (SINDIR if k.mide[i] > 0 else GEZ), -1

"""Hareket: niyete göre yön ve hız, sudan ve ağaçtan sakınma, çarpışma."""
import math

from numba import njit

from sim.alan import ornek_kat
from sim.demet import GEZ, KAC, KOVALA, SINDIR, SU

_PI2 = 2 * math.pi


@njit(cache=True, inline="always")
def _aci_farki(hedef, simdi):
    return (hedef - simdi + math.pi) % _PI2 - math.pi


@njit(cache=True)
def _agac_ileride(t, x, y, cy, sy, r, bakis):
    """Yolun üstündeki en yakın ağaç: (öne uzaklık, yana kayma, gereken açıklık)."""
    en, yan, acik = 1e9, 0.0, 0.0
    b0, b1 = max(int((y - bakis - 40) / t.hucre), 0), min(int((y + bakis + 40) / t.hucre), t.satir - 1)
    a0, a1 = max(int((x - bakis - 40) / t.hucre), 0), min(int((x + bakis + 40) / t.hucre), t.sutun - 1)
    for b in range(b0, b1 + 1):
        for a in range(a0, a1 + 1):
            h = b * t.sutun + a
            for j in range(t.bas[h], t.bas[h + 1]):
                dx, dy = t.x[j] - x, t.y[j] - y
                on, yn = dx * cy + dy * sy, cy * dy - sy * dx
                gerek = t.r[j] + r
                if 0 < on < bakis + gerek and abs(yn) < gerek and on < en:
                    en, yan, acik = on, yn, gerek
    return en, yan, acik


@njit(cache=True)
def agactan_cikar(t, x, y, r):
    """Gövdesi ağaca giren noktayı ağacın kenarına iter. En derin girişi de döndürür."""
    derin = 0.0
    b0, b1 = max(int((y - r - 40) / t.hucre), 0), min(int((y + r + 40) / t.hucre), t.satir - 1)
    a0, a1 = max(int((x - r - 40) / t.hucre), 0), min(int((x + r + 40) / t.hucre), t.sutun - 1)
    for b in range(b0, b1 + 1):
        for a in range(a0, a1 + 1):
            h = b * t.sutun + a
            for j in range(t.bas[h], t.bas[h + 1]):
                dx, dy = x - t.x[j], y - t.y[j]
                d2, gerek = dx * dx + dy * dy, t.r[j] + r
                if d2 < gerek * gerek:
                    d = math.sqrt(d2) + 1e-9
                    derin = max(derin, gerek - d)
                    x, y = t.x[j] + dx / d * gerek, t.y[j] + dy / d * gerek
    return x, y, derin


@njit(cache=True)
def _yerlestir(k, i, x, y, a, ada, t):
    """Canlıyı yeni yerine koyar. Orası suysa, kapalı sınırın ötesiyse ya da iki ağacın arasına sığmıyorsa oynatmaz."""
    r, x0, y0 = k.yaricap[i] * a.CARPISMA_PAYI, x, y
    x, y, derin = agactan_cikar(t, x, y, r)
    if derin > 0:
        # Bir ağaçtan çıkarken diğerine girebilir: aralarından kayana dek birkaç kez it.
        for _ in range(6):
            x, y, derin = agactan_cikar(t, x, y, r)
            if derin < 0.01:
                break
        if derin >= 0.01:
            if agactan_cikar(t, k.x[i], k.y[i], r)[2] < 1:
                return False                # sığmadı
            x, y = x0, y0                   # aralıkta büyüyüp sıkışmış, yürüyüp çıksın
    yeni = ornek_kat(ada.engel, k.kat[i], ada.hucre, x, y)
    if yeni >= a.KIYI_PAYI * k.yaricap[i] or yeni > ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i], k.y[i]):
        k.x[i], k.y[i] = x, y
        return True
    return False


@njit(cache=True)
def hareket_et(k, a, ada, t, r_donus, r_tempo):
    dt = a.ADIM_SURESI
    kok = math.sqrt(dt)
    for i in range(k.x.size):
        if not k.yasiyor[i]:
            continue
        niyet, r = k.niyet[i], k.yaricap[i]
        hedefli = k.hedef[i] >= 0 or niyet == KAC
        cy, sy = math.cos(k.yon[i]), math.sin(k.yon[i])

        # Rastgele ama yumuşak değişen dönüş ve tempo.
        w = k.donus[i] * (1 - a.DONUS_SONUM * dt)
        oynama = a.DONUS_OYNAMA * (1.0 if niyet in (GEZ, SINDIR) else a.ARAMA_OYNAMA)
        w += oynama * kok * r_donus[i]
        tempo = k.tempo[i] + (a.TEMPO_ORTALAMA - k.tempo[i]) * a.TEMPO_SONUM * dt \
            + a.TEMPO_OYNAMA * kok * r_tempo[i]
        k.tempo[i] = min(max(tempo, a.TEMPO_ARALIK[0]), a.TEMPO_ARALIK[1])

        if niyet == GEZ:
            v = k.yurume[i] * k.tempo[i]
        elif niyet == SINDIR:
            v = k.yurume[i] * k.tempo[i] * a.SINDIRIM_TEMPO
        else:
            v = k.yurume[i] + (k.kosma[i] - k.yurume[i]) * k.hiz_istegi[i]

        uzak = 1e9
        if hedefli:
            if niyet == KAC:
                fark = _aci_farki(k.kacis_yon[i], k.yon[i])
            else:
                dx, dy = k.hedef_x[i] - k.x[i], k.hedef_y[i] - k.y[i]
                uzak = math.hypot(dx, dy)
                fark = _aci_farki(math.atan2(dy, dx), k.yon[i])
                # Yanındaki hedefin çevresinde dönüp durmasın diye önce yönünü çevirir.
                v *= max(math.cos(fark), 0.15)
            w = min(max(fark * a.HEDEFE_DONUS, -a.HEDEF_DONUS_EN_COK), a.HEDEF_DONUS_EN_COK)
        if k.sikisma[i] < 0:            # sıkıştı: önce geri çekil
            hedefli, uzak, v = True, 1e9, max(v, k.yurume[i])
            fark = _aci_farki(k.cekilme_yon[i], k.yon[i])
            w = min(max(fark * a.HEDEFE_DONUS, -a.HEDEF_DONUS_EN_COK), a.HEDEF_DONUS_EN_COK)
        if k.mesgul[i]:
            v = 0.0

        # Ağacın çevresinden dolan.
        if v > 0 and k.sikisma[i] >= 0:
            bakis = a.AGAC_BAKIS + 0.5 * k.hiz_an[i]
            on, yan, gerek = _agac_ileride(t, k.x[i], k.y[i], cy, sy, r, bakis)
            if gerek > 0 and on < uzak + r:
                guc = 1 - max(on - gerek, 0.0) / bakis
                kacis = -a.HEDEF_DONUS_EN_COK if yan > 0 else a.HEDEF_DONUS_EN_COK
                w += (kacis - w) * guc * (1 - 0.7 * abs(yan) / gerek)

        # Az ilerisi suya (ya da kapalı sınıra) yakınsa karanın içine doğru dön (su içmeye gitmiyorsa).
        if not (niyet == SU and k.hedef[i] >= 0):
            ileri = k.hiz_an[i] * a.KIYI_BAKIS_SURESI * (0.3 if hedefli and niyet != KAC else 1) + r
            d = min(ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i] + cy * ileri, k.y[i] + sy * ileri),
                    ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i], k.y[i]))
            esik = r + (a.HEDEF_KIYI_KACINMA if hedefli and niyet != KAC else a.KIYI_KACINMA)
            if d < esik:
                h = 2 * ada.hucre
                gx = ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i] + h, k.y[i]) \
                    - ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i] - h, k.y[i])
                gy = ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i], k.y[i] + h) \
                    - ornek_kat(ada.engel, k.kat[i], ada.hucre, k.x[i], k.y[i] - h)
                boy = math.hypot(gx, gy) + 1e-9
                yan = (cy * gy - sy * gx) / boy         # karanın ne yanda kaldığı
                ic = (cy * gx + sy * gy) / boy          # karaya bakıyorsa artı
                if ic < (0.1 if niyet == KAC else 0.5):
                    guc = min(1.0, (esik - d) / esik)
                    en_cok = a.HEDEF_DONUS_EN_COK if niyet == KAC else a.DONUS_EN_COK
                    kuvvet = guc if niyet == KAC else min(1.0, 8.0 * guc * dt)
                    w += ((en_cok if yan >= 0 else -en_cok) * guc - w) * kuvvet

        en_cok = a.HEDEF_DONUS_EN_COK if hedefli else a.DONUS_EN_COK
        w = min(max(w, -en_cok), en_cok)
        k.donus[i] = w
        yon = k.yon[i] + w * dt
        k.yon[i] = (yon + math.pi) % _PI2 - math.pi
        k.hiz_an[i] += (v - k.hiz_an[i]) * min(1.0, a.HIZLANMA * dt)

        yol = k.hiz_an[i] * dt
        if yol > 1e-4:
            x0, y0 = k.x[i], k.y[i]
            if _yerlestir(k, i, x0 + math.cos(k.yon[i]) * yol, y0 + math.sin(k.yon[i]) * yol,
                          a, ada, t):
                yol = math.hypot(k.x[i] - x0, k.y[i] - y0)
                k.faz[i] = (k.faz[i] + _PI2 * yol / (a.ADIM_BOYU * r)) % _PI2


@njit(cache=True)
def carpistir(k, a, ada, t, g):
    """Gövdeleri iç içe giren canlılar birbirini iter, hafif olan daha çok itilir."""
    en_buyuk = 0.0
    for i in range(k.x.size):
        if k.yasiyor[i]:
            en_buyuk = max(en_buyuk, k.yaricap[i])
    for i in range(k.x.size):
        if not k.yasiyor[i]:
            continue
        menzil = (k.yaricap[i] + en_buyuk) * a.CARPISMA_PAYI + 8
        x, y = k.x[i], k.y[i]
        a0, a1 = max(int((x - menzil) / g.hucre), 0), min(int((x + menzil) / g.hucre), g.sutun - 1)
        b0, b1 = max(int((y - menzil) / g.hucre), 0), min(int((y + menzil) / g.hucre), g.satir - 1)
        for b in range(b0, b1 + 1):
            for s0 in range(a0, a1 + 1):
                h = b * g.sutun + s0
                for s in range(g.bas[h], g.bas[h + 1]):
                    j = g.sirali[s]
                    if j <= i or not k.yasiyor[j]:
                        continue
                    dx, dy = k.x[j] - k.x[i], k.y[j] - k.y[i]
                    gerek = (k.yaricap[i] + k.yaricap[j]) * a.CARPISMA_PAYI
                    d2 = dx * dx + dy * dy
                    if d2 >= gerek * gerek:
                        continue
                    d = math.sqrt(d2)
                    if d < 1e-6:                # tam üst üste: numaraya göre bir yön seç
                        dx, dy, d = math.cos(i * 1.0), math.sin(i * 1.0), 1.0
                        ic = gerek
                    else:
                        ic = gerek - d
                    pay = k.kutle[j] / (k.kutle[i] + k.kutle[j])
                    dx, dy = dx / d * ic, dy / d * ic
                    _yerlestir(k, i, k.x[i] - dx * pay, k.y[i] - dy * pay, a, ada, t)
                    _yerlestir(k, j, k.x[j] + dx * (1 - pay), k.y[j] + dy * (1 - pay), a, ada, t)


@njit(cache=True)
def _acik_yon(k, i, a, ada, t, g):
    """Değdiği su, ağaç ve canlılardan uzağa bakan yön. Hiçbirine değmiyorsa geri."""
    ux, uy = -0.3 * math.cos(k.yon[i]), -0.3 * math.sin(k.yon[i])
    x, y, r = k.x[i], k.y[i], k.yaricap[i]
    if ornek_kat(ada.engel, k.kat[i], ada.hucre, x, y) < a.KIYI_PAYI * r + 4:
        h = 2 * ada.hucre
        gx = ornek_kat(ada.engel, k.kat[i], ada.hucre, x + h, y) - ornek_kat(ada.engel, k.kat[i], ada.hucre, x - h, y)
        gy = ornek_kat(ada.engel, k.kat[i], ada.hucre, x, y + h) - ornek_kat(ada.engel, k.kat[i], ada.hucre, x, y - h)
        d = math.hypot(gx, gy) + 1e-9
        ux += gx / d
        uy += gy / d
    for j in range(t.r.size):
        dx, dy = x - t.x[j], y - t.y[j]
        if abs(dx) < 100 and abs(dy) < 100:
            d = math.hypot(dx, dy) + 1e-9
            if d < t.r[j] + r + 4:
                ux += dx / d
                uy += dy / d
    b0, b1 = max(int((y - 100) / g.hucre), 0), min(int((y + 100) / g.hucre), g.satir - 1)
    a0, a1 = max(int((x - 100) / g.hucre), 0), min(int((x + 100) / g.hucre), g.sutun - 1)
    for b in range(b0, b1 + 1):
        for s0 in range(a0, a1 + 1):
            h = b * g.sutun + s0
            for s in range(g.bas[h], g.bas[h + 1]):
                j = g.sirali[s]
                dx, dy = x - k.x[j], y - k.y[j]
                d = math.hypot(dx, dy)
                if j != i and k.yasiyor[j] and 1e-6 < d < k.yaricap[j] + r + 4:
                    ux += dx / d
                    uy += dy / d
    return math.atan2(uy, ux)


@njit(cache=True)
def sikisani_coz(k, a, ada, t, g):
    """Yürümek isteyip de ilerleyemeyen canlı, kısa süre sonra dönüp geri çekilir."""
    dt = a.ADIM_SURESI
    for i in range(k.x.size):
        if not k.yasiyor[i]:
            continue
        if k.sikisma[i] < 0:
            k.sikisma[i] = min(k.sikisma[i] + dt, 0.0)
            continue
        yol = math.hypot(k.x[i] - k.eski_x[i], k.y[i] - k.eski_y[i])
        ava_yapisik = k.niyet[i] == KOVALA and math.hypot(
            k.hedef_x[i] - k.x[i], k.hedef_y[i] - k.y[i]) < 3 * k.yaricap[i]
        if k.mesgul[i] or ava_yapisik or yol > 0.3 * k.hiz_an[i] * dt:
            k.sikisma[i] = max(k.sikisma[i] - dt, 0.0)
            continue
        k.sikisma[i] += dt
        if k.sikisma[i] > a.SIKISMA_SURESI:
            k.sikisma[i] = -a.CEKILME_SURESI
            k.cekilme_yon[i] = _acik_yon(k, i, a, ada, t, g)


@njit(cache=True)
def ayir(k, i, j, a, ada, t):
    """Yeni bölünen iki parçayı gövdenin iki ucuna koyar: i öne, j arkaya."""
    uzak = a.BOLUNME_ARALIK * k.yaricap[i] * math.sqrt(2.0)         # bölünmeden önceki yarıçap
    dx, dy = math.cos(k.yon[i]) * uzak, math.sin(k.yon[i]) * uzak
    _yerlestir(k, i, k.x[i] + dx, k.y[i] + dy, a, ada, t)
    _yerlestir(k, j, k.x[j] - dx, k.y[j] - dy, a, ada, t)
    for n in (i, j):
        k.eski_x[n], k.eski_y[n], k.eski_yon[n], k.eski_faz[n] = k.x[n], k.y[n], k.yon[n], k.faz[n]

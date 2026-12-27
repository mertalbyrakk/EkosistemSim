"""Izgara üstünde çalışan yardımcılar: uzaklık, doldurma, yumuşatma, örnekleme."""
import numpy as np
from numba import njit


@njit(cache=True)
def _edt_1b(f, d, v, z):
    n = f.size
    k = 0
    v[0] = 0
    z[0] = -1e20
    z[1] = 1e20
    for q in range(1, n):
        s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
        while s <= z[k]:
            k -= 1
            s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
        k += 1
        v[k] = q
        z[k] = s
        z[k + 1] = 1e20
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        d[q] = (q - v[k]) ** 2 + f[v[k]]


@njit(cache=True)
def _edt(maske):
    boy, en = maske.shape
    g = np.empty((boy, en))
    m = max(boy, en)
    f, d = np.empty(m), np.empty(m)
    v, z = np.empty(m, np.int64), np.empty(m + 1)
    for x in range(en):
        for y in range(boy):
            f[y] = 0.0 if maske[y, x] else 1e12
        _edt_1b(f[:boy], d[:boy], v, z)
        g[:, x] = d[:boy]
    for y in range(boy):
        f[:en] = g[y]
        _edt_1b(f[:en], d[:en], v, z)
        g[y] = d[:en]
    return np.sqrt(g)


def isaretli_mesafe(ic, hucre):
    """`ic` içinde artı, dışında eksi: sınıra uzaklık (dünya birimi)."""
    return (_edt(~ic) - _edt(ic)) * hucre


@njit(cache=True)
def baglantili(maske, y0, x0):
    """(y0, x0) noktasına bağlı hücreler."""
    boy, en = maske.shape
    sonuc = np.zeros((boy, en), np.bool_)
    if not maske[y0, x0]:
        return sonuc
    yigin = np.empty(boy * en, np.int64)
    yigin[0] = y0 * en + x0
    sonuc[y0, x0] = True
    n = 1
    while n:
        n -= 1
        y, x = divmod(yigin[n], en)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            a, b = y + dy, x + dx
            if 0 <= a < boy and 0 <= b < en and maske[a, b] and not sonuc[a, b]:
                sonuc[a, b] = True
                yigin[n] = a * en + b
                n += 1
    return sonuc


def yumusat(a, sigma):
    """Gauss yumuşatma (sigma hücre cinsinden)."""
    r = max(1, int(np.ceil(3 * sigma)))
    c = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    c /= c.sum()
    for eksen in (0, 1):
        pay = [(0, 0), (0, 0)]
        pay[eksen] = (r, r)
        p = np.pad(a, pay, mode="edge")
        a = sum(k * np.take(p, np.arange(i, i + a.shape[eksen]), axis=eksen)
                for i, k in enumerate(c))
    return a


@njit(cache=True, inline="always")
def ornek(alan, hucre, x, y):
    """Izgaradan ara değerli okuma. (x, y) dünya birimi."""
    boy, en = alan.shape
    u = min(max(x / hucre - 0.5, 0.0), en - 1.001)
    v = min(max(y / hucre - 0.5, 0.0), boy - 1.001)
    i, j = int(u), int(v)
    fu, fv = u - i, v - j
    return ((alan[j, i] * (1 - fu) + alan[j, i + 1] * fu) * (1 - fv)
            + (alan[j + 1, i] * (1 - fu) + alan[j + 1, i + 1] * fu) * fv)


@njit(cache=True, inline="always")
def ornek_kat(alan, kat, hucre, x, y):
    """Üst üste duran ızgaralardan `kat` numaralısını okur."""
    return ornek(alan[kat], hucre, x, y)


@njit(cache=True)
def ornekler(alan, hucre, xs, ys):
    sonuc = np.empty(xs.size)
    for k in range(xs.size):
        sonuc[k] = ornek(alan, hucre, xs[k], ys[k])
    return sonuc

"""Tür tespiti: genleri birbirine benzeyen canlıları gruplar. Yalnızca ölçer, kimseyi etkilemez.

Otçullar ve etçiller ayrı ayrı bir türle başlar. Bir türün genleri arasında belirgin bir boşluk
açılır ve bu boşluk nesillerce sürerse, ayrılan küçük grup yeni tür sayılır. Renk hesaba
katılmaz, çünkü canlının yaşamına bir etkisi yoktur."""
from dataclasses import dataclass

import numpy as np

import config as c

GEN_SAYISI = len(c.GEN_ADLARI) - 1          # renk dışındakiler


@dataclass
class Tur:
    no: int                 # otçulların ya da etçillerin kaçıncı türü
    dogus: float            # simülasyon saniyesi
    nesil: float            # doğduğundaki ortalama nesil
    merkez: np.ndarray      # genlerin ortalaması (logaritma)
    sayi: int = 0
    aday: tuple = None      # sürmekte olan ayrışma: (başladığı nesil, iki grubun merkezleri)


def ayrim(g):
    """Bir grubun genlerindeki en belirgin boşluk. Yeterince belirginse ayrılanların maskesi.

    Her genin ve her ana bileşenin doğrultusunda en iyi kesim aranır. Ölçü, iki yarının
    ortalamaları arasının, kendi içlerindeki yayılıma oranıdır."""
    n = len(g)
    az = max(c.TUR_EN_AZ, int(np.ceil(c.TUR_EN_AZ_PAY * n)))
    if n < 2 * az:
        return None
    m = g - g.mean(axis=0)
    yonler = np.vstack([np.eye(g.shape[1]), np.linalg.eigh(m.T @ m)[1].T])
    en_iyi, maske = c.TUR_AYRIM, None
    sol = np.arange(az, n - az + 1)                             # soldaki grubun büyüklüğü
    for yon in yonler:
        v = m @ yon
        s = np.sort(v)
        t1, t2 = np.cumsum(s), np.cumsum(s * s)
        o1, o2 = t1[sol - 1] / sol, (t1[-1] - t1[sol - 1]) / (n - sol)
        v1 = t2[sol - 1] / sol - o1 ** 2
        v2 = (t2[-1] - t2[sol - 1]) / (n - sol) - o2 ** 2
        oran = (o2 - o1) / np.sqrt(np.maximum((v1 + v2) / 2, 1e-12))
        i = int(oran.argmax())
        if oran[i] > en_iyi:
            en_iyi, maske = oran[i], v > (s[sol[i] - 1] + s[min(sol[i], n - 1)]) / 2
    if maske is None or not 0 < maske.sum() < n:
        return None
    if np.linalg.norm(g[maske].mean(axis=0) - g[~maske].mean(axis=0)) < np.log(1 + c.TUR_GEN_FARKI):
        return None
    return maske if maske.sum() <= n / 2 else ~maske            # azınlık: ayrılan grup


class Turler:
    def __init__(self):
        ilk = [np.log(np.array(b[:GEN_SAYISI])) for b in (c.OTCUL_GENLER, c.ETCIL_GENLER)]
        self.yasayan = [[Tur(1, 0.0, 1.0, m)] for m in ilk]
        self.dogan = [[], []]               # sonradan doğan türler, bitmiş olanlar da
        self._son_no = [1, 1]

    @property
    def sayilar(self):
        return tuple(len(t) for t in self.yasayan)

    def olc(self, dunya):
        """Türleri günceller. Olanları (canlı türü, ne oldu, tür) olarak döndürür."""
        olaylar = []
        for t in range(2):
            no = np.flatnonzero(dunya.canlilar.yasiyor & (dunya.canlilar.tur == t))
            g = np.log(dunya.canlilar.genler[no, :GEN_SAYISI])
            nesil = dunya.canlilar.nesil[no]
            grup = self._yerlestir(t, g, olaylar)
            for tur in list(self.yasayan[t]):
                uye = np.flatnonzero(grup == tur.no)
                yeni = self._ayrisma(tur, g[uye], float(nesil[uye].mean()))
                if yeni is not None:
                    self._son_no[t] += 1
                    ayrilan = uye[yeni]
                    grup[ayrilan] = self._son_no[t]
                    y = Tur(self._son_no[t], dunya.sure, float(nesil[ayrilan].mean()),
                            g[ayrilan].mean(axis=0), ayrilan.size)
                    kalan = uye[~yeni]
                    tur.merkez, tur.sayi, tur.aday = g[kalan].mean(axis=0), kalan.size, None
                    self.yasayan[t].append(y)
                    self.dogan[t].append(y)
                    olaylar.append((t, "doğdu", y))
            dunya.canlilar.grup[no] = grup
        return olaylar

    def _yerlestir(self, t, g, olaylar):
        """Herkesi genleri en yakın olan türe koyar. Üyesi kalmayan tür biter, farkı
        kapanan iki tür yeniden birleşir."""
        while True:
            turler = self.yasayan[t]
            if not len(g):
                olaylar += [(t, "bitti", x) for x in turler]
                self.yasayan[t] = []
                return np.zeros(0, np.int64)
            uzak = np.stack([np.linalg.norm(g - x.merkez, axis=1) for x in turler])
            sira = uzak.argmin(axis=0)
            for i, x in enumerate(turler):
                x.sayi = int((sira == i).sum())
                if x.sayi:
                    x.merkez = g[sira == i].mean(axis=0)
            olaylar += [(t, "bitti", x) for x in turler if not x.sayi]
            grup = np.array([x.no for x in turler])[sira]
            self.yasayan[t] = turler = [x for x in turler if x.sayi]
            yakin = self._birlesen(turler)
            if yakin is None:
                return grup
            eski, yeni = yakin
            eski.merkez = (eski.merkez * eski.sayi + yeni.merkez * yeni.sayi) / (eski.sayi + yeni.sayi)
            turler.remove(yeni)
            olaylar.append((t, "karıştı", yeni))

    @staticmethod
    def _birlesen(turler):
        sinir = np.log(1 + c.TUR_GEN_FARKI) * c.TUR_BIRLESME
        for i, a in enumerate(turler):
            for b in turler[i + 1:]:
                if np.linalg.norm(a.merkez - b.merkez) < sinir:
                    return a, b
        return None

    @staticmethod
    def _ayrisma(tur, g, nesil):
        """Boşluk yeterince sürdüyse ayrılanların maskesi, yoksa None."""
        maske = ayrim(g)
        if maske is None:
            tur.aday = None
            return None
        merkez = np.stack([g[~maske].mean(axis=0), g[maske].mean(axis=0)])
        if tur.aday is not None:
            bas, eski = tur.aday
            duz = np.linalg.norm(merkez - eski, axis=1).sum()
            ters = np.linalg.norm(merkez[::-1] - eski, axis=1).sum()
            ara = np.linalg.norm(eski[0] - eski[1])
            if min(duz, ters) < ara:                # aynı ayrışma sürüyor
                tur.aday = bas, merkez
                return maske if nesil - bas >= c.TUR_SUREK_NESIL else None
        tur.aday = nesil, merkez
        return None

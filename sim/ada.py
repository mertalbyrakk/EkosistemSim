"""Seed'e göre ada üretimi: kıyı, üç eşit bölge ve göller."""
from dataclasses import dataclass

import numpy as np

import config as c
from sim.alan import baglantili, isaretli_mesafe, ornekler, yumusat
from sim.gurultu import katmanli

ORMAN, COL, CAYIR = 0, 1, 2


@dataclass
class Gol:
    x: float
    y: float
    yaricap: float
    uzama: float
    aci: float
    dalga: np.ndarray       # (4 harmonik) x (genlik, faz)
    bolge: int              # -1: ortadaki göl

    def ic(self, X, Y):
        dx, dy = X - self.x, Y - self.y
        ca, sa = np.cos(self.aci), np.sin(self.aci)
        u = (dx * ca + dy * sa) / np.sqrt(self.uzama)
        v = (-dx * sa + dy * ca) * np.sqrt(self.uzama)
        t = np.arctan2(v, u)
        r = self.yaricap * (1 + sum(g * np.cos((k + 2) * t + f)
                                    for k, (g, f) in enumerate(self.dalga)))
        return np.hypot(u, v) < r


class Ada:
    """Izgaralar [satır (y), sütun (x)] düzenindedir."""

    def __init__(self, rng, bolgesiz=False):
        self.bolgesiz = bolgesiz
        self.hucre = h = c.ADA_HUCRE
        self.sekil = (c.DUNYA_BOY // h, c.DUNYA_EN // h)
        self._rng = rng
        y = (np.arange(self.sekil[0]) + 0.5) * h
        x = (np.arange(self.sekil[1]) + 0.5) * h
        self._X, self._Y = np.meshgrid(x, y)
        self._mx, self._my = c.DUNYA_EN / 2, c.DUNYA_BOY / 2

        ada = self._kara_bicimi()
        # Denize uzaklık: karada artı, denizde eksi.
        self.deniz_mesafe = yumusat(isaretli_mesafe(ada, h), c.KIYI_YUMUSATMA)
        ada = self.deniz_mesafe > 0

        aci = self._kivrimli_aci()
        bolge = self._esit_bol(aci, ada)
        self.goller = self._golleri_yerlestir(ada, bolge)
        gol = np.zeros(self.sekil, bool)
        for g in self.goller:
            gol |= g.ic(self._X, self._Y)
        # Göle uzaklık: göl dışında artı, içinde eksi.
        self.gol_mesafe = yumusat(isaretli_mesafe(~gol, h), c.KIYI_YUMUSATMA)

        # Suya uzaklık: karada artı, suda eksi. Hareket ve çizim aynı alanı kullanır.
        self.su_mesafe = np.minimum(self.deniz_mesafe, self.gol_mesafe)
        self.kara = self.su_mesafe > 0
        self.bolge = self._esit_bol(aci, self.kara)     # göller düşülünce yeniden eşitle
        self.agirlik = np.stack([
            yumusat((self.bolge == b).astype(float), c.BOLGE_GECIS / h) for b in range(3)])
        self._sinirlari_kur()
        self.gorus_carpani = np.tensordot(np.array(c.BOLGE_GORUS_CARPANI), self.agirlik, 1)
        if bolgesiz:                # bölgelerin adı kalır, farkları kalkar
            self.gorus_carpani[:] = np.mean(c.BOLGE_GORUS_CARPANI)
        # Bölge kurallarının (sıcak, uzun ot) gücü, sınırda yumuşak geçer.
        self.kural_agirlik = np.full_like(self.agirlik, 1 / 3) if bolgesiz else self.agirlik
        del self._X, self._Y, self._rng

    def _sinirlari_kur(self):
        """Kapalı sınırlar için uzaklık haritaları: 0. katman açık ada, 1 + b. katman b bölgesi.

        engel: yürünebilir yerin kenarına uzaklık (kapalıyken komşu bölge de su gibi).
        icme:  içilebilecek suya uzaklık (kapalıyken yalnızca kendi bölgesinin kıyısı)."""
        h = self.hucre
        # Ana parçasından kopuk kalan küçük cepler çevresindeki bölgeye katılır, içinde kimse hapsolmaz.
        ana = np.zeros((3, *self.sekil), bool)
        for b in range(3):
            parca = (self.bolge == b) & self.kara
            derin = np.where(parca, isaretli_mesafe(parca, h), -1)
            ana[b] = baglantili(self.bolge == b, *map(int, np.unravel_index(derin.argmax(), self.sekil)))
        self.sinir_bolge = self.bolge.copy()
        cep = ~ana.any(axis=0)
        if cep.any():
            uzak = np.stack([-isaretli_mesafe(a, h) for a in ana])
            self.sinir_bolge[cep] = uzak.argmin(axis=0)[cep]
        self.sinir_mesafe = np.stack([yumusat(isaretli_mesafe(self.sinir_bolge == b, h), c.KIYI_YUMUSATMA)
                                      for b in range(3)])
        self.engel = np.stack([self.su_mesafe, *np.minimum(self.su_mesafe, self.sinir_mesafe)])
        self.icme = np.stack([self.su_mesafe, *(
            yumusat(isaretli_mesafe(self.kara | (self.sinir_bolge != b), h), c.KIYI_YUMUSATMA)
            for b in range(3))])

    def _kara_bicimi(self):
        rng = self._rng
        dx = (self._X - self._mx) / c.ADA_YARICAP_X
        dy = (self._Y - self._my) / c.ADA_YARICAP_Y
        t = np.arctan2(dy, dx)
        kenar = np.ones(self.sekil)
        for k in range(2, c.ADA_BICIM_DALGA + 1):
            kenar += (c.ADA_BICIM_GENLIK / np.sqrt(k) * rng.uniform(0.4, 1)
                      * np.cos(k * t + rng.uniform(0, 2 * np.pi)))
        olcek = min(c.ADA_YARICAP_X, c.ADA_YARICAP_Y)
        alan = (kenar - np.hypot(dx, dy)) * olcek
        alan += katmanli(rng, self.sekil, self.hucre, c.KIYI_GURULTU)
        dunya_kenari = np.minimum.reduce([self._X, c.DUNYA_EN - self._X,
                                          self._Y, c.DUNYA_BOY - self._Y])
        # Dünyanın kenarına yaklaştıkça kara yumuşakça alçalır, kıyı düz kesilmez.
        yakin = np.clip(1 - dunya_kenari / c.DENIZ_KENAR_GECIS, 0, 1)
        alan -= c.DENIZ_KENAR_GUC * yakin ** 2
        kara = np.minimum(alan, dunya_kenari - c.DENIZ_KENAR_PAYI) > 0
        # Kopuk adacıkları at, içeride kalan su birikintilerini doldur.
        kara = baglantili(kara, self.sekil[0] // 2, self.sekil[1] // 2)
        return ~baglantili(~kara, 0, 0)

    def _kivrimli_aci(self):
        """Merkez çevresinde kuzeyden saat yönüne [0, 1) açı, kıvrımlı sınırlar için bükülmüş."""
        rng = self._rng
        dx, dy = self._X - self._mx, self._Y - self._my
        # Merkezde bükme yok, böylece üç bölge tam ortada buluşur.
        guc = np.clip(np.hypot(dx, dy) / c.BOLGE_GURULTU[0][0], 0, 1)
        dx = dx + guc * katmanli(rng, self.sekil, self.hucre, c.BOLGE_GURULTU)
        dy = dy + guc * katmanli(rng, self.sekil, self.hucre, c.BOLGE_GURULTU)
        bas = np.radians(c.BOLGE_BASLANGIC_ACI
                         + rng.uniform(-c.BOLGE_ACI_OYNAMA, c.BOLGE_ACI_OYNAMA))
        return ((np.arctan2(dx, -dy) - bas) / (2 * np.pi)) % 1.0

    @staticmethod
    def _esit_bol(aci, kara):
        """Açı sınırlarını karayı üç eşit alana bölecek yerden seçer."""
        a, b = np.quantile(aci[kara], [1 / 3, 2 / 3])
        # Kuzeyden saat yönüne: çöl, çayır, orman (harita.png düzeni).
        return np.where(aci < a, COL, np.where(aci < b, CAYIR, ORMAN)).astype(np.int8)

    def _yeni_gol(self, x, y, yaricap, uzama, bolge):
        rng = self._rng
        dalga = np.column_stack([
            rng.uniform(0.3, 1, 4) * c.GOL_BICIM_GENLIK / np.arange(1, 5) ** 0.5,
            rng.uniform(0, 2 * np.pi, 4)])
        return Gol(x, y, yaricap, uzama, rng.uniform(0, np.pi), dalga, bolge)

    def _golleri_yerlestir(self, ada, bolge):
        rng, h = self._rng, self.hucre
        goller = [self._yeni_gol(self._mx, self._my, c.GOL_ORTA_YARICAP,
                                 rng.uniform(*c.GOL_ORTA_UZAMA), -1)]
        for b in range(3):
            sinir = isaretli_mesafe(bolge == b, h)
            for _ in range(c.BOLGE_BASINA_GOL):
                ara = np.minimum.reduce([np.hypot(self._X - g.x, self._Y - g.y) for g in goller])
                # Yer dar kalırsa koşulları birlikte gevşet.
                for gevsek in (1, 0.85, 0.7, 0.55, 0.4, 0.2):
                    uygun = np.flatnonzero((self.deniz_mesafe > c.GOL_KIYI_MESAFE * gevsek)
                                           & (sinir > c.GOL_SINIR_MESAFE * gevsek)
                                           & (ara > c.GOL_ARALIK * gevsek))
                    if uygun.size:
                        break
                adaylar = rng.choice(uygun, c.GOL_ADAY)
                # Adaylar arasından diğer göllerden epey uzak olanlardan biri.
                sec = adaylar[np.argsort(ara.flat[adaylar], kind="stable")[int(c.GOL_ADAY * 0.8)]]
                goller.append(self._yeni_gol(self._X.flat[sec], self._Y.flat[sec],
                                             rng.uniform(*c.GOL_YARICAP),
                                             rng.uniform(*c.GOL_UZAMA), b))
        return goller

    # --- Okuma ---
    def suya_uzaklik(self, xs, ys):
        return ornekler(self.su_mesafe, self.hucre, np.atleast_1d(np.asarray(xs, float)),
                        np.atleast_1d(np.asarray(ys, float)))

    def bolge_no(self, xs, ys):
        """Noktaların bölgesi (0-2)."""
        satir = np.clip((np.asarray(ys) / self.hucre).astype(int), 0, self.sekil[0] - 1)
        sutun = np.clip((np.asarray(xs) / self.hucre).astype(int), 0, self.sekil[1] - 1)
        return self.sinir_bolge[satir, sutun].astype(np.int64)

    def gorus_orani(self, x, y):
        return float(ornekler(self.gorus_carpani, self.hucre, np.array([float(x)]),
                              np.array([float(y)]))[0])

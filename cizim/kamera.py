"""Kamera: dünya ile ekran arasındaki dönüşüm, yakınlaşma ve takip."""
import math

import config as c


class Kamera:
    def __init__(self, en, boy):
        self.x, self.y = c.DUNYA_EN / 2, c.DUNYA_BOY / 2
        self.zoom = self.hedef_zoom = c.ZOOM_BASLANGIC
        self._capa = None           # zoom sırasında yerinde kalan nokta: ekran ve dünya
        self.boyutlan(en, boy)

    def boyutlan(self, en, boy):
        self.en, self.boy = en, boy
        self.en_az = min(en / c.DUNYA_EN, boy / c.DUNYA_BOY)    # bütün ada sığar
        self.hedef_zoom = max(self.hedef_zoom, self.en_az)
        self.zoom = max(self.zoom, self.en_az)
        self._yerles()

    @property
    def zoom_suruyor(self):
        return self.zoom != self.hedef_zoom

    def _yerles(self):
        """Dünyanın dışına taşma ve ekran kaymasını tam piksele oturt."""
        for eksen, uzunluk, dunya in (("x", self.en, c.DUNYA_EN), ("y", self.boy, c.DUNYA_BOY)):
            yari = uzunluk / 2 / self.zoom
            deger = getattr(self, eksen)
            setattr(self, eksen, dunya / 2 if 2 * yari >= dunya
                    else min(max(deger, yari), dunya - yari))
        self.kx = round(self.x * self.zoom - self.en / 2)
        self.ky = round(self.y * self.zoom - self.boy / 2)

    def ekrana(self, x, y):
        return x * self.zoom - self.kx, y * self.zoom - self.ky

    def dunyaya(self, sx, sy):
        return (sx + self.kx) / self.zoom, (sy + self.ky) / self.zoom

    def git(self, x, y):
        self.x, self.y = x, y
        self._capa = None
        self._yerles()

    def kaydir(self, dx, dy):
        self.git(self.x - dx / self.zoom, self.y - dy / self.zoom)

    def yakinlas(self, tik, sx, sy):
        self.hedef_zoom = min(max(self.hedef_zoom * c.ZOOM_ADIM ** tik, self.en_az), c.ZOOM_EN_COK)
        # 1x'e çok yaklaşınca tam 1x'e otur, görüntü en net hâlinde olsun.
        if abs(math.log(self.hedef_zoom)) < math.log(c.ZOOM_ADIM) * 0.45:
            self.hedef_zoom = 1.0
        self._capa = (sx, sy, *self.dunyaya(sx, sy))

    def guncelle(self, dt, takip=None):
        if self.zoom_suruyor:
            oran = math.log(self.hedef_zoom / self.zoom)
            self.zoom *= math.exp(oran * (1 - math.exp(-c.ZOOM_YUMUSAKLIK * dt)))
            if abs(oran) < 0.004:
                self.zoom = self.hedef_zoom
            if self._capa and takip is None:
                sx, sy, wx, wy = self._capa
                self.x = wx - (sx - self.en / 2) / self.zoom
                self.y = wy - (sy - self.boy / 2) / self.zoom
        if takip is not None:
            k = 1 - math.exp(-c.TAKIP_YUMUSAKLIK * dt)
            self.x += (takip[0] - self.x) * k
            self.y += (takip[1] - self.y) * k
        self._yerles()

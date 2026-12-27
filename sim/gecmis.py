"""Adanın geçmişi: grafikler için belli aralıklarla alınan sayımlar."""
import numpy as np

import config as c


class Gecmis:
    """Kayıt sayısı sınırlıdır. Dolunca biri atılıp biri tutulur, böylece hep baştan bugüne uzanır."""

    def __init__(self):
        self.aralik = c.GECMIS_ARALIK
        self._sure, self._sayilar, self._genler = [], [], []

    def kaydet(self, dunya):
        if dunya.adim_no % self.aralik:
            return
        self._sure.append(dunya.sure)
        self._sayilar.append(dunya.sayilar())
        self._genler.append(dunya.gen_ortalamalari())
        if len(self._sure) > c.GECMIS_EN_COK:
            self.aralik *= 2
            for liste in (self._sure, self._sayilar, self._genler):
                del liste[1::2]

    def __len__(self):
        return len(self._sure)

    @property
    def sure(self):
        return np.array(self._sure)

    @property
    def sayilar(self):
        """[kayıt, (otçul, etçil, yonca, et)]"""
        return np.array(self._sayilar)

    @property
    def genler(self):
        """[kayıt, tür, gen] ortalamaları. Tür bittiyse NaN."""
        return np.array(self._genler)

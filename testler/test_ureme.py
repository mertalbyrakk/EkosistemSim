"""3. aşamanın kuralları: genlerin bedeli, bölünme, kalıtım ve büyüme."""
import numpy as np
import pytest

import config as c
from sim.beden import YARIM_BOY
from sim.canlilar import BOYUT, ETCIL, GORME, HIZ, METABOLIZMA, OTCUL, RENK, UREME_ESIGI
from test_kurallar import kos, sahne


def gen_ver(d, i, **genler):
    adlar = dict(boyut=BOYUT, hiz=HIZ, gorme=GORME, metabolizma=METABOLIZMA,
                 ureme_esigi=UREME_ESIGI, renk=RENK)
    for ad, deger in genler.items():
        d.canlilar.genler[i, adlar[ad]] = deger
    d.canlilar._bedeni_yenile()


def bolunecek(tur=OTCUL, **genler):
    """Bölünmeye hazır tek canlı."""
    d, k, *_ = sahne(tur == OTCUL, tur == ETCIL)
    gen_ver(d, 0, **genler)
    k.enerji[0], k.ureme_bekle[0] = k.enerji_kap[0], 0
    return d, k


def bolunene_dek(d, saniye=5):
    """Bölündüğü adımda durur ve True döndürür."""
    for _ in range(round(saniye / c.ADIM_SURESI)):
        d.adim()
        if d.dogumlar.any():
            return True
    return False


# --- Bedeller ---
def harcanan(saniye=5, **genler):
    """Tek otçulun gezinirken oran olarak değil, enerji olarak harcadığı."""
    d, k, *_ = sahne(1, 0)
    gen_ver(d, 0, ureme_esigi=9, **genler)
    once = k.enerji[0]
    kos(d, saniye)
    return once - k.enerji[0], k


def test_ustunlugun_bedeli_enerji():
    olagan, k = harcanan()
    for gen in ("boyut", "hiz", "gorme", "metabolizma"):
        assert harcanan(**{gen: 1.6})[0] > 1.05 * olagan, gen
        assert harcanan(**{gen: 0.6})[0] < 0.97 * olagan, gen


def test_iri_beden_cok_depolar_guclu_ve_hizli():
    _, k = harcanan()
    _, iri = harcanan(boyut=1.5)
    assert iri.enerji_kap[0] > k.enerji_kap[0] and iri.can_kap[0] > k.can_kap[0]
    assert iri.kosma[0] > k.kosma[0] and iri.yurume[0] > k.yurume[0]


def test_dusuk_metabolizma_gec_buyur_yavas_toparlanir():
    sonuc = []
    for m in (0.6, 1.0):
        d, k, *_ = sahne(1, 0)
        k.buyume[0] = YARIM_BOY
        gen_ver(d, 0, metabolizma=m)
        k.can[0] = 0.5 * k.can_kap[0]
        kos(d, 10)
        sonuc.append((k.buyume[0], k.can[0] / k.can_kap[0]))
    assert sonuc[0][0] < sonuc[1][0] and sonuc[0][1] < sonuc[1][1]


# --- Bölünme ---
def icerik(k):
    """Canlıların taşıdığı bütün enerji: depo, mide ve öldüğünde ete dönüşecek beden."""
    y = k.yasiyor
    return (k.enerji[y] + k.mide[y] + c.ET_KUTLE_ENERJI * k.kutle[y]).sum()


@pytest.mark.parametrize("tur", (OTCUL, ETCIL))
def test_bolununce_her_sey_paylasilir_bedel_dusulur(tur):
    d, k = bolunecek(tur)
    k.mide[0], k.enerji[0] = 10, 0.9 * k.enerji_kap[0]
    once, kutle, can, depo = icerik(k), k.kutle[0], k.can[0], k.enerji_kap[0]
    y = k.bol(np.random.default_rng(0), 0, np.random.default_rng(1))
    k = d.canlilar
    assert once - icerik(k) == pytest.approx(c.UREME_BEDELI[tur] * depo)
    for ad in ("kutle", "enerji", "mide", "can"):
        assert getattr(k, ad)[0] == pytest.approx(getattr(k, ad)[y]), ad
    assert k.kutle[0] == pytest.approx(kutle / 2) and k.can[0] == pytest.approx(can / 2)
    assert k.nesil[y] == 2 and k.ebeveyn[y] == k.kimlik[0] and k.yavru[0] == 1


def test_yoktan_enerji_olusmaz():
    """İki yarının büyürken kazanacağı beden, bölünme bedelinden fazla olamaz."""
    for tur in (OTCUL, ETCIL):
        assert c.UREME_BEDELI[tur] * c.ENERJI_DEPOSU[tur] >= c.ET_KUTLE_ENERJI
        d, k = bolunecek(tur)
        ilk = icerik(k)
        for _ in range(round((c.BOLUNME_SURESI + 2 * c.BUYUME_SURESI) / c.ADIM_SURESI)):
            d.yonca.boy.fill(0)
            d.canlilar.can[:], d.canlilar.su[:] = d.canlilar.can_kap, 1     # büyüyene dek yaşasın
            d.adim()
            assert icerik(d.canlilar) <= ilk
        assert (d.canlilar.buyume[d.canlilar.yasiyor] == 1).all()
        assert d.dogumlar[tur] == 1


def test_etcil_daha_pahali_urer():
    bedel = np.array(c.UREME_BEDELI) * c.ENERJI_DEPOSU
    esik = np.array(c.UREME_ESIGI) * c.ENERJI_DEPOSU
    assert bedel[ETCIL] > bedel[OTCUL] and esik[ETCIL] > esik[OTCUL]
    assert c.BOLUNME_BEKLEME[ETCIL] > c.BOLUNME_BEKLEME[OTCUL]


def test_esigi_gecmeyen_ve_bekleyen_bolunmez():
    d, k = bolunecek()
    k.enerji[0] = 0.95 * k.ureme_enerji[0]
    assert not bolunene_dek(d)
    d, k = bolunecek()
    k.ureme_bekle[0] = 3
    kos(d, 2.9)
    assert k.bolunme[0] == 0 and not d.dogumlar.any()
    kos(d, 0.3)
    assert k.bolunme[0] > 0


def test_iki_parca_da_bekler_ve_buyumeden_bolunmez():
    d, k = bolunecek()
    assert bolunene_dek(d)
    k = d.canlilar
    y = np.flatnonzero(k.yasiyor)
    assert y.size == 2 and (k.ureme_bekle[y] == c.BOLUNME_BEKLEME[OTCUL]).all()
    k.ureme_bekle[y] = 0
    k.enerji[y] = k.enerji_kap[y]
    kos(d, 3)
    assert d.dogumlar[OTCUL] == 1 and (k.buyume[y] < 1).all()


def test_bolunme_suresi_kadar_surer_ve_parcalar_ayri_durur():
    d, k = bolunecek()
    d.adim()
    assert k.bolunme[0] == pytest.approx(c.BOLUNME_SURESI)
    kos(d, c.BOLUNME_SURESI - 2 * c.ADIM_SURESI)
    assert not d.dogumlar.any()
    assert bolunene_dek(d, 0.2)
    k = d.canlilar
    i, y = np.flatnonzero(k.yasiyor)
    uzak = np.hypot(k.x[i] - k.x[y], k.y[i] - k.y[y])
    assert uzak > (k.yaricap[i] + k.yaricap[y]) * c.CARPISMA_PAYI


def test_enerjisi_biterse_bolunmekten_vazgecer():
    d, k = bolunecek()
    d.adim()
    k.enerji[0] = 0.5 * c.UREME_BEDELI[OTCUL] * k.enerji_kap[0]
    kos(d, 2)
    assert not d.dogumlar.any() and k.bolunme[0] == 0


def test_dusuk_esik_erken_bolunur_yavru_az_enerjiyle_dogar():
    enerji = []
    for esik in (0.75, 1.0):
        d, k = bolunecek(ureme_esigi=esik)
        k.enerji[0] = 1.02 * k.ureme_enerji[0]
        assert bolunene_dek(d)
        k = d.canlilar
        enerji.append(k.enerji[k.nesil == 2].mean())
    assert enerji[0] < 0.85 * enerji[1]


# --- Kalıtım ---
def test_yavru_ebeveynin_genlerini_kucuk_mutasyonla_alir():
    d, k = bolunecek(boyut=1.2, hiz=1.5, gorme=0.8, renk=200)
    ilk, rng = k.genler[0].copy(), np.random.default_rng(0)
    for _ in range(2000):
        d.canlilar.enerji[0] = 1e6
        d.canlilar.buyume[0] = 1
        d.canlilar.bol(rng, 0, rng)
    k = d.canlilar
    assert (k.genler[0] == ilk).all()                               # ebeveyn değişmez
    y = k.genler[k.nesil == 2]
    assert len(y) == 2000
    oran = np.log(y[:, :RENK] / ilk[:RENK])
    assert oran.std(axis=0) == pytest.approx(c.MUTASYON, rel=0.1)
    assert oran.mean(axis=0) == pytest.approx(0, abs=0.01)          # yönü yok
    assert (y[:, RENK] - 200).std() == pytest.approx(c.RENK_MUTASYON, rel=0.1)
    assert np.abs(np.corrcoef(oran.T) - np.eye(RENK)).max() < 0.1   # genler ayrı ayrı oynar


def test_yavru_buyur_ve_olenin_yeri_temiz_devredilir():
    d, k = bolunecek()
    assert bolunene_dek(d)
    k = d.canlilar
    i = int(np.flatnonzero(k.nesil == 2)[0])
    ilk = k.yaricap[i]
    k.ureme_bekle[:] = 1e9
    for _ in range(8):
        k.enerji[k.yasiyor], k.su[:] = k.enerji_kap[k.yasiyor], 1
        kos(d, c.BUYUME_SURESI / 5)
    assert k.yaricap[i] > ilk and k.yaricap[i] == pytest.approx(
        c.YARICAP[OTCUL] * k.genler[i, BOYUT], rel=1e-3)
    d._oldur(i, 1)
    eski, k.enerji[0] = k.kimlik[i], k.enerji_kap[0]
    while not k.yasiyor[i]:
        k.enerji[0] = k.enerji_kap[0]
        k.bol(np.random.default_rng(1), 0, np.random.default_rng(1))
    assert k.kimlik[i] > eski and k.yas[i] == 0 and k.yavru[i] == 0 and k.katil[i] == 0
    canli = k.kimlik[k.yasiyor]
    assert np.unique(canli).size == canli.size


# --- Alan ---
@pytest.mark.parametrize("tur", (OTCUL, ETCIL))
@pytest.mark.parametrize("uzaklik, bolunur", ((0.8, False), (1.3, True)))
def test_cevresi_kalabalik_olan_bolunemez(monkeypatch, tur, uzaklik, bolunur):
    monkeypatch.setattr(c, "ALAN_YARICAP", (200, 200))
    monkeypatch.setattr(c, "ALAN_EN_COK", (1, 1))
    d, k, *_ = sahne(2 * (tur == OTCUL), 2 * (tur == ETCIL))
    k.x[1], k.y[1] = k.x[0] + 200 * uzaklik, k.y[0]
    d._izgarayi_kur()
    k.enerji[0], k.ureme_bekle[:] = k.enerji_kap[0], (0, 1e9)
    d.adim()
    assert (k.bolunme[0] > 0) == bolunur
    assert (k.ureme_bekle[0] > 0) != bolunur    # takılan bir süre bekler


def test_baska_tur_alani_doldurmaz(monkeypatch):
    monkeypatch.setattr(c, "ALAN_EN_COK", (1, 1))
    d, k, *_ = sahne(1, 1)
    k.x[1], k.y[1] = k.x[0] + 100, k.y[0]
    d._izgarayi_kur()
    k.enerji[0], k.ureme_bekle[:] = k.enerji_kap[0], (0, 1e9)
    d.adim()
    assert k.bolunme[0] > 0

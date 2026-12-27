"""2. aşamanın kuralları: her biri elle kurulmuş küçük sahnelerde denenir."""
import numpy as np
import pytest

import config as c
from sim.agac import Agaclar
from sim.beden import ACLIK, AV, SUSUZLUK, YASLILIK
from sim.canlilar import BOYUT, ETCIL, OTCUL
from sim.demet import ARA, ETE, KAC, KOVALA, SU, YONCA
from sim.dunya import Dunya


def sahne(otcul, etcil, tok=True):
    """Çayırda, sudan uzak bir yerde duran canlılar. (dünya, canlılar, x, y)"""
    d = Dunya(21, otcul=otcul, etcil=etcil)
    k, a = d.canlilar, d.ada
    acik = np.where((a.agirlik[2] > 0.999), a.su_mesafe, 0)
    s, u = np.unravel_index(acik.argmax(), acik.shape)
    x, y = u * a.hucre, s * a.hucre
    k.x[:], k.y[:], k.yon[:] = x, y, 0.0
    k.su[:], k.yas[:] = 1.0, 0.0
    k.ureme_bekle[:] = 1e9                      # sahnelenen canlı kendiliğinden bölünmesin
    k.enerji[:] = k.enerji_kap * (1 if tok else 0.4)
    d.yonca.boy[:] = 0
    d._izgarayi_kur()
    return d, k, x, y


def kos(d, saniye):
    for _ in range(round(saniye / c.ADIM_SURESI)):
        d.adim()


def yerlestir(d, i, x, y, yon=0.0):
    k = d.canlilar
    k.x[i], k.y[i], k.yon[i] = x, y, yon
    d._izgarayi_kur()


# --- Görüş ve kaçış ---
@pytest.mark.parametrize("derece, kacar", [(0, True), (45, True), (60, False), (180, False)])
def test_otcul_yalnizca_gordugu_avcidan_kacar(derece, kacar):
    d, k, x, y = sahne(1, 1)
    t = np.radians(derece)
    yerlestir(d, 1, x + 120 * np.cos(t), y + 120 * np.sin(t), t)
    kos(d, 0.1)
    assert (k.niyet[0] == KAC) == kacar
    if kacar:
        once = np.hypot(k.x[1] - k.x[0], k.y[1] - k.y[0])
        kos(d, 2.5)
        assert np.hypot(k.x[1] - k.x[0], k.y[1] - k.y[0]) > once + 50


def test_otculun_gorusu_etcilden_genis():
    assert c.GORUS_ACISI[OTCUL] > c.GORUS_ACISI[ETCIL]


# --- Avlanma ve et ---
def test_tok_etcil_avlanmaz_ac_etcil_avlanir():
    d, k, x, y = sahne(1, 1)
    yerlestir(d, 0, x + 120, y)
    kos(d, 0.2)
    assert k.niyet[1] not in (ARA, KOVALA)
    k.enerji[1] = 0.4 * k.enerji_kap[1]
    kos(d, 0.2)
    assert k.niyet[1] == KOVALA


def test_oldurunce_et_belirir_ve_avci_onu_yer():
    d, k, x, y = sahne(1, 1, tok=False)
    yerlestir(d, 0, x + 60, y)
    once = k.enerji[1] + k.mide[1]
    for _ in range(300):
        d.adim()
        if not k.yasiyor[0]:
            break
    assert d.olumler[OTCUL, AV] == 1 and d.etler.sayi == 1
    assert k.enerji[1] + k.mide[1] < once           # öldürmek tek başına doyurmaz
    assert np.hypot(d.etler.x[0] - k.x[0], d.etler.y[0] - k.y[0]) < 1
    ac = k.aclik[1]
    kos(d, 5)
    assert k.aclik[1] < ac - 0.2


def test_eti_baska_etciller_de_yer():
    d, k, x, y = sahne(0, 2, tok=False)
    d.etler.ekle(x + 80, y, 90.0)
    yerlestir(d, 0, x, y - 20, 0.2)
    yerlestir(d, 1, x + 160, y + 20, np.pi)
    kos(d, 4)
    assert (k.mide > 0).all() or (k.aclik < 0.5).all()


def test_en_az_enerjiyle_ulasilani_secer():
    d, k, x, y = sahne(1, 1, tok=False)
    yerlestir(d, 0, x + 100, y + 30)
    d.etler.ekle(x + 110, y - 30, 60.0)
    kos(d, 0.12)
    assert k.niyet[1] == ETE                        # aynı uzaklıkta et, kaçan avdan ucuz


def test_et_otuz_saniyede_curur_ve_yoncayi_besler():
    d, k, x, y = sahne(0, 0)
    d.etler.ekle(x, y, 80.0)
    kos(d, c.ET_CURUME_SURESI * 0.5)
    assert d.etler.enerji[0] == pytest.approx(40, abs=2)
    assert d.yonca.gubre.max() > 0.5
    kos(d, c.ET_CURUME_SURESI * 0.5 + 1)
    assert d.etler.sayi == 0


def test_acliktan_olen_az_et_birakir():
    d, k, x, y = sahne(2, 0)
    k.enerji[0] = 0
    d._oldur(0, ACLIK)
    d._oldur(1, YASLILIK)
    assert d.etler.enerji[0] < d.etler.enerji[1] / 2


# --- İhtiyaçlar ---
def test_ac_otcul_gordugu_yoncayi_yer():
    d, k, x, y = sahne(1, 0, tok=False)
    n = int(np.hypot(d.yonca.x - (x + 100), d.yonca.y - y).argmin())
    d.yonca.boy[n] = 1
    kos(d, 0.2)
    assert k.niyet[0] == YONCA and k.hedef[0] == n
    e = k.enerji[0]
    kos(d, 6)
    assert k.enerji[0] > e + 0.5 * c.YONCA_ENERJISI


def test_susayan_suyu_gorunce_icer():
    d, k, x, y = sahne(1, 0)
    g = d.ada.goller[-1]
    # Gölün 150 birim solunda, göle bakarken.
    sx = g.x
    while d.ada.suya_uzaklik(sx, g.y)[0] < 150:
        sx -= 5
    yerlestir(d, 0, sx, g.y, 0.0)
    k.su[0] = 0.3
    kos(d, 0.2)
    assert k.niyet[0] == SU and k.hedef[0] == 0
    kos(d, 10)
    assert k.su[0] > 0.8 and d.ada.suya_uzaklik(k.x[0], k.y[0])[0] > 0


@pytest.mark.parametrize("alan, sebep", [("enerji", ACLIK), ("su", SUSUZLUK)])
def test_aclik_ve_susuzluk_oldurur(alan, sebep):
    d, k, x, y = sahne(1, 0)
    getattr(k, alan)[0] = 0
    for _ in range(round(c.CAN_DEPOSU / c.ACLIK_HASARI) + 1):
        d.yonca.boy[:] = 0                      # yeniden biten yoncayı bulup kurtulmasın
        kos(d, 1)
    assert not k.yasiyor[0] and d.olumler[OTCUL, sebep] == 1


def test_yaslanan_olur_ve_yok_olus_kaydi_duser():
    d, k, x, y = sahne(1, 1)
    k.yas[1] = k.omur[1]
    kos(d, 0.1)
    assert d.olumler[ETCIL, YASLILIK] == 1
    assert [yazi for _, yazi in d.olaylar] == ["Etçiller 1. nesilde yok oldu"]
    kos(d, 1)                                       # simülasyon sürer
    assert k.yasiyor[0]


# --- Çarpışma ve ağaçlar ---
def test_canlilar_ic_ice_gecmez():
    d = Dunya(22)
    kos(d, 20)
    k = d.canlilar
    no = np.flatnonzero(k.yasiyor)
    x, y, r = k.x[no], k.y[no], k.yaricap[no]
    uzak = np.hypot(x[:, None] - x, y[:, None] - y) / (r[:, None] + r)
    uzak = uzak[np.triu_indices(len(no), 1)]
    assert (uzak < 0.75).sum() <= 2 and (uzak < 0.9).sum() < 0.03 * len(no)


def test_agaclar_seyrek_ve_ayni_seedde_ayni():
    d = Dunya(23, otcul=1, etcil=0)
    a = d.agaclar
    ara = np.hypot(a.x[:, None] - a.x, a.y[:, None] - a.y)
    np.fill_diagonal(ara, 1e9)
    assert ara.min() >= c.AGAC_ARALIK and len(a) > 200
    b = Agaclar(np.random.default_rng(np.random.SeedSequence(23).spawn(5)[4]), d.ada)
    assert np.array_equal(a.x, b.x)


def test_agacin_cevresinden_dolanir():
    d, k, x, y = sahne(1, 0, tok=False)
    a = d.agaclar
    # Bir ağacın arkasındaki yoncaya gider, içinden geçmeden.
    for i in range(len(a)):
        n = int(np.hypot(d.yonca.x - (a.x[i] + a.r[i] + 14), d.yonca.y - a.y[i]).argmin())
        bas = np.array([a.x[i] - a.r[i] - 20, a.y[i]])
        uzak = np.hypot(d.yonca.x[n] - bas[0], d.yonca.y[n] - bas[1])
        if d.yonca.bolge[n] >= 0 and a.bosluk([bas[0]], [bas[1]])[0] > 19 and uzak < 100:
            break
    d.yonca.boy[n] = 1
    yerlestir(d, 0, *bas)
    for _ in range(400):
        d.adim()
        assert a.bosluk(k.x[:1], k.y[:1])[0] > 0.95 * k.yaricap[0]
        if k.mesgul[0]:
            break
    assert k.mesgul[0]


# --- Boyutun harcaması ---
def test_iri_cok_yakar_ama_kucuk_birim_basina_daha_cok_yakar():
    d, k, *_ = sahne(2, 2)
    k.genler[[1, 3], BOYUT] = 0.5
    k.bedeni_hesapla()
    birim = k.harcama_kutle / k.kutle
    assert k.harcama_kutle[1] < k.harcama_kutle[0] and birim[1] > 3 * birim[0]
    assert (k.harcama_kutle[2:] == k.harcama_kutle[:2]).all()       # iki türde aynı formül


# --- Hız ---
def test_kucuk_beden_ayni_genle_yavastir_iki_turde_ayni_formul():
    d, k, *_ = sahne(2, 2)
    k.genler[[1, 3], BOYUT] = 0.7
    k.bedeni_hesapla()
    for hiz in (k.yurume, k.kosma):
        assert hiz[1] / hiz[0] == pytest.approx(0.7 ** c.BOYUT_HIZ) and hiz[1] < hiz[0]
        assert hiz[3] / hiz[2] == pytest.approx(hiz[1] / hiz[0])

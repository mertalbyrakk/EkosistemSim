"""Bütün sayılar burada. Uzunluklar dünya birimi, süreler saniye, açılar derece."""

# --- Genel ---------------------------------------------------------------
SEED = None                 # None: her açılışta yeni ada. Sayı yazılırsa hep o ada.
ADIM_SURESI = 1 / 30        # sabit zaman adımı (simülasyon saniyesi)
BASLANGIC_OTCUL = 1000
BASLANGIC_ETCIL = 100

# --- Dünya ve ada --------------------------------------------------------
DUNYA_EN = 8000
DUNYA_BOY = 6400
ADA_HUCRE = 10              # ada haritasının çözünürlüğü

ADA_YARICAP_X = 3480        # adanın ortalama yarı eni
ADA_YARICAP_Y = 2780        # adanın ortalama yarı boyu
ADA_BICIM_GENLIK = 0.075    # genel biçimin yuvarlaktan sapması (oran)
ADA_BICIM_DALGA = 6         # çevredeki büyük girinti çıkıntı sayısı
KIYI_GURULTU = ((1000, 270), (420, 160), (180, 55))   # (dalga boyu, genlik)
KIYI_YUMUSATMA = 1.6        # kıyı çizgisinin yumuşatılması (hücre)
DENIZ_KENAR_PAYI = 120      # dünyanın kenarında hep deniz kalan şerit
DENIZ_KENAR_GECIS = 600     # kenara bu kadar yaklaşınca kara alçalmaya başlar
DENIZ_KENAR_GUC = 700

BOLGE_BASLANGIC_ACI = 0     # orman/çöl sınırının yönü (0 = kuzey)
BOLGE_ACI_OYNAMA = 10       # seed'e göre bu yönün oynaması (±)
BOLGE_GURULTU = ((1500, 300), (600, 110), (260, 35))  # sınır kıvrımı (dalga boyu, genlik)
BOLGE_GECIS = 45            # iki bölge arasındaki yumuşak geçişin yarı genişliği

BOLGE_BASINA_GOL = 2
GOL_YARICAP = (185, 250)
GOL_UZAMA = (1.0, 1.7)
GOL_ORTA_YARICAP = 175
GOL_ORTA_UZAMA = (1.0, 1.2)
GOL_BICIM_GENLIK = 0.09
GOL_KIYI_MESAFE = 480       # göl merkezinin denize en az uzaklığı
GOL_SINIR_MESAFE = 420      # göl merkezinin bölge sınırına en az uzaklığı
GOL_ARALIK = 1000           # göller arası en az uzaklık
GOL_ADAY = 60               # denenen rastgele yer sayısı

# --- Bölgeler (sıra: orman, çöl, çayır) ----------------------------------
BOLGE_GORUS_CARPANI = (0.5, 1.0, 1.0)     # ormanda görüş kısa

BASLANGIC_YONCAYA_GORE = True       # canlılar bölgelere yonca kapasitesiyle orantılı dağılır (False: her yere eşit)
COL_HAREKET = 1.5                   # sıcak: çölde hareketin enerji bedeli bu katı (1: kapalı)
COL_SUSAMA = 0.5                    # sıcak: susama 1 + bu x kütle katına çıkar, iri olan çabuk susar (0: kapalı)
CAYIR_OT = 1.0                      # uzun ot: duran canlı görüş mesafesinin ancak bu payından fark edilir (1: kapalı)
CAYIR_OT_HIZ = 60.0                 # bu hızla giden canlıyı ot saklamaz
BOLGE_GECISI_ACIK = True            # False: ada kapalı sınırlarla başlar (oyunda S tuşu ya da düğme)

# --- Yonca ---------------------------------------------------------------
YONCA_KAPASITE = (180, 30, 100)     # 1 milyon birim kareye en çok yonca
YONCA_BASLANGIC_ORAN = 0.4          # başlangıçta kapasitenin ne kadarı dolu
YONCA_COGALMA = 0.01                # saniyelik çoğalma hızı (lojistik)
YONCA_TOHUM = 0.001                 # boş alana kendiliğinden düşen tohum oranı
YONCA_BUYUME_SURESI = 25            # filizin tam boya ulaşma süresi
YONCA_FILIZ_BOY = 0.25              # yeni çıkan filizin boyu (tam boy = 1)
YONCA_ADIM_ARALIK = 15              # yonca kaç adımda bir güncellenir
YONCA_HUCRE = 40                    # bir hücrede en çok bir yonca olur
YONCA_KIYI_PAYI = 25                # suya en az uzaklık

# --- Genler --------------------------------------------------------------
# Boyut, hız, görme, metabolizma ve üreme eşiği orandır: 1.0 = türün başlangıç değeri.
# Renk geni 0-360 arası renk tonudur.
GEN_ADLARI = ("boyut", "hiz", "gorme", "metabolizma", "ureme_esigi", "renk")
OTCUL_GENLER = (1.0, 1.0, 1.0, 1.0, 1.0, 207.0)
ETCIL_GENLER = (1.0, 1.0, 1.0, 1.0, 1.0, 354.0)
TEST_GEN_ARALIK = (0.5, 2.0)        # test tuşu genleri bu aralığa dağıtır
TEST_RENK_YAYILIM = 50              # test tuşunda renk tonunun oynaması (±)

# --- Canlılar (sıra: otçul, etçil) ---------------------------------------
YARICAP = (18.0, 24.0)              # boyut geni 1 iken ortalama gövde yarıçapı
YURUME_HIZI = (40.0, 40.0)          # hız geni 1 iken birim/saniye
KOSMA_HIZI = (90.0, 105.0)          # kaçarken ve kovalarken
GORUS_MESAFESI = (220.0, 220.0)     # görme geni 1 iken
GORUS_ACISI = (100, 70)             # görüş konisinin toplam açısı (otçulun gözleri yanda)

DONUS_SONUM = 1.2                   # dönüş hızının sakinleşmesi (1/sn)
DONUS_OYNAMA = 1.1                  # rastgele dönüşün gücü (radyan/sn)
DONUS_EN_COK = 2.6                  # en hızlı dönüş (radyan/sn)
TEMPO_SONUM = 0.5                   # yürüyüş temposunun ortalamaya dönüşü
TEMPO_OYNAMA = 0.25
TEMPO_ARALIK = (0.35, 1.0)          # yürüme hızının oranı
TEMPO_ORTALAMA = 0.75
KIYI_BAKIS_SURESI = 1.0             # kaç saniye ilerideki suyu fark eder
KIYI_KACINMA = 40                   # suya bu kadar yaklaşınca dönmeye başlar
KIYI_PAYI = 0.9                     # suya en çok yarıçapının bu katı kadar yaklaşır
DOGUM_KIYI_PAYI = 60                # başlangıçta suya en az uzaklık
ADIM_BOYU = 2.6                     # bir esneme döngüsünde alınan yol (yarıçap katı)

HIZLANMA = 5.0                      # hızın hedef hıza yaklaşması (1/sn)
HEDEFE_DONUS = 6.0                  # hedefe dönme isteği (açı farkı başına radyan/sn)
HEDEF_DONUS_EN_COK = 4.5            # hedefe dönerken en hızlı dönüş (radyan/sn)
ARAMA_OYNAMA = 0.12                 # bir şey ararken daha düz yürür (rastgele dönüş çarpanı)
HEDEF_KIYI_KACINMA = 8              # hedefe giderken suya daha çok yaklaşabilir

CARPISMA_PAYI = 1.0                 # gövde yarıçapının çarpışan kısmı
SIKISMA_SURESI = 0.5                # bu kadar süre ilerleyemeyen canlı geri çekilir
CEKILME_SURESI = 1.2
AGAC_BAKIS = 55                     # bu kadar ilerideki ağacın çevresinden dolanır

# --- Ağaçlar (geçilmez) --------------------------------------------------
AGAC_YOGUNLUK = 50                  # 1 milyon birim kareye ağaç
AGAC_YARICAP = (25, 35)
AGAC_ARALIK = 112                   # iki ağacın merkezleri arası en az
AGAC_KIYI_PAYI = 60                 # suyla ağaç arasında geçecek yer kalsın
AGAC_HUCRE = 160                    # ağaç aramada kullanılan hücre

# --- İhtiyaçlar ----------------------------------------------------------
# Kütle = boyut karesi. Enerji deposu, can, ısırık ve et kütleyle orantılıdır.
KARAR_ARALIK = 3                    # her canlı kaç adımda bir çevresine bakıp karar verir
ENERJI_DEPOSU = (100.0, 160.0)
ENERJI_BASLANGIC = (0.6, 1.0)       # başta deponun ne kadarı dolu (rastgele aralık)
BAZAL_HARCAMA = (0.22, 0.30)        # dururken enerji/saniye (metabolizma geniyle artar)
HAREKET_HARCAMA = (0.20, 0.20)      # yürüme hızında enerji/saniye, hızın karesiyle artar
KUTLE_USSU = 0.15                   # harcama kütlenin bu üssüyle artar: iri olan çok yer (büyürse canlılar küçülür)
BOYUT_HIZ = 1.0                     # gerçek hız = hız geni x boy^bu: küçük beden aynı genle yavaştır
GORME_HARCAMA = 0.05                # görme geni 1 iken sürekli enerji/saniye, karesiyle artar
SUSAMA = 1 / 750                    # su deposunun saniyede azalan payı
SU_BASLANGIC = (0.6, 1.0)
ICME_HIZI = 0.25                    # saniyede dolan pay
ICME_PAYI = 12                      # su kıyısına bu kadar yaklaşınca içer
IHTIYAC_BASLA = 0.35                # açlık ya da susuzluk bunu geçince aramaya başlar
IHTIYAC_BITIR = 0.04                # buraya inene dek yer ya da içer
IHTIYAC_SEBAT = 0.12                # başladığı işi bırakıp diğerine geçmesin diye pay

CAN_DEPOSU = 100.0
ACLIK_HASARI = 5.0                  # enerji bitince can/saniye
SUSUZLUK_HASARI = 5.0
TOPARLANMA = 1.0                    # tokken iyileşen can/saniye
OMUR = 1200                         # ortalama ömür
OMUR_OYNAMA = 0.15                  # ömrün kişiden kişiye oynaması (±)
BASLANGIC_YAS = 0.5                 # başta herkes ömrünün en çok bu payı kadar yaşında

# --- Üreme (bölünme) ve mutasyon -------------------------------------------
UREME_ESIGI = (0.75, 0.85)          # eşik geni 1 iken bölünmek için gereken depo doluluğu
UREME_BEDELI = (0.30, 0.55)         # bölünürken harcanan enerji (dolu deponun payı), kalanı paylaşılır
BOLUNME_BEKLEME = (40, 360)         # bölünen iki parça da bu kadar süre yeniden bölünemez
ALAN_YARICAP = (250, 700)           # alan: bu uzaklıkta kendi türünden
ALAN_EN_COK = (20, 4)               # bu kadar ya da daha çok canlı varsa bölünemez (1e9: kapalı)
ALAN_BEKLEME = 180                  # kalabalığa takılan bu kadar saniye sonra yeniden bakar
BOLUNME_SURESI = 1.0                # gövdenin uzayıp ikiye ayrılması
BOLUNME_ARALIK = 0.8                # ayrılan parçaların merkezden uzaklığı (yarıçap katı)
BOLUNME_BOYUN = 1.1                 # çizimde ayrılan parçaların arasındaki boynun kalınlığı
BOLUNME_KARE = 24                   # animasyondaki ayrı görüntü sayısı
BOLUNME_EN_COK_PIKSEL = 130         # yakından bakarken hesaplanan en büyük yarı boy
BUYUME_SURESI = 30                  # yarım bedenin tam boya ulaşması (metabolizma geniyle kısalır)
MUTASYON = 0.08                     # oran genlerinin yavruda oynaması (standart sapma)
RENK_MUTASYON = 4.0                 # renk tonunun oynaması (derece)

# --- Beyin (NEAT) -------------------------------------------------------
BEYIN = True                        # False: herkes sabit kurallarla davranır (karşılaştırma için)
BEYIN_AGIRLIK_ORANI = 0.5           # yavruda oynayan bağların payı
BEYIN_AGIRLIK_MUTASYON = 0.10       # oynayan ağırlığın değişmesi (standart sapma)
BEYIN_BAG_EKLE = 0.06               # yavruda yeni bir bağ çıkma olasılığı
BEYIN_BAG_SIL = 0.03                # bir bağın kaybolma olasılığı
BEYIN_DUGUM_EKLE = 0.02             # bir bağın ortasında yeni düğüm çıkma olasılığı
BEYIN_YENI_BAG = 0.4                # yeni bağın ağırlığı (standart sapma)
BEYIN_HARCAMA = 0.001               # her bağ ve gizli düğüm için sürekli enerji/saniye
BEYIN_EN_COK_BAG = 32
BEYIN_EN_COK_DUGUM = 8              # gizli düğüm

# --- Tür tespiti (yalnızca ölçüm) ----------------------------------------
TUR_OLCUM_ARALIK = 900              # kaç adımda bir ölçülür
TUR_GEN_FARKI = 0.30                # iki tür arasında en az bu kadar gen farkı (oran, bütün genler birlikte)
TUR_AYRIM = 5.0                     # aradaki boşluk, grupların kendi içindeki yayılımın en az bu katı
TUR_SUREK_NESIL = 5                 # ayrılık bu kadar nesil sürerse yeni tür sayılır
TUR_EN_AZ = 10                      # yeni türün en az üyesi
TUR_EN_AZ_PAY = 0.03                # ve ayrıldığı türün en az bu payı
TUR_BIRLESME = 0.5                  # fark, gereken farkın bu katına inerse iki tür yeniden bir sayılır

# --- 100 ada deneyi -----------------------------------------------------
DENEY_ADA = 100                     # her çeşitten (bölgeli, bölgesiz) ada sayısı
DENEY_DAKIKA = 60                   # her adanın simülasyon süresi
DENEY_ILK_SEED = 1001

# --- Beslenme, avlanma, et -----------------------------------------------
YONCA_ENERJISI = 22.0               # tam boy yoncanın enerjisi
YONCA_YEME_HIZI = 1.0               # saniyede yenen boy
YEME_PAYI = 8                       # ağzının yetiştiği ek uzaklık
KACIS_SURESI = 3.0                  # avcı gözden kaybolunca bu kadar daha kaçar
ISIRIK = 40.0                       # bir ısırığın hasarı (avcının kütlesiyle artar)
ISIRIK_ARALIK = 0.5
ISIRIK_MESAFE = 1.2                 # yarıçaplar toplamının katı
HEDEF_SEBAT = 0.7                   # peşindeki avın maliyeti bu çarpanla düşük sayılır
KOVALAMA_FARK = 0.2                 # av yavaş değilse varsayılan hız farkı (avcı hızına oran)
SINDIRIM = 1.5                      # midedeki etten saniyede kazanılan enerji
SINDIRIM_TEMPO = 0.5                # sindirirken ağır yürür
ET_YEME_HIZI = 25.0                 # enerji/saniye
ET_KUTLE_ENERJI = 25.0              # ölenin kütlesinden gelen et enerjisi
ET_DEPO_PAYI = 0.7                  # ölürken kalan enerjinin ete geçen payı
ET_CURUME_SURESI = 30
ET_YARICAP = 8.0                    # 80 enerjilik etin yarıçapı
GUBRE_YARICAP = 90                  # çürüyen etin yoncayı beslediği alan
GUBRE_GUCU = 0.05                   # çürüyen 1 enerjinin kattığı büyüme hızı
GUBRE_EN_COK = 4.0                  # büyüme en çok 1 + bu kadar kat hızlanır
GUBRE_SONUM = 60                    # gübrenin etkisini yitirme süresi
GUBRE_TOHUM = 0.02                  # gübreli boş hücrede saniyelik ek çıkma olasılığı

# --- Geçmiş (grafikler için) ----------------------------------------------
GECMIS_ARALIK = 30                  # kaç adımda bir kayıt alınır
GECMIS_EN_COK = 600                 # kayıt bunu geçince yarısı atılır, aralık iki katına çıkar

IZGARA_HUCRE = 200                  # uzamsal ızgara hücresi

# --- Pencere, kamera, zaman ----------------------------------------------
# Tam ekranda ekranın kendi çözünürlüğü kullanılır (tasarım 1920x1200'e göre).
PENCERE_BOYUTU = (1536, 960)        # F11 ile geçilen küçük pencere
PANEL_EN = 440
HEDEF_FPS = 60
HIZLAR = (1, 5, 20)
EN_AZ_CIZIM_FPS = 20                # hızlı modda ekran en az bu sıklıkla çizilir
SIM_BUTCE_1X = 0.012                # 1x'te bir karede simülasyona en çok süre
HIZ_OLCUM_SURESI = 1.0              # gerçek hız ve FPS ölçüm aralığı
HIZ_YETISME_PAYI = 0.95             # bunun altında "yetişemiyor" yazılır

ZOOM_BASLANGIC = 1.0
ZOOM_EN_COK = 4.0
ZOOM_ADIM = 1.2                     # tekerleğin bir tıkı
ZOOM_YUMUSAKLIK = 14                # büyük = daha çabuk
TAKIP_YUMUSAKLIK = 8
SURUKLEME_ESIGI = 6                 # bundan az kayma tıklama sayılır (piksel)
SECIM_PAYI = 8                      # fareyle seçmede hoşgörü (piksel)

MINI_EN = 300
MINI_KENAR = 20                     # köşeden uzaklık

# --- Görünüş -------------------------------------------------------------
GOVDE_ORAN = (1.25, 1.32)           # gövdenin boy/en oranı (hız geni 1 iken)
HIZ_INCELTME = 0.8                  # hız geninin gövdeyi uzatma gücü
GOZ_BUYUTME = 0.75                  # görme geninin gözü büyütme gücü
GOZ_YARICAP = (0.29, 0.31)          # gövde yarıçapına oranı
GOZ_ILERI = (0.42, 0.60)            # gözün gövdede öne konumu (yarı boya oran)
GOZ_YANA = (0.82, 0.34)             # gözün yana konumu (yarı ene oran)
GOZ_BEBEGI = 0.50                   # göz bebeğinin göze oranı
GOZ_BEBEGI_KAYMA = 0.42             # bakış yönüne kayması
BAKIS_DONUSE = 0.35                 # göz bebeği dönülen yöne ne kadar önden bakar
DIS_BOY = 0.28                      # etçilin dişleri (yarı boya oran)
ESNEME = 0.075                      # yürürken uzayıp kısalma
GOLGE_KAYMA = (0.10, 0.15)          # gölgenin kayması (yarıçapa oran)
GOLGE_KOYULUK = 75                  # 0-255
GOVDE_DOYGUNLUK = (0.70, 0.68)      # gövde renginin doygunluğu
GOVDE_PARLAKLIK = (0.86, 0.87)
YONCA_YARICAP = 11

SADE_CIZIM_SINIRI = 7.0             # gövde yarıçapı bundan küçükse (piksel) sade çizim
SADE_YON = 24                       # sade çizimde yön sayısı
AYRINTI_YON = 72                    # ayrıntılı çizimde yön sayısı
BOYUT_KADEME = 0.04                 # resim boyutları bu oranda kademelenir (gözle fark edilmez)
KABA_BOYUT_KADEME = 0.10            # zoom sürerken ve çok hızlı modda daha kaba kademe
KABA_YON = 36                       # aynı anlarda yön sayısı
KABA_CIZIM_HIZI = 20                # bu hızdan itibaren kaba kademe kullanılır
ESNEME_KADEME = (2, 5)              # bir yöndeki esneme kademesi: normal ve iri çizimde
IRI_CIZIM_SINIRI = 40               # gövde yarıçapı bundan büyükse (piksel) iri çizim
RENK_KADEME = 36                    # renk tonu kademesi
RESIM_BUTCESI = 150                 # bir karede en çok üretilecek yeni resim
RESIM_BELLEK_PIKSEL = 12_000_000    # saklanan resimlerin toplam pikseli (yarısı)

SOLMA_BASLA = 0.5                   # açlık bunu geçince renk solmaya başlar
SOLMA_KADEME = 4
SOLUK_RENK = (138, 152, 166)
KORKU_GOZ = 1.4                     # korkunca gözlerin büyümesi

# Renkler (referans görsellerden)
RENK_ORMAN = (44, 76, 57)
RENK_COL = (175, 150, 98)
RENK_CAYIR = (78, 110, 71)
RENK_DERIN = (23, 48, 63)
RENK_SIG = (42, 92, 111)
RENK_KUM = (194, 172, 121)
RENK_AGAC_ACIK = (60, 108, 76)
RENK_AGAC_KOYU = (33, 64, 45)
ZEMIN_LEKE = ((150, 0.075), (60, 0.05), (9, 0.012))   # (dalga boyu, parlaklık payı)
KUMSAL_EN = 55
SIG_DENIZ_EN = 430
GOL_KUM_EN = 5
GOL_SIG_EN = 60

RENK_PANEL = (27, 34, 43)
RENK_KART = (36, 44, 55)
RENK_SINIR = (255, 236, 150)        # kapalı bölge sınırının çizgisi
RENK_SINIR_KENAR = (128, 122, 82)   # çizginin iki yanındaki hafif parıltı
RENK_MINI_KENAR = (154, 169, 176)
RENK_YAZI = (236, 240, 244)
RENK_YAZI_SOLUK = (150, 160, 171)
RENK_DUGME = (44, 54, 66)
RENK_OTCUL = (63, 143, 210)
RENK_ETCIL = (217, 81, 95)
RENK_YONCA = (53, 196, 138)
RENK_YONCA_KOYU = (22, 98, 66)
RENK_ET = (240, 150, 60)
RENK_ET_ACIK = (255, 226, 160)
RENK_SU = (76, 172, 228)
RENK_HIZ = (200, 212, 218)
EN_COK_NOT = 4                      # panelde görünen son olay sayısı
GRAFIK_YENILEME = 0.5               # grafikler en çok bu kadar saniyede bir yenilenir
KART_GEN_FARKI = 0.5                # inceleme kartında çubuğu dolduran fark (oran)
RENK_NIYET = (125, 220, 170)
RENK_SISTEM = (171, 139, 226)
RENK_UYARI = (232, 163, 61)
RENK_NOKTA_OTCUL = (150, 205, 245)
RENK_NOKTA_ETCIL = (255, 105, 115)
YAZI_TIPLERI = "verdana,tahoma,segoeui"

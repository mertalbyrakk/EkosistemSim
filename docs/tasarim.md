# Ekosistem Simülasyonu — Tasarım Dokümanı

Dec 25, 2026 · @Mert

## Genel bakış

Simülasyon tek bir soruyu sınar: **birbirinin aynısı canlılarla başlayan bir adada, zamanla farklı türler doğar mı?** Başta bütün otçullar birbirine, bütün etçiller birbirine benzer. Farkları mutasyon ve bölgelerin baskısı yaratır.

- **Canlılar:** yonca, otçul, etçil.
- **Evrilen:** önce beden genleri. Sonra NEAT ile beyin de evrilir. Karşılaştırma için beyin kapatılıp sabit kurallara dönülebilir.
- **Göç yok:** adaya dışarıdan canlı gelmez, biten tür geri dönmez.
- **Görünüm:** 2D kuşbakışı, iri gözlü oval canlılar.
- **Temel ilke:** kurallar yalnızca dünyanın nasıl işlediğini belirler (enerji, görüş, hareket). Hangi tipin ortaya çıkacağını belirlemez ya da yasaklamaz.

## Dünya

Ada üç kara bölgesinden ve sudan oluşur. Her bölge farklı bir canlıyı ödüllendirir, türleri ayrıştıracak baskı buradan gelir.

**Boyut:** dünya 8000 × 6400 birimdir (taslak), 1x yakınlıkta ekrana yaklaşık 29’da biri sığar. Ada üç eşit parçaya bölünür: orman, çayır ve çöl. Üçü adanın ortasında buluşur, her bölgede en az iki göl vardır. Bölgeler büyük olduğu için içlerindeki gruplar az karışır, bu da türleşme şansını artırır. Köşedeki mini harita bütün adayı ve canlıları gösterir, tıklanınca kamera oraya gider.

| Bölge | Yonca | Görüş | Beklenen etki (tahmin) |
| --- | --- | --- | --- |
| Orman | Çok | Kısa | Saklanmak kolay, uzağı görmenin faydası az |
| Çayır | Orta | Açık | Hız ve uzağı görmek öne çıkar |
| Çöl | Az | Açık | Küçük ve tutumlu bedenler dayanır |
| Su | Yok | Açık | Canlılar kıyısında su içer, içine giremez |

Yonca sınırlı hızda büyür ve bölgenin taşıyabileceği miktarı geçmez. Otçul çoğalınca yiyecek azalır, bu da nüfusu kendiliğinden frenler.

### Bölge kuralları

Kurallar otçul ve etçilde aynıdır, bölge sınırında yumuşak geçer. Hangi canlının çıkacağını yazmaz, yalnızca ortamı zorlaştırır.

- **Çöl sıcağı:** çölde hareket 1,5 kat enerji yakar (aşağıdaki ilk ölçümde iki kattı). Susama da hızlanır, iri beden daha çabuk susar.
- **Uzun ot (şimdilik kapalı):** çayırda duran ya da yavaş giden canlı uzaktan fark edilmez, koşan görünür. Sonucu belirsiz kaldığı için config dosyasında kapalı durur (`CAYIR_OT`).
- **Çalılık (elendi):** ormanda herkesi yavaşlatıyordu. Güçlü hali ormandaki otçulu 5.000’in üstüne çıkardı, hafif hali belirgin bir yarar göstermedi.

Ölçüm (27 Aralık 2026, aynı 5 ada, 2 simülasyon saati; bir tür bitince ada durur):

| | Eski | Çöl + başlangıç | + hafif çalılık | + uzun ot |
| --- | --- | --- | --- | --- |
| Geçiş açık: iki tür de yaşayan ada | 5 | 5 | 4 | 4 |
| Geçiş kapalı: iki tür de yaşayan ada | 3 | 2 | 3 | 3 |
| Geçiş kapalı: sonunda çölde otçul olan ada | 0 | 4 | 5 | 5 |
| Geçiş kapalı: sonunda çölde etçil olan ada | 0 | 0 | 1 | 0 |
| Geçiş kapalı: sonunda çayırda etçil olan ada | 0 | 0 | 1 | 2 |

Beş ada azdır, bir iki adalık fark şans olabilir. Geçiş açıkken çöldekilerin genleri 2 saatte diğer bölgelerden ayrılmadı.

Alan kuralı (Üreme bölümünde) ve 1,5 kat sıcak eklendikten sonra, 10 ada, 2 simülasyon saati sonunda:

| | Açık | Kapalı |
| --- | --- | --- |
| İki tür de yaşayan ada | 10 | 10 |
| Ormanda otçul / etçil olan ada | 10 / 10 | 10 / 10 |
| Çayırda otçul / etçil olan ada | 10 / 10 | 9 / 9 |
| Çölde otçul / etçil olan ada | 10 / 10 | 9 / 3 |

Geçiş kapalıyken çöl etçili çoğu adada biter. Çöl otçulunun ortalama boyut geni, karşılaştırılabilen 8 adanın hepsinde çayırdakinden küçüktü (ortalama 0,85’e 1,24). İki saatten sonrası bu ayarlarla ölçülmedi.

### Bölge geçişi

Bölgeler arasındaki geçiş oyun sırasında açılıp kapatılabilir (paneldeki düğme ya da S tuşu). Başlangıç hali config dosyasındadır.

- **Açık:** canlılar bölgeler arasında serbestçe dolaşır.
- **Kapalı:** sınır su gibi davranır, kimse geçemez. Sınırın ötesindeki yonca, et, av ve avcı hedef alınmaz, avcıdan da kaçılmaz. Ortadaki gölden her bölge kendi kıyısından içer.
- **Kapatılınca** herkes o an bulunduğu bölgede kalır, yavrular da ebeveyninin bölgesinde doğar. Sınırlar haritada ve mini haritada ince parlak çizgiyle görünür.
- Bu yalnızca bir engeldir: kural iki türde aynıdır, kimseyi beslemez, korumaz ya da taşımaz.

Ölçüm (27 Aralık 2026, bölge kuralları eklenmeden önce; aynı 10 ada, 5 simülasyon saati):

| | Açık | Kapalı |
| --- | --- | --- |
| Sonunda iki tür de yaşayan ada | 7 | 5 |
| Bir bölgede etçilin bitmesi / geri dönmesi | 335 / 325 kez | 23 / 0 kez |
| Etçilin geri dönme süresi | ortanca 20 saniye, en uzun 5 dakika | dönmedi |

Açıkken biten bölgeye komşudan yeni canlı gelir. Kapalıyken çöl ve çayır boşaldı, 5 saati dolduran adalarda yaşam yalnızca ormanda sürdü.

## Genler ve bedelleri

Her üstünlüğün bir bedeli vardır. Bedel olmazsa evrim bütün değerleri sonuna kadar yükseltir ve herkes aynılaşır.

| Gen | Kazancı | Bedeli | Bedende görünüşü |
| --- | --- | --- | --- |
| Boyut | Güçlüdür, çok enerji depolar, aynı hız geniyle daha hızlıdır | Çok yer, bölünmek için daha çok enerji biriktirir | Gövdenin büyüklüğü |
| Hız | Kaçar ya da yakalar | Hareket ederken çok enerji yakar | Hızlı olan ince uzun, yavaş olan tombul |
| Görme mesafesi | Yiyeceği ve tehlikeyi erken fark eder | Sürekli enerji yakar | Gözlerin büyüklüğü |
| Metabolizma | Düşükse açlığa dayanır | Düşükse geç büyür, yavaş toparlanır | Yok, inceleme kartında yazar |
| Üreme eşiği | Düşükse sık bölünür | Düşükse iki parça da az enerjiyle kalır | Yok, inceleme kartında yazar |
| Renk | Yok, yalnızca akrabalığı gösterir | Yok | Gövde rengi |

Gerçek hız, hız geni ile bedenin boyundan birlikte çıkar: küçük beden aynı genle daha yavaş kalır. Yeni bölünen canlı da büyüyene kadar biraz yavaştır. Formül otçul ve etçilde aynıdır.

İri beden toplamda daha çok enerji yakar, ama küçük beden birim başına çok daha fazla yakar: yarı boydaki canlının kütlesi dörtte birdir, yine de normal boydakinin yaklaşık %80’i kadar harcar. Böylece küçülmek ucuz bir kaçış yolu olmaz. Bu formül de otçul ve etçilde aynıdır.

Her canlının ayrıca açlığı, susuzluğu, yaşı ve canı vardır. Bunlar gen değildir, yavruya geçmez.

## Davranış ve avlanma

Canlı her an en acil ihtiyacına göre davranır ve yalnızca görebildiği şeylere tepki verir.

Aşağıdaki iki madde başlangıç davranışıdır, beyin evrildikçe değişebilir.

- **Otçul:** avcı görürse kaçar. Tehlike yoksa susuzluk ve açlıktan hangisi acilse ona yönelir.
- **Etçil:** acıkınca görebildiği av ve etler arasından en az enerjiyle ulaşacağına yönelir. Tokken avlanmaz, yediğini sindirmesi zaman alır.

### Beyin

Her canlının küçük bir sinir ağı vardır ve bu ağ NEAT gibi evrilir: hem ağırlıkları hem yapısı değişir.

- **Girdiler:** açlık, susuzluk, midesi, gördüğü besinin, suyun ve karşı türün yakınlığı, o an yiyip içtiği.
- **Çıktılar:** ye, iç, kaç, gez istekleri ve ne kadar hızlı gideceği. En güçlü istek yapılır.
- **Başlangıç:** herkes sabit kurallar gibi davranan aynı basit beyinle doğar.
- **Mutasyon:** bölünürken yavruda ağırlıklar oynar, yeni bağ ya da ara düğüm çıkabilir, bağ silinebilir. Üreme eşeysiz olduğu için NEAT’in çaprazlaması yoktur.
- **Bedel:** her bağ ve ara düğüm sürekli biraz enerji yakar.
- **Sınırlar:** canlı görmediğine yönelemez, tok etçil avlanmaz. Bunları beyin değiştiremez.

### Et

Avcı otçulu öldürünce doymaz: ölen otçulun yerinde et belirir ve avcı gidip onu yer.

- **Miktar:** etin enerjisi avın boyutuna bağlıdır. İri av daha büyük et bırakır.
- **Paylaşım:** eti gören her aç etçil gelip yiyebilir. Leşçilik için özel gen ya da kural yoktur, mevcut genlerle kendiliğinden ortaya çıkarsa çıkar.
- **Çürüme:** yenmeyen et zamanla küçülür ve kaybolur, yerinde yonca daha hızlı büyür.
- **Diğer ölümler:** açlıktan, susuzluktan ya da yaşlılıktan ölen canlı da et bırakır. Etin miktarı ölürken kalan enerjisine de bağlıdır, bu yüzden açlıktan ölen az et bırakır.

## Üreme ve türleşme

Üreme eşeysizdir: enerjisi üreme eşiğini geçen canlı ikiye bölünür. Eş aramaz, tek başına çoğalır. Bu hem otçul hem etçil için geçerlidir.

- **Paylaşım:** bölünmenin bir enerji bedeli vardır. Bedel düşüldükten sonra kalan enerji, beden ve can iki parça arasında yarı yarıya paylaşılır. Yoktan enerji oluşmaz: bedel, iki yarının yeniden büyürken kazanacağı bedeni de karşılar.
- **Kalıtım:** parçalardan biri ebeveyndir ve genleri değişmez. Diğeri yavrudur, ebeveynin genlerini küçük rastgele mutasyonlarla alır. Renk de aynı şekilde hafifçe kayar.
- **Bekleme:** bölünen iki parça da kısa bir süre yeniden bölünemez. Yarım kalan beden büyümesini tamamlamadan da bölünmez.
- **Alan:** çevresinde kendi türünden çok canlı olan bölünemez, 3 dakika sonra yeniden bakar. Kural iki türde aynıdır, uzaklık ve sayı türe göre değişir: otçulda 250 birimde 20, etçilde 700 birimde 4 canlı (taslak). Avcının çoğalıp avını tüketmesini önler. Kapalı sınırın ötesindekiler sayılmaz.
- **Etçil daha pahalı ürer:** eşiği ve bedeli daha yüksektir. Beklemesi de çok daha uzundur (otçulda 40, etçilde 360 saniye), böylece sayısı avın önüne geçmez.
- **Yeni tür:** canlılar üremeye göre değil, gen benzerliğine göre gruplanır. Bir grubun genleri diğerinden belirgin ayrılır ve bu fark nesillerce sürerse yeni tür sayılır. Ölçüt: genler toplamda en az %30 farklı, iki grubun arası kendi içlerindeki yayılımın en az 5 katı ve ayrılık 5 nesil sürmüş olmalı. Renk hesaba katılmaz. Bu yalnızca ölçümdür, canlıları etkilemez.

### Yok oluş

Bir tür biterse simülasyon durmaz. Ekrana “Etçiller 84. nesilde yok oldu” gibi bir kayıt düşer, kalanlar yaşamaya devam eder. Otçullar biterse etçiller de aç kalır.

Erken çöküşü dışarıdan canlı ekleyerek değil, kurallarla zorlaştırırız: ormanda saklanma, tok avcının avlanmaması, etçilin pahalı üremesi ve yoncanın sınırlı büyümesi.

## Görünüm ve inceleme

Evrim grafiğe bakmadan da görülmelidir, bu yüzden genler doğrudan bedene yansır.

- **Otçul:** gözleri yanlarda.
- **Etçil:** gözleri önde ve birbirine yakın, iki küçük dişi var.
- **Göz bebekleri** canlının baktığı şeye döner: yonca, et, av ya da avcı.
- **Durum:** acıkınca rengi solar, korkunca gözleri büyür, yavru küçük doğup büyür.
- **Bölünme:** gövde uzar, ortadan incelir ve ikiye ayrılır.
- **Et:** öldürülen avın yerinde beliren küçük, parlak bir top. Yendikçe küçülür.

### Canlı inceleme

- **Üstüne gelince:** görüş alanı koni olarak çizilir, baktığı hedefe ince bir çizgi gider. Küçük kutuda açlık, susuzluk, hız ve niyeti yazar (“yonca arıyor”, “avcıdan kaçıyor”, “ete gidiyor”).
- **Tıklayınca:** kamera onu takip eder. Kartta yaşı, nesli, yavru sayısı, ebeveyni ve genlerinin kendi türünün ortalamasına göre durumu yazar.
- **Etçil kartında:** enerjisinin yüzde kaçının kendi avından, yüzde kaçının bulduğu etten geldiği de yazar. Bu yalnızca ölçümdür, davranışı etkilemez.

### Grafikler

Yan panelde renkli çerçeveli kartlar canlı güncellenir:

- Otçul, etçil, yonca ve et miktarı
- Gen ortalamaları: hız, görme, boyut
- Tür sayısı ve “yeni tür doğdu” bildirimi

Ayrıntılar sekmesinde her bölgenin otçul ve etçil sayısı ile gen ortalamaları ayrı ayrı yazar.

**Zaman kontrolü:** duraklat, 1x, 5x ve 20x. 100 ada deneyi çizimsiz koşar.

## Deney: 100 ada

Tek adada çıkan sonuç şans olabilir. Aynı ayarlarla, farklı rastgele başlangıçlarla 100 ada çizimsiz koşturulur ve şunlar sayılır:

- Kaç adada otçul ve etçil birlikte hayatta kaldı?
- Kaç adada yeni tür doğdu, kaçıncı nesilde?
- Her bölgede hangi genler öne çıktı?

Karşılaştırma için bölgesiz, her yeri aynı bir ada da 100 kez koşturulur. Türler yalnızca bölgeli adada doğuyorsa sebep bölgelerdir.

## Aşamalar

1. Ada, bölgeler, yonca ve gezinen canlılar
2. Açlık, susuzluk, avlanma, et ve ölüm
3. Genler, üreme ve mutasyon
4. İnceleme kartı ve grafikler
5. Nüfus dengesini ayarlama
6. Tür tespiti ve 100 ada deneyi
7. NEAT ile evrilen beyin

## Teknik kararlar

- **Dil:** Python ve pygame-ce.
- **Yapı:** simülasyon çekirdeği çizimden ayrıdır, 100 ada deneyi çizimsiz ve paralel koşar.
- **Ayarlar:** bütün sayılar config dosyasında durur.
- **Başlangıç (taslak):** 1000 otçul, 100 etçil. Bölgelere yoncanın bolluğuna göre dağılırlar, çöl baştan seyrektir. Et, 1x hızda 30 saniyede çürür. Bu değerler 5. aşamada denenerek ayarlanır.

## Açık sorular

- [x] İki grubu ayrı tür saymak için genleri ne kadar farklı olmalı? İlk ölçüt “Üreme ve türleşme” bölümünde, sayıları config dosyasında.

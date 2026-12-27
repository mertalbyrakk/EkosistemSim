# Ada Evrim Simülasyonu

Birbirinin aynısı canlılarla başlayan bir adada evrimi canlı izlediğin ekosistem simülasyonu.

![Simülasyondan kısa bir kesit](docs/media/simulasyon.gif)

**Adanın tamamı:** solda orman, sağda çöl, altta çayır.

![Adanın tamamı](docs/media/ada.png)

**Canlı inceleme kartı:** tıkladığın canlının durumu, genleri ve beyni.

![Canlı inceleme kartı](docs/media/inceleme_karti.png)

**Grafikler:** nüfus ve gen ortalamaları zamanla nasıl değişti.

<img src="docs/media/grafikler.png" alt="Nüfus ve gen grafikleri" width="440">

## Nasıl çalışıyor

Ada 1000 otçul ve 100 etçille açılır. Başta bütün otçulların genleri aynıdır, bütün etçillerin de. Sonradan çıkan her fark mutasyondan gelir.

**Puan veren bir fitness fonksiyonu yok.** Program hiçbir canlıya "iyi" ya da "kötü" demez, en iyileri seçip çoğaltmaz. Seçilimi ortam yapar: yiyecek ve su bulan, avcıdan kaçan ya da avını yakalayan canlı yaşar ve bölünür, diğerleri ölür. Hangi canlının öne çıkacağını söyleyen bir kural da yoktur.

### Genler ve bedelleri

Her üstünlüğün bir bedeli vardır.

| Gen | Kazancı | Bedeli | Bedende görünüşü |
| --- | --- | --- | --- |
| Boyut | Daha güçlü, daha çok enerji depolar | Çok yer, bölünmek için çok enerji ister | Gövdenin büyüklüğü |
| Hız | Kaçar ya da yakalar | Hareket ederken çok enerji yakar | Hızlı olan ince uzun, yavaş olan tombul |
| Görme | Yiyeceği ve tehlikeyi erken fark eder | Sürekli enerji yakar | Gözlerin büyüklüğü |
| Metabolizma | Düşükse açlığa dayanır | Düşükse geç büyür, yavaş toparlanır | Kartta yazar |
| Üreme eşiği | Düşükse sık bölünür | Düşükse iki parça da az enerjiyle kalır | Kartta yazar |
| Renk | Yok, akrabalığı gösterir | Yok | Gövde rengi |

Her canlının kararlarını küçük bir sinir ağı verir. Bu ağ da NEAT'e benzer biçimde evrilir: bağların ağırlığı değişir, yeni bağ ve ara düğüm çıkabilir.

### Bölünerek üreme ve mutasyon

Yeterince enerji biriktiren canlı ikiye bölünür, eş aramaz. Bir parça ebeveyndir ve genleri değişmez. Diğeri yavrudur, genleri küçük rastgele mutasyonlarla alır. Bölünmenin enerji bedeli vardır, kalan enerji iki parçaya paylaşılır. Çevresinde kendi türünden çok canlı olan bölünemez.

### Üç bölge

| Bölge | Yonca | Farkı |
| --- | --- | --- |
| Orman | Çok | Görüş mesafesi yarıya iner, ağaçların içinden geçilmez |
| Çayır | Orta | Görüş açık |
| Çöl | Az | Hareket 1,5 kat enerji yakar, iri beden daha çabuk susar |

Canlılar göllerin ve denizin kıyısında su içer, suya giremez.

### Avlanma ve et

Etçil avını öldürünce hemen doymaz. Ölen canlının yerinde et kalır ve gören her aç etçil gelip yiyebilir. İri av daha çok et bırakır. Açlıktan, susuzluktan ya da yaşlılıktan ölenler de et bırakır. Yenmeyen et çürür ve çevresindeki yoncayı besler.

### Bölge geçişi düğmesi

Paneldeki düğme ya da **S** tuşu bölgeler arasındaki geçişi açıp kapatır. Kapatınca herkes o an bulunduğu bölgede kalır ve sınır su gibi geçilmez olur. Böylece üç bölgenin birbirinden kopuk evrimini izleyebilirsin.

## Sonuçlar

SONUCLAR

## Kurulum

Python 3.15 ile, Windows 11'de denendi. Başka sistemlerde denenmedi.

```powershell
git clone https://github.com/KULLANICI/ada-evrim-simulasyonu.git
cd ada-evrim-simulasyonu
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

İlk açılış uzun sürebilir, çünkü Numba hesaplama kodunu o sırada derler. Sonraki açılışlar daha hızlıdır.

| Seçenek | Ne yapar |
| --- | --- |
| `--seed 42` | Hep aynı adayı açar. Yazılmazsa her açılışta yeni ada gelir. |
| `--pencere` | Tam ekran yerine pencerede açar |
| `--otcul 500` | Başlangıçtaki otçul sayısı |
| `--etcil 50` | Başlangıçtaki etçil sayısı |

Bütün ayarlar [config.py](config.py) dosyasındadır. Testleri çalıştırmak için:

```powershell
.venv\Scripts\python.exe -m pytest
```

## Kontroller

| Tuş | Ne yapar |
| --- | --- |
| Boşluk | Duraklat / devam et |
| 1, 2, 3 | Hız: 1x, 5x, 20x |
| Tekerlek | Yakınlaş / uzaklaş, Ayrıntılar sekmesinde paneli kaydır |
| Sürükle | Haritayı kaydır |
| Fareyi üstüne getir | Canlının görüş alanını, hedefini ve durumunu gör |
| Tıkla | Canlıyı incele ve takip et |
| Mini haritaya tıkla | Kamerayı oraya götür |
| Esc | Takibi bırak |
| Tab | Grafikler / Ayrıntılar sekmesi |
| S | Bölge geçişini aç / kapat |
| F11 | Tam ekran / pencere |
| G | Deneme: genleri rastgele dağıt |
| B | Deneme: başlangıç genlerine dön |

G ve B doğal evrimi bozar, yalnızca deneme içindir. Programı kapatmak için paneldeki çarpıya bas.

## Çizimsiz mod

`deney.py` çok sayıda adayı pencere açmadan, paralel koşturur ve özet tablo yazar. "Bölgesiz" ada, karşılaştırma için her yeri aynı olan adadır.

```powershell
.venv\Scripts\python.exe deney.py --ada 10 --dakika 30
```

| Seçenek | Ne yapar |
| --- | --- |
| `--ada 10` | Her çeşitten kaç ada koşacağı |
| `--dakika 30` | Her adanın simülasyon süresi |
| `--seed 3001` | İlk adanın seed'i, sonrakiler birer artar |
| `--cesit bolgeli` | Yalnızca bölgeli adalar (`bolgesiz` de yazılabilir) |
| `--is 8` | Aynı anda kaç ada koşacağı |
| `--ozet` | Yeniden koşturmadan eldeki sonuçları özetler |

Sonuçlar `sonuclar/` klasörüne yazılır. Koşu yarıda kesilirse aynı komut kaldığı yerden sürer.

## Proje yapısı

```text
main.py            pencereli oyunu başlatır
deney.py           çizimsiz, çok adalı deney
config.py          bütün ayarlar
sim/               simülasyon, çizimden habersizdir
  dunya.py         ana adım: karar, hareket, yaşam, bölünme
  ada.py           adanın biçimi, bölgeler, göller ve sınır
  canlilar.py      genler, kalıtım ve mutasyon
  davranis.py      görme, hedef seçme ve karar
  beyin.py         evrilen sinir ağı
  hareket.py       yürüme, çarpışma ve engeller
  beden.py         enerji, su, beslenme, avlanma ve ölüm
  yonca.py, et.py  yiyecekler
  turler.py        yeni türleri tespit eder (yalnızca ölçüm)
cizim/             harita, canlılar, panel, grafikler ve kartlar
testler/           pytest testleri
docs/tasarim.md    tasarım dokümanı
docs/referans/     görünüm için hazırlanan çizimler
```

Simülasyon sabit zaman adımıyla ilerler. Aynı seed ve ayarlar aynı sonucu verir.

Kuralların ayrıntısı ve gerekçeleri: [docs/tasarim.md](docs/tasarim.md)

## Lisans

[MIT](LICENSE) © 2026 Mert Albayrak

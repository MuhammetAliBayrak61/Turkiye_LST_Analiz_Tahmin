# Veri kalitesi — 23 Aralık 2026

Yeni veri indirilmedi. Sayılar `results/v10/province-source.csv` ve `data/` dosyalarından yeniden hesaplandı.

## MODIS il ortalamaları

| Yıl | Dönem (46 üzerinden) | Satır | Geçerli LST |
|---|---:|---:|---:|
| 2018 | 46 | 3.726 | 3.621 |
| 2019 | 46 | 3.726 | 3.613 |
| 2020 | 46 | 3.726 | 3.654 |
| 2021 | 46 | 3.726 | 3.663 |
| 2022 | 40 | 3.162 | 3.106 |
| 2023 | 44 | 3.564 | 3.514 |
| 2024 | 46 | 3.726 | 3.679 |
| 2025 | 28 | 2.268 | 2.248 |
| 2026 (25 Kasım'a kadar) | 42 | 3.402 | 3.325 |

- 81 il var, tekrarlı il-dönem yok. Değerler −18,7 ile 51,3 °C arasında.
- 2022'de 6, 2023'te 2, 2025'te 18 dönem arşivde yok. 2025 boşluğu 4 Temmuz–17 Kasım arasıdır.
- 2026'da her ilin 42 kaydı var. Geçerli ölçüm 37 (2 il), 38 (5), 40 (10), 41 (27) ve 42 (37 il).
- Hocanın andığı "41 kayıt, 39 geçerli gözlem" 17 Kasım'a kadar olan önceki veride yalnızca 10 il için doğruydu.
- NASA, Terra'nın yeni veri toplamasının [1 Aralık 2026'da sona erdiğini](https://earthdata.nasa.gov/data/alerts-outages/new-terra-observations-cease-december-1-2026) duyurdu. Arşivdeki son dönem 25 Kasım'da başlıyor.

Kelvin dönüşümü, kalite bitleri ve yıl sonu takvimi `scripts/modis.py`, `scripts/data_quality.py` ve `scripts/forecast.py` içinde uygulanıyor, testleri geçti. Tarihsel ham karoların tamamı yeniden işlenmedi.

## Landsat

| Veri | Tarih | Hücre | Geçerli LST |
|---|---|---:|---:|
| Antalya tek sahne | 29.08.2023 | 400 | 255 |
| Erzurum tek sahne | 27.08.2023 | 400 | 393 |
| İstanbul tek sahne | 03.08.2023 | 400 (kayıtlı) | 389 |
| 49 sahne, üç il | 2018–2025 yaz | 19.600 | 14.644 |

İstanbul'un 389 geçerli hücresi `results/v10/snapshot.json` içinde duruyor ve sayıldı. 400 aday hücrenin ham CSV'si pakette yok, bu yüzden elenen 11 hücre yeniden denetlenemedi.

Landsat ürünü 30 m aralıklıdır, termal sensörün doğal çözünürlüğü 100 m'dir. Analiz hücresi 300 m'dir. Alanlar seçilmiş pilot bölgelerdir, bütün ili temsil etmez.

## Çevresel veriler

| Kaynak | Kullanıldığı yer |
|---|---|
| Sentinel-2 (NDVI, NDBI) | Mekânsal A, B, C, D |
| SRTM rakım ve eğim | 49 sahneli Earth Engine deneyi |
| AWS Terrain Tiles rakım ve eğim | `data/summer.csv` ve önceki A/B deneyleri |
| Dynamic World | Mekânsal C ve D |
| ERA5-Land hava sıcaklığı ve çiy noktası | Mekânsal D. Doğal çözünürlük yaklaşık 11 km |
| MOD09A1 indisleri ve Open-Meteo ERA5-Land | Üç pilot noktadaki çok değişkenli dönem tahmini |

A/B/C/D ortak örneklemi 9.690 satırdır. Eksik değer doldurulmadı. İstanbul'da en sıcak %10'luk hücrelerin %17,32'si ortak örneklemin dışında kaldı.

---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Veri Kalitesi ve Kaynak Doğrulaması — 5 Aralık 2026

## MODIS LST

Bu kopyada il arşivi olarak data/province-modis.csv, güncel aday olarak results/audit-2026-11-29/incoming/province-modis-2026-11-17.csv ve daha eski aday olarak results/revision/incoming/province-modis-2026.csv incelendi.

| Dosya / dönem | Satır | İl | Dönem | Geçerli LST |
|---|---:|---:|---|---:|
| data/province-modis.csv | 27.624 | 81 | 01.01.2018–27.12.2025; 342 benzersiz dönem | 27.098 |
| 17 Kasım 2026 adayı | 30.945 | 81 | 01.01.2018–17.11.2026; 383 benzersiz dönem | 30.343 |
| Bu adayın 2026 alt kümesi | 3.321 | 81 | 41 dönem, 01.01–17.11.2026 | 3.245 |
| Önceki 9 Kasım adayı | 30.864 | 81 | en çok 09.11.2026 | dosyaya göre |

2026 alt kümesinde il-dönem tekrar anahtarı yoktur. Her il için 41 dönem kaydı bulunur; geçerli LST sayıları illere göre değişir: 1 ilde 36, 6 ilde 37, 10 ilde 39, 27 ilde 40 ve 37 ilde 41. Bu nedenle “81 ilin her birinde 41 kaydın 39’u geçerli” ifadesi yanlıştır; 39 gözlem yalnızca 10 il için geçerlidir. Eksik LST boş değer olarak korunmuştur.

2018–2025 arşivinde beklenen yıllık 46 MODIS dönemiyle karşılaştırınca: 2018–2021 ve 2024 yıllarında 46; 2022’de 40; 2023’te 44; 2025’te 28 benzersiz dönem vardır. 2022’de 6, 2023’te 2, 2025’te 18 dönem eksiktir. Özellikle 2025’in 18 boşluğu Seasonal Naive’ın 46 dönemlik geriye başvurularını etkiler. Başka bir yetkili kaynaktan doldurulmadıkça bunlar sentetik olarak tamamlanmamalıdır.

Tek nokta MODIS deneyi data/modis.csv içinde üç konum, 3.171 satır ve 2003–2025 tarihleriyle sınırlıdır; 2026 nokta serisi değildir. Çok değişkenli nokta deneyi data/modis-multi.csv’dedir.

Resmî Earth Engine kataloğunda MOD11A2.061 gündüz LST bandı Kelvin, 0,02 ölçekli ve yaklaşık 1 km/8 gün olarak tanımlanır. QC bitleri ürün dokümanına göre yorumlanmalıdır; MOD11A2 dönem bileşiği kalite bayraklarını kendiliğinden filtrelemez. Bu denetimde CSV özetleri, kalite kuralları ve testler kontrol edildi; 2018’den beri saklanmayan bütün ham MODIS karolarının bağımsız yeniden işlenmesi yapılmadı. Kaynak: [MOD11A2.061 katalog kaydı](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2).

## Landsat, Sentinel ve hücre kapsamı

İki mevcut 2023 tek-sahne CSV’si 400 aday 300 m hücre içeriyor:

| Dosya | Gözlem tarihi | Aday hücre | Geçerli LST | LST + thermal_fraction≥0,7 + optical_fraction≥0,7 |
|---|---|---:|---:|---:|
| data/spatial-Antalya.csv | 29.08.2023 | 400 | 255 | 255 |
| data/spatial-Erzurum.csv | 27.08.2023 | 400 | 393 | 393 |

Üç ilin çok yıllı pilot data/summer.csv dosyası 19.600 satır, 47 dönem ve 14.644 geçerli LST gözlemi içerir. Örnekleme alanı ve dönem kapsamı Türkiye’nin tamamı değildir.

Tarihsel kaynak kataloğu data/spatial-İstanbul.csv için 2023-08-03 tarihinde 400 hücreden 389 geçerli LST kaydetmiştir. Ancak bu ham CSV bu proje kopyasında yoktur; tarihsel sonuç çıktılarında n=389 görünse de hücre maskesi ve sayısı burada yeniden hesaplanamadı. Bu değer **tarihsel olarak belgeli, güncel kopyada ham veriyle doğrulanamamış** statüsündedir.

USGS Landsat Collection 2 Surface Temperature ürününde yüzey sıcaklığı Kelvin dönüşümü DN × 0,00341802 + 149 biçimindedir. Landsat 8/9 TIRS termal bantları doğal olarak 100 m ölçekte örneklenir ve ürün 30 m ızgarasına yeniden örneklenir. Bu nedenle 30 m ürün pikseli gerçek 30 m termal ölçüm anlamına gelmez. 300 m hücre ortalaması, seçili hücrelerdeki 30 m ürün ızgarasının toplulaştırmasıdır; bütün il haritası değildir. Kaynaklar: [USGS yüzey sıcaklığı ölçeği](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature) ve [USGS bantların doğal çözünürlüğü](https://www.usgs.gov/faqs/what-are-band-designations-landsat-satellites).

## Ek çevresel değişkenler

- NDVI/NDBI, MOD09A1 çok değişkenli nokta deneyinde ve Landsat tarihine yakın Sentinel-2 L2A yüzey yansıması ile mekânsal pilotlarda kullanılır. Bunlar Dynamic World sınıfları değildir.
- Rakım/eğim mevcut mekânsal veri/pilot özellikleridir. Kaynak ve hücre gridi docs/MIMARI_VE_KAYNAKLAR.md içinde açıklanır; saf SRTM olarak sunulamaz.
- data/modis-multi.csv içindeki air/dew alanları Open-Meteo tarihsel API’nin ERA5-Land yeniden analizidir; gelecekte eşzamanlı erişilebilen hava tahmini oldukları doğrulanmamıştır.
- GEE Dynamic World 10 m dokuz sınıf olasılığının ve GEE ERA5-Land günlük agregalarının bu proje için gerçek aktarımı yoktur. C/D deneyleri erişim bekliyor. ERA5-Land’ın yaklaşık 11 km doğal ızgarası 300 m çözünürlük sağlamaz. Kaynaklar: [Dynamic World V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) ve [ERA5-Land Daily Aggregated](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR).

## Bilimsel yorum ve sınırlamalar

MODIS il ortalaması il içindeki geçerli piksel ortalamasıdır; nüfus veya yapılaşma ağırlıklı şehir sıcaklığı değildir. Bulut/kalite maskeleri ve geçerli görüntü alanı, ölçüm temsilini etkiler. İl sınırı verisi sadeleştirilmiş Natural Earth geometrisidir; resmî kadastro sınırı olarak kabul edilmemelidir.

**Karar:** MODIS 2026 kayıt sayıları il bazında doğrulandı; 2025/2022/2023 arşiv boşlukları gerçek veri sınırlamasıdır. Landsat doğrulaması yalnızca seçili pilot alan ve sahneler içindir. İstanbul 389/400 kaydı mevcut ham veri yokluğunda tam doğrulanmamıştır. Ülke geneli yüksek çözünürlüklü sıcaklık haritası iddiası desteklenmiyor.

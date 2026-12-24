> **23 Aralık 2026:** Aşağıda "erişim bekleniyor" yazan Dynamic World, ERA5-Land ve SRTM verileri 49 sahneli deneyde kullanıldı. Güncel sayılar [veri kalitesi raporunda](VERI_KALITESI.md).

> **Sürüm notu — 5 Aralık 2026:** Mevcut data/summer.csv içindeki legacy height/slope alanları AWS Terrain Tiles / Skadi HGT kaynaklıdır ve SRTM olarak adlandırılamaz. scripts/enrich_summer.py artık yeni, sürümlü zenginleştirmede USGS/SRTMGL1_003 rakım/eğimini, 9 Dynamic World sınıf olasılığını ve ERA5-Land hava/çiğ noktası girdilerini zorunlu doğrular; kaynak CSV’yi değiştirmez, eksikleri imputasyonla doldurmaz ve kaynak/kod/çıktı hash’li audit manifesti üretir. Earth Engine erişimi henüz doğrulanmadığından yeni SRTM/DW/ERA5 verisi veya C/D sonucu üretilmemiştir. Mevcut A/B skorları legacy yükseklik/eğim kaynağı kullanır ve sonraki SRTM C/D kıyası için aynı ortak veride yeniden hesaplanmalıdır.
# Veri sözlüğü, kaynak ve kalite

İnceleme: 30 Kasım 2026. İşlenmiş dosya SHA-256/tarih/satır bilgileri `results/audit-2026-11-29/datasets/manifest.json`; bütünlük listesi `evidence/protected-baseline.json`; yeni ham bantlar `incoming/*.audit.json` içindedir. Hash içerik kimliğidir, yayıncının kriptografik imzası değildir.

| Veri / dosya | Kaynak ve sürüm | Dönem / kapsam | Lisans ve köken sınırı |
|---|---|---|---|
| `data/modis.csv` | ORNL API, MOD11A2 Terra | 2003–2025; üç pilotta birer piksel | [NASA MODIS ürün bilgisi](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2); LP DAAC kullanım/yeniden dağıtım kısıtı yok. CSV'de ürün etiketi MOD11A2; tarihsel raw API yanıtlarının tümü teslimde yok |
| `data/province-modis.csv` ve 2026 aday CSV | Planetary Computer `modis-11A2-061`, Terra MOD11A2.061 | 2018–2025 arşiv; ayrı aday 17 Kasım 2026'ya kadar 81 il | Aynı NASA ürün koşulları. 2025 18 dönem yok. Yeni 6 sahne/12 bant için SHA; eski ham bantların tümünün SHA'sı yok |
| `data/spatial-*.csv`, `data/summer.csv` LST | [USGS Landsat 8/9 C2 L2](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature), PC | İlk 2023 tek-sahne; genişletilmiş 2018–2025 yaz, 49 sahne çifti, il başına üç örnek alan | USGS kullanım kısıtı yok; DOI 10.5066/P9OGBGM6. 30 m ürün 300 m hücrede ortalanır; tüm il rasteri değildir |
| Aynı tablolarda NDVI/NDBI | Earth Search Sentinel-2 L2A | Landsat tarihine en fazla 3 gün uzak S2; SCL 4/5/6 | [Copernicus Sentinel koşulları](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice); ücretsiz/açık veri, atıf gerekir. Asset ölçek/offset ve `boa_offset_applied` dikkate alınır |
| `height`, `slope` | AWS Terrain Tiles / Skadi HGT | Aynı hücre veya piksel çevresi | [Kaynak/lisans](https://registry.opendata.aws/terrain-tiles/), [atıf bileşenleri](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Bileşik DEM; bu arşiv için saf SRTM iddiası doğrulanmadı |
| `data/modis-multi.csv` indisleri | ORNL MOD09A1 | Ortak 2018–2025; tek piksel | MODIS ürünü; Sentinel-2 değildir. NDVI=(NIR−Red)/(NIR+Red); NDBI=(SWIR−NIR)/(SWIR+NIR) |
| Aynı çok değişkenli CSV `air/dew` | [Open-Meteo historical API](https://open-meteo.com/en/docs/historical-weather-api), `models=era5_land` | Geçmiş saatlik değerlerin MODIS döneminde ortalaması | Open-Meteo/Copernicus atıf koşulları; [kullanım koşulları](https://open-meteo.com/en/terms). Yeniden analizdir; gerçek zamanda aynı anda erişilebilir hava tahmini olduğu kanıtlanmaz |
| Planlanan C arazi örtüsü | [GOOGLE/DYNAMICWORLD/V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) | 10 m olasılıkların 300 m hücre ortalaması | CC BY 4.0; Google, National Geographic Society, World Resources Institute atfı. **ERİŞİM BEKLENİYOR**, gerçek C verisi yok |
| Planlanan D meteoroloji | [ECMWF/ERA5_LAND/DAILY_AGGR](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR) | Doğal yaklaşık 11 km; 300 m'ye örneklemek çözünürlüğü artırmaz | Copernicus Climate Data Store kullanım/atıf koşulları; Kelvin−273,15. **GEE ERİŞİMİ BEKLENİYOR** |
| Planlanan GEE rakım | `USGS/SRTMGL1_003` | GEE kompozitlerinde 300 m'ye ortalama | İşleme kodu hazır; bu GEE veri aktarımı çalıştırılmadı |
| `data/provinces.geojson` | [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/), 1:10m admin-1, geometri `.016°` sadeleştirilmiş | 81 il, WGS84 | Public domain. Resmî/kadastral il sınırı değildir; sadeleştirme kıyı/sınır piksellerini etkileyebilir |
| `results/revision/climate/*` | Beck vd. 2018 Köppen–Geiger, [veri v2](https://doi.org/10.6084/m9.figshare.6396959.v2) | 1980–2016 klimatolojisi, 1 km; Türkiye çevresine kırpılmış | CC BY 4.0. MGM sınıflaması değildir; veri/işlem hash'i `method.json` içinde |
| Büyük piksel benchmarkı | Gerçek MOD11A2.061, 18 sahne | 1 Ocak, 2 Haziran, 9 Kasım 2026; 2.666.362 QC-geçer piksel | `results/revision/benchmark-real/source.json` kimlik/hash; sentetik satır çoğaltma yok. Büyük CSV bu pakette yok |

## Alanlar

| Alan | Birim/anlam | Kural |
|---|---|---|
| `city`, `date` | Türkçe il, ISO kompozit başlangıcı | İl serisinde tek il–tarih; yılın 1,9,…,361. günleri; saat dilimsiz gün |
| `origin`, `h` | Son girdi kompoziti, 1–4 dönem | 8/16/24/32 nominal gün. Yıl sınırındaki son kompozit daha kısadır |
| `period_end_exclusive` | GEE bileşiğinin hariç bitişi | Tek sahne çekim günü ile bileşik başlangıcı aynı anlamda değildir |
| `lst`, `actual`, `prediction` | Gündüz yüzey sıcaklığı °C | MODIS DN×0,02−273,15. Landsat DN×0,00341802+149−273,15. Hava sıcaklığı değildir |
| `lat`, `lon`; `row`, `col` | WGS84 hücre merkezi, yerel hücre kimliği | Pilot: yerel UTM 300 m; GEE: EPSG:6933 300 m; MODIS: kendi sinüzoidal ızgarası |
| `thermal_fraction`, `optical_fraction` | 0–1 geçerli alt piksel payı | Pilot hücrelerde eşik ≥0,7; altında ilgili özellik boş |
| `valid_pixels`, `total_pixels`, `valid_fraction` | İl içinde geçerli/tüm 1 km pikseller ve oran | Sayılar tamsayı; oran bölümle eşleşir; eşik ≥0,5 |
| `complete_tiles` | PC'de beklenen altı karodan il kapsamının tamamlanması | Eksik karo veya düşük oran → LST boş. GEE küresel mozaikte farklı kapsam tanımı ayrıca kaydedilir |
| `qc`, `raw` | MODIS bit bayrağı / ölçeklenmemiş DN | mandatory≤1, data quality=0, LST error≤2K; ayrıca −90..85 °C inceleme aralığı |
| `height`, `slope` | metre, derece | Skadi boşluğu −32768 → NaN; hücre çevresi gradyanından eğim; yatay mesafe enleme göre düzeltilir |
| DW dokuz sütunu | 0–1 olasılık | Tam satırda toplam yaklaşık1. C için bekleniyor; NDVI eşikleri arazi örtüsü etiketi sayılmaz |
| `air`, `dew` | 2 m hava/çiy noktası °C | Kaynak ve çözünürlük ayrı; çiy noktası kontrolü; NaN açık kalır |
| `version`, `data_version` | Model+ölçekleyici ve girdi SHA-256 | Model sürümü yok/bozuksa çıkarım reddedilir |
| `trained_at`, `training_end_year` | Dosyanın oluşturulma zamanı / eğitim hedeflerinin son yılı | Örneğin dosya Kasım2026'da oluşturulmuş olsa da eğitim verisi2022'de bitebilir |
| `n`, `rmse`, `mae`, `r2`, `bias` | Test sayısı, °C hatalar, boyutsuz R², tahmin−gözlem °C | Negatif R² gizlenmez; tek satırın güven puanı değildir |
| `publishable` | Asgari veri/örnek/fiziksel aralık kontrolü | recent_n≥4, test n≥12, tahmin −50..85. Düşük model hatası garantisi değildir |

Landsat QA bulut/gölge/kar/dolgu/doygunluk maskeleri; Sentinel SCL; MODIS QC farklı kalite kaynaklarıdır. Gündüz ve bulutsuz piksel seçimi temsil yanlılığı yaratabilir. İl piksel ortalaması nüfus veya yapılaşma ağırlıklı şehir sıcaklığı değildir.

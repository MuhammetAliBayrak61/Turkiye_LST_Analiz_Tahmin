# V9 — C/D mekânsal araştırma ve teslim raporu

**Tarih:** 13 Aralık 2026  
**Çalışma alanı:** mevcut 49-sahne Landsat/Sentinel/Dynamic World/ERA5-Land paketi  
**Durum:** V9 özellik denemeleri tamamlandı; sonuçların tamamı araştırma adayıdır. Aktif model ve veritabanı yayını değiştirilmedi.

## Kısa sonuç

V9, mevcut veriden türetilen yedi C/D özellik gösterimini Ridge ve XGBoost ile denedi. Model ailesi ve hiperparametreler küçük tutuldu; seçim yalnız 2018–2023 eğitim bölümündeki mekânsal blok doğrulama sonuçlarına göre yapıldı. 2024–2025 şehir dışı ölçümleri önceki A/B/C/D değerlendirmelerinde zaten kullanılmıştı. Bu nedenle V9 dış test puanları **geriye dönük karşılaştırmadır; yeni kör doğrulama değildir** ve model seçmek ya da etkinleştirmek için kullanılmadı.

V9, C veya D için üç şehirde tutarlı bir iyileşme göstermedi. Bazı şehir/model birleşimlerinde özellik türevleri puanı düşürürken diğerlerinde ciddi biçimde kötüleştirdi. En güvenli sonuç mevcut modelleri korumak ve V9 modellerini araştırma adayı olarak ayrı tutmaktır. Yeni bağımsız şehirler ve dönemler olmadan hiçbir aday PostgreSQL/PostGIS veya API yayınına alınmadı.

## Korunan veri, deneyler ve sürümler

- Dondurulmuş kaynak veri: **49 şehir-sahne girişi, 19.600 hücre**; `dataset.csv` SHA-256 `cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d`.
- A/B/C/D karşılaştırma cohort'u: **9.690 benzersiz tam-vaka satırı**; SHA-256 `4a2ca97afd0a4e0b966de0590959f05558f10935b1e962c64d203a41982e2a22`.
- 2024–2025 dış şehir test anahtarları: **2.848 benzersiz kayıt**; V9 anahtar özeti `dce422b901ef2a7087ab6ba698cc9d8b3f84695e82d8961c3bbed85c026b06b4`. Bu sayı 9.690 cohort satırının içindeki test alt kümesidir; cohort boyutuyla aynı ölçü değildir.
- Önceki paket içindeki **48 model artefaktı** ve tüm A/B/C/D skorları korunmuştur. Önceki paket manifesti ve kaynak dosyalar değiştirilmedi.
- V9 çıktısı `results/v9-20261213/` altında **42 araştırma modeli**, 42 skor satırı, 693 iç doğrulama satırı, özellik önemleri, artık noktaları, alan kayması ve kapsam tabloları içerir. V9 manifest SHA-256: `9284f98f0024c9c2330863a01dcd66fa343a266f8411cb765cda6d94b7d7946f`. 54 manifest girdisinin tamamının SHA-256 kontrolü geçti.
- V9 manifestinde `model_activation=false`, `new_remote_data_downloaded=false` ve `gee_queries_started=false` doğrulandı. Yeni GEE isteği, export, veri silme, üretim aktivasyonu veya GitHub push yapılmadı.

## Mevcut verinin denetimi

| Şehir | Hücre | Sahne girişi | LST geçerli | NDVI/NDBI geçerli | Dynamic World geçerli | SRTM geçerli | ERA5-Land geçerli | Ortak A/B/C/D |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Antalya | 6.400 | 16 | 4.707 | 5.590 | 5.260 | 6.400 | 4.000 | 2.491 |
| Erzurum | 6.400 | 16 | 5.091 | 5.799 | 4.445 | 6.400 | 6.400 | 3.595 |
| İstanbul | 6.800 | 17 | 4.846 | 5.525 | 4.666 | 6.800 | 6.800 | 3.604 |
| **Toplam** | **19.600** | **49** | **14.644** | **16.914** | **14.371** | **19.600** | **17.200** | **9.690** |

49 şehir-sahne girişi 47 farklı takvim tarihine karşılık gelir; bazı tarihlerde birden fazla şehir görüntülenmiştir. Landsat ve Sentinel-2 edinim tarihleri arasındaki en büyük fark 3 gündür. Örnekler Haziran–Ağustos aylarındadır: Antalya ve Erzurum'da yalnız Haziran/Ağustos, İstanbul'da buna ek bir Temmuz sahnesi bulunur. İlkbahar, sonbahar ve kış için mekânsal sahne yoktur.

Dynamic World'un dokuz sınıf bandı sınıf olasılıklarıdır. Mevcut değerler 300 m hücre içinde bu olasılıkların ortalamasıdır; etiket çoğunluğu, doğrulanmış sınıf veya ölçülmüş arazi örtüsü yüzdesi değildir. Geçerli satırlardaki olasılık toplamı 0,999951–0,999968 arasındadır. V9, bu olasılıkları (i) mevcut sürekli dokuz olasılık biçiminde ve (ii) hücre ortalama olasılığının en büyük sınıfı için tek-sıcak gösterim, en yüksek olasılık ve Shannon entropisiyle karşılaştırdı. İkinci gösterime “baskın sınıf” denirken bunun hücre ortalama olasılıklarının argmax'ı olduğu belirtilmelidir.

Dynamic World dokuz bantlarının tümü **5.229 hücrede (%26,68)** birlikte eksiktir. Önceki eşleştirme denetiminde bu hücrelerin tarih/koordinat anahtarı veya görüntü ayak izi hatası olmadığı, tüm dokuz bandın birlikte QA maskeli olduğu görülmüştü; bulut/gölge maskesiyle uyumludur. Bu paket hücre başına daha ayrıntılı QA nedenini ayıramaz. Boş değerler korunmuştur; imputation veya komşu hücre doldurması uygulanmamıştır. Eksik örneklerin mekânsal kümelenmesi sonuçların genellenebilirliğini kısıtlar.

ERA5-Land hava ve çiy noktası değerleri yaklaşık **11,1 km** kaynak ızgarasından gelir. Veri setindeki 26 `era5_cell_id`, 300 m hücreler arasında tekrarlanabilir ve birbirinden bağımsız 300 m ölçümler değildir. Kullanılan tablo günlük toplulaştırılmış hava/çiy noktası değerleri içerir. Landsat'ın kesin UTC geçiş saatiyle eşleşen saatlik meteoroloji, güneş/termal radyasyon, toprak nemi, rüzgâr ve yağış bu tabloya alınmamıştır. V9 bu alanlar için veri uydurmadı ve ERA5-Land'ı mekânsal çözünürlüğü artmış gibi göstermedi.

## Mevcut A/B/C/D sonuçları

Aynı 2.848 dış test kaydı ve dondurulmuş XGBoost sonuçları:

| Şehir | Grup | n | MAE °C | RMSE °C | R² | Yanlılık °C |
|---|---|---:|---:|---:|---:|---:|
| Antalya | A | 491 | 5,925 | 6,581 | -1,328 | -5,042 |
| Antalya | B | 491 | 5,130 | 5,882 | -0,860 | -3,703 |
| Antalya | C | 491 | 4,783 | 5,375 | -0,553 | -3,571 |
| Antalya | D | 491 | 4,261 | 4,874 | -0,277 | -3,847 |
| Erzurum | A | 944 | 4,320 | 5,396 | -0,879 | 3,680 |
| Erzurum | B | 944 | 3,449 | 4,425 | -0,264 | 0,934 |
| Erzurum | C | 944 | 3,104 | 4,074 | -0,071 | 0,650 |
| Erzurum | D | 944 | 2,954 | 3,897 | 0,020 | -0,724 |
| İstanbul | A | 1.413 | 2,309 | 2,794 | 0,672 | 0,613 |
| İstanbul | B | 1.413 | 6,029 | 6,719 | -0,897 | 6,020 |
| İstanbul | C | 1.413 | 3,206 | 4,231 | 0,248 | 2,396 |
| İstanbul | D | 1.413 | 3,020 | 3,890 | 0,364 | 2,361 |

Yanlılık `tahmin − gözlem` olarak hesaplanır. Negatif R² değerleri saklanmıştır. Bu puanlar 2024–2025 dış şehir/test dönemi kurgusuna aittir; fakat test dönemi önceki çalışma raporlarında yer aldığı için bağımsız, daha önce görülmemiş doğrulama sayılmaz.

## V9 özellik deneyleri ve sonuçları

Karşılaştırılan C varyantları: dokuz olasılık (kontrol), baskın olasılık sınıfı + güven/entropi, olasılıklar + yıl içi sinüs/kosinüs döngüsü. D varyantları: doğrudan hava/çiy noktası (kontrol), günlük ortalamalardan türetilmiş bağıl nem, türetilmiş buhar basıncı açığı (VPD), doğrudan hava + yıl içi döngü. Türetilmiş RH/VPD, bağımsız ölçüm veya yeni kaynak bandı değildir.

Ridge için `StandardScaler + Ridge`, alpha `{1, 10, 100}`; XGBoost için 120 ağaç, öğrenme oranı 0,07, derinlik `{2,3}`, `min_child_weight` `{1,5}` ve `reg_lambda` `{1,10}` denendi. `GroupKFold`, bağlı örnekleme sahası/ERA5 kaynak hücresi bloklarını ayırdı; her şehir için yalnız iki diğer şehir ve 2018–2023 verisiyle eğitim yapıldı. Dış test şehir ve yıl bakımından ayrıldı. Hiperparametreler ve aşağıdaki açıklayıcı “iç CV adayı” yalnız eğitim içi blok RMSE'sine göre seçildi. Aşağıdaki 2024–2025 metrikleri yine geriye dönüktür.

**İç blok CV'de en düşük RMSE'li özellik adayı başına dış test sonucu** (özellik grubuna ve model ailesine göre):

| Grup | Şehir | Model | İç blok RMSE | Test n | MAE °C | RMSE °C | R² | Yanlılık °C | Dondurulmuş gruba göre ΔRMSE °C |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| C | Antalya | Ridge | 4,884 | 491 | 6,352 | 7,032 | -1,658 | -5,880 | +1,116 |
| C | Antalya | XGBoost | 4,386 | 491 | 10,784 | 11,749 | -6,420 | -10,575 | +6,374 |
| C | Erzurum | Ridge | 5,129 | 944 | 4,898 | 6,028 | -1,345 | 3,503 | -0,065 |
| C | Erzurum | XGBoost | 4,932 | 944 | 3,216 | 4,131 | -0,102 | 0,624 | +0,058 |
| C | İstanbul | Ridge | 4,746 | 1.413 | 3,008 | 3,670 | 0,434 | 2,019 | -0,726 |
| C | İstanbul | XGBoost | 4,591 | 1.413 | 3,206 | 4,231 | 0,248 | 2,396 | 0,000 |
| D | Antalya | Ridge | 3,380 | 491 | 2,306 | 2,983 | 0,522 | -0,967 | 0,000 |
| D | Antalya | XGBoost | 4,147 | 491 | 5,951 | 6,452 | -1,238 | -5,781 | +1,578 |
| D | Erzurum | Ridge | 4,141 | 944 | 4,722 | 5,409 | -0,889 | -0,392 | 0,000 |
| D | Erzurum | XGBoost | 4,265 | 944 | 3,000 | 3,913 | 0,012 | -0,632 | +0,016 |
| D | İstanbul | Ridge | 4,184 | 1.413 | 3,420 | 4,370 | 0,198 | 2,858 | +0,249 |
| D | İstanbul | XGBoost | 3,934 | 1.413 | 2,681 | 3,589 | 0,459 | 2,188 | -0,301 |

ΔRMSE = V9 aday RMSE − dondurulmuş aynı şehir/grup/model RMSE; negatif değer bu tarihsel karşılaştırmada daha düşüktür. Antalya/Erzurum D Ridge'in CV seçimi kontrol varyantında kaldı; İstanbul'daki V9 XGBoost mevsim döngüsü seçildi. C adayları İstanbul Ridge dışında belirgin bir genel kazanım göstermedi. Bazı diğer özellik/test çiftlerinin puanı daha iyi görünse de bunların ardından test üzerinde tekrar özellik seçmek test verisine aşırı uyum olur. Tüm 42 satır, iç doğrulama ve model dosyası SHA'ları çevrimdışı Atlas ve V9 sonuçlarında yer alır.

## Düşük performans ve aktarım sınırları

- **Antalya:** 2024–2025 test LST ortalaması, diğer şehirlerin 2018–2023 eğitim ortalamasından yaklaşık 8,9 °C yüksek. LST testi eğitim standart sapmasının yaklaşık +1,52 katı kaymıştır. Düşük R² ve soğuk tahmin yanlılığı yalnız arazi örtüsü değişkenleriyle açıklanamaz; az sayıda yaz sahnesi ve sıcaklık rejimi/domain shift olası katkılardır.
- **Erzurum:** test çiy noktası ortalaması eğitim dağılımından yaklaşık -2,20 standart sapma kaymış ve test değerlerinin %44,7'si eğitim min–maks desteği dışına çıkmıştır. D'nin ek meteoroloji girdisi tüm koşullarda genellenebilirlik sağlamamıştır.
- **İstanbul:** test hücrelerinin %100'ünün SRTM yüksekliği diğer şehirlerdeki eğitim minimumu olan yaklaşık 1.026 m'nin altındadır; standartlaştırılmış ortalama fark -3,23'tür. Dondurulmuş XGBoost'ta B'nin RMSE'si A'ya göre 2,794'ten 6,719 °C'ye çıkmıştır. Yükseklik eklenmesi kuvvetli alan dışı ekstrapolasyonla çakışır; bu bulgu tek başına B'nin düşüşünün nedensel kanıtı değildir. Aday haritaları veri desteği olmayan bu alanda güvenilir sayılmamalıdır.
- Yalnız 3 il, 9 şehir-saha çifti ve 26 native ERA5 kaynak hücresi vardır. Hücre sayısının büyük olması bağımsız şehir ve iklim sayısını artırmaz. Blok doğrulama uzamsal bağımlılığa daha uygundur, ancak yeni şehir aktarımı için dışarıda bırakılmış yeni şehirlerin yerini tutmaz.
- Sonuç hedefi Landsat yüzey sıcaklığıdır; ERA5 `temperature_2m` ise 2 m hava sıcaklığıdır. Bunlar farklı fiziksel büyüklüklerdir. ERA5 girdilerini LST'nin ince ölçekli ölçümü olarak yorumlamayın.

## Yeni veri ve deney protokolü

V9 aşamasında yeni GEE/Landsat/Dynamic World/ERA5 verisi indirilmedi. Ücretsiz/açık kataloglarda Ankara, Konya, İzmir ve Trabzon gibi ek şehirlerin iklim ve topoğrafya çeşitliliği sağlayabileceği değerlendirildi; bu şehirler için sahne sorgusu/export başlatılmadı. İlk veri genişletme işi ayrıca kapsam ve kota onayı gerektirir.

Yeni kör protokol: yeni şehir/dönem listesi ve eşikler puanlar görülmeden sabitlenmeli; yeni şehirler test havuzuna önceden atanmalı; eğitim/inner-CV yalnız eğitim şehirleri ve geçmiş yılları kullanmalı; birincil model/özellik/ölçüt ile eşit A/B/C/D ortak örneklemi raporlanmalı; eksik Dynamic World/ERA girdileri ayrı kapsam metrikleriyle gösterilmeli; geçmiş 2024–2025 test sonuçları kalibrasyon veya model seçimine geri alınmamalıdır. Saatlik overpass D deneyi için Landsat UTC edinim zamanı ve ERA5-Land HOURLY bantları tüm sahnelere aynı eşleştirme kuralıyla getirilmeli; yeni bantlar ayrı, önceden tanımlı ablasyonlar olmalıdır.

Bu disiplin, mekânsal/temporal bağımlılığa uygun blok CV ve modelin özellik alanı desteğinin açıkça raporlanması önerileriyle uyumludur ([Roberts ve ark. 2017](https://doi.org/10.1111/ecog.02881), [Meyer & Pebesma 2021](https://doi.org/10.1111/2041-210X.13650)). Dynamic World dokümanı dokuz sınıf olasılık bantlarının ve ayrı etiket bandının anlamını açıklar ([Google Earth Engine kataloğu](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1)). ERA5-Land bantları yaklaşık 11,1 km piksel boyutunda olduğundan 300 m örneklerin çözünürlüğü değildir ([ERA5-Land Hourly kataloğu](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_HOURLY)). Landsat Collection 2 Surface Temperature ürün tanımı yüzey sıcaklığı ürününü açıklar ([USGS](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature)).

## Çevrimdışı Atlas ve canlı staging ayrımı

`Atlas_Guncel.html`, 12 Aralık 2026'da hazırlanmış çevrimdışı MODIS aday snapshot'ını kullanır: MOD11A2.061 Terra, son gözlem **25 Kasım 2026**, son dönemde 81 ilden 80'i geçerli; ortalama geçerli piksel oranı 0,917239. Snapshot `candidate_only=true` ve HTML içinde aday olarak etiketlidir; canlı etkin sürüme geçirilmemiştir. 81 il haritası, il geçmişi, tek piksel serisi, 8/16/24/32 günlük tahminler, sezon/model metrikleri, 49-sahne A/B/C/D panelleri ve V9 C/D aday tablosu statik HTML içine gömülüdür.

Tahmin kartları geçmiş hedeflerde arşiv, ileri tarihli hedeflerde doğrulanmamış tahmin olarak ayrılır; gerçek uydu gözlemleri tarih serisinde gösterilir. V9 araştırma modelleri ayrı panelde ve “etkin değil” uyarısıyla görünür.

Şu anda çalışan yerel staging UI/API `http://127.0.0.1:5277/`, Airflow `http://127.0.0.1:8087/` adresindedir. Canlı API ve Antalya il endpoint'i 200 verdi. Mevcut **etkin staging** yayını `v7-staging-spatial-ui-merge-20261211-01`, son etkin MODIS tarihi **27 Aralık 2025**; yeni snapshot yalnız adaydır. Bu raporda aday aktivasyonu yapılmadı. Staging'i başlatmak/güncellemek için proje kökünde `./deploy/start-v8-staging.ps1` kullanılır. Dosya `Atlas_Guncel.html` çift tıklanarak çevrimdışı açılır.

## Değişiklikler ve doğrulama kanıtı

- `scripts/v9_spatial_study.py`: deterministik, yalnız yerel veri kullanan araştırma hattı ve model sürüm hash'leri.
- `scripts/export_v9_offline_data.py`, `web/src/v9-research.json`: doğrulanmış V9 manifestinden UI tablosuna veri aktarımı.
- `web/src/main.tsx`, `web/src/Province.tsx`: çevrimdışı snapshot aday durumu, V9 araştırma tabloları ve model/özellik ayrımı.
- `web/scripts/build-offline.mjs`: eski `web/dist` yerine sürümlü çıkış klasörüne yazma seçeneği.
- `tests/test_v9_spatial_study.py`: özellik türetme, olasılık argmax/entropi, eksik veri doldurmama ve küçük hiperparametre ızgarası kontrolleri.
- `web/tests/offline-html.spec.ts`: tarayıcıyı offline moda alarak yerel HTML, il seçimi, A/B/C/D paneli ve V9 panelini kontrol eder.
- Python birim kontrolleri: **5/5 geçti**. React/Vite production single-file build ve TypeScript kontrolü: **başarılı**, 14.511,50 kB tek `index.html` çıktı.
- V9 artefaktlarının 54 SHA-256 manifest kontrolü: **mismatch yok**. Docker staging `/health`, Airflow monitor health, API ana sayfa ve `/api/iller/Antalya`: **HTTP 200**.
- Tarayıcı testi için izole `/tmp` test kopyasına sabit `npm ci` kuruldu; Linux Airflow konteynerinde Chromium'un sistem kitaplıkları eksik olduğundan Playwright browser burada çalıştırılamadı. Bunun yerine kurulu Windows Chrome 158, `file://` URL'sinde headless açıldı; arka plan ağı kapatıldı ve DNS adları `NOTFOUND` olarak eşlendi. **14 kontrol** geçti: React, V9 teslim etiketi, 81 harita ili, aday MODIS tarihi/kalitesi, A/B/C/D tablosu, V9 araştırma paneli, tek piksel geçmişi, tahmin/32 günlük ufuk, dört mevsim ve model karşılaştırması/CSV arayüzü. Dış JavaScript/CSS kaynağı yoktu ve Docker/API kullanılmadı. Kanıt `deliveries/v9-20261213/offline-browser-smoke.json` içindedir; ayrıca eklenen Playwright etkileşim testi kaynakta durur ancak bu ortamda çalıştırılmış sayılmaz.
- Kaynak teslim ZIP'i **1.097 dosya / 149.430.816 bayt** olarak oluşturuldu; Python ZIP CRC testi ve Windows aktarım SHA kontrolü geçti. Gizli dosya, anahtar ve geçici/build klasörleri pakete alınmadı.

## Kalan zorunlu işler

1. Önceden belirlenmiş yeni kör test şehir ve mevsimlerinde gerçek Landsat sahneleri toplamak; maliyet/kota tahminini onaya sunmak.
2. Dynamic World QA kayıp nedenlerini hücre ve acquisition seviyesinde ayırmak; İstanbul sıcaklık seçilim yanlılığını yeni örneklerle yeniden ölçmek.
3. Landsat UTC geçişine eşleşmiş ERA5-Land HOURLY ve seçilmiş radyasyon/toprak nemi değişkenlerini ayrı, aynı cohort'ta ablasyonla sınamak.
4. Yeterli yeni bağımsız şehir olmadan C/D aday modelini etkinleştirmemek; başarıyı dış şehirde yeni kör test ile ölçmek.
5. MODIS aday verisini etkin yayına geçirmek için ayrıca onay, yedekleme/restore kanıtı ve staging yayın prosedürü yürütmek.
6. Çevrimdışı HTML tarayıcı testi tamamlanmadan “offline browser test passed” dememek.

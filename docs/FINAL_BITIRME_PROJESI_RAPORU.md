> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Türkiye LST Bitirme Projesi — Son Durum ve Doğrulama Raporu

**Rapor tarihi:** 6 Aralık 2026  
**Güncel sürüm:** 13 Aralık 2026 staging incelemesi için [v8 çalışma raporuna](V8_OPERASYON_2026_12_13.md) ve [güncel gereksinim matrisine](FINAL_GEREKSINIM_MATRISI.md) bakın.
**İncelenen kopya:** `work/project-working-copy-20261205`  
**Sonuç:** 25 kullanıcı kabul senaryosunun 24'ü tamamlandı, temiz kurulum kısmi kaldı. %96 yalnızca bu senaryo kümesinin oranıdır. A–K kapsamı 4 tamamlandı (B, D, G, H), 7 kısmi (A, C, E, F, I, J, K). Özgün TÜBİTAK planı bulunmadığından resmi kapsam oranı hesaplanamaz; proje %100 tamamlanmış sayılamaz.

## 1. Başlangıç durumu ve korunan çalışmalar

Önceki rapordaki başlangıç iddiaları gerçek artefaktlarla karşılaştırıldı. Önceki 9/25 senaryo durumu bu oturumda güncellendi. 49 sahne/19.600 hücrelik gerçek Landsat veri paketi, 9.690 satırlık A/B/C/D ortak örneklemi, temporal model arşivleri ve daha önceki deney sonuçları yerinde bırakıldı. Kod ve bu rapor/matris değişikliklerinden önce yedek alındı: `work/project-file-backups/20261206-final-docs/` (önceden bulunan bir yedek klasörü vardıysa `-02` ekiyle yeni klasör).

Özgün TÜBİTAK başvuru/araştırma planı incelenen proje kopyasında yoktu. A–K kapsam izi, kullanıcının bu oturumda verdiği görev metni ve erişilebilir proje dokümanlarına dayanır; resmi planın bütün gereksinimleriyle eşleştiği iddia edilmez.

## 2. Tamamlanan geliştirmeler

- Temporal skorlar için bias `tahmin − gözlem` olarak gerçek `backtest-*.csv` çiftlerinden hesaplandı; örnek sayıları doğrulandı ve mevcut arşivler üzerine yazılmadı.
- Mekânsal A/B/C/D paketinin aday sürüm kontrolü deney kimliği, örnek anahtarı, model/veri hash'leri ve örneklem seçilimi bilgilerini denetliyor.
- Frontend'e gerçek A/B/C/D skorları, veri/model sürümü, ortak örneklem, bias ve seçilim göstergesi ile provenance içeren CSV desteği bağlandı.
- 49 sahnelik 300 m grid katmanı üç şehir için uygulamaya ve API adayına bağlandı. QA nedeniyle geçersiz hücreler veri yok olarak gösteriliyor; imputasyon yapılmıyor.
- Canlı API/browser testine il, yıl, piksel, tahmin ufku/model, arşiv görünümü, harita etkileşimi, CSV, klavye ve mobil taşma kontrolleri eklendi. Temporal aday için gelecekteki hedef tarih ile arşiv görünümünü ayıran ayrı test eklendi.
- Airflow akışının gerçek scheduler çalışması ve başarı, değişiklik yok, hata/yeniden deneme yolları denetlendi. Airflow yalnızca izole aday hazırladı; model eğitmedi ve adayı yayınlamadı.
- Gerçek 49 sahne kaynağı üzerinde Pandas ve Spark SQL eşdeğer agregasyonu karşılaştırıldı.
- PostGIS, ASP.NET API ve frontend, yalnızca test için ayrılmış Compose/DB ortamında birlikte çalıştırılıp sınandı.

Başlıca değiştirilen/eklenen kaynaklar: `scripts/dashboard_data.py`, `scripts/snapshot.py`, `scripts/release.py`, `scripts/run_update.py`, `scripts/integration_check.py`, `scripts/test_api.py`, `scripts/package_spatial_experiment.py`, `scripts/spatial_release.py`, `scripts/prepare_spatial_candidate.py`, `api.Tests/ContractTests.cs`, `tests/test_temporal_bias.py`, `tests/test_snapshot_cells.py`, `tests/test_spatial_release.py`, `web/src/main.tsx`, `web/src/Province.tsx`, `web/tests/atlas.spec.ts`, `web/scripts/test-spatial-experiment.mjs`, `web/scripts/test-temporal-candidate.mjs`.

## 3. Veri kapsamı ve sürümleme

### Gerçek mekânsal kaynak

49 Landsat sahnesi, İstanbul/Antalya/Erzurum için 19.600 şehir-tarih-hücre kaydı içerir. Kaynak koleksiyonları Landsat Collection 2 Level 2, Sentinel-2 SR Harmonized, SRTM, Dynamic World V1 ve ERA5-Land günlük agregasyonudur.

| Tam-vaka basamağı | Geçerli satır | Toplam |
|---|---:|---:|
| Landsat LST hedefi | 14.644 | 19.600 |
| NDVI + NDBI | 13.370 | 19.600 |
| Dynamic World | 14.371 | 19.600 |
| SRTM yükseklik/eğim | 19.600 | 19.600 |
| ERA5-Land sıcaklık/çiğ noktası | 17.200 | 19.600 |
| A/B tam örneklemi | 13.370 | 19.600 |
| A/B/C tam örneklemi | 11.437 | 19.600 |
| A/B/C/D ortak tam-vaka örneklemi | 9.690 | 19.600 |

A/B/C/D doğrudan karşılaştırmasında aynı 9.690 şehir-tarih-grid anahtarı kullanılır. A/B/C'nin daha geniş geçerli kayıtları ayrıca tutulmuştur; D eksikliği yüzünden bu kayıtlar veri kaynağından silinmedi. Dynamic World/ERA5 eksikleri gözlem gibi doldurulmadı, komşu piksel kullanılmadı ve gerekçesiz imputasyon yapılmadı.

### MODIS temporal adayı

Airflow kalite akışı var olan gerçek `results/revision/incoming/province-modis-2026.csv` girdisini kullandı; bu turda GEE veya yeni uydu indirmesi yapılmadı. Kaynak denetimi MOD11A2.061 Terra için 240 item, 30.864 satır/81 il, 30.265 geçerli LST ve 599 eksik gözlem kaydetti. Dönem 2018-01-01–2026-11-09; CSV SHA-256 `85443be59bd16fcbb387b5c2e48a0b4b19fc78063174fe180995970e3d137dbf`.

Airflow adayı 720 tahmin kaydı içeriyor; snapshot SHA-256 `303f2e52b4508ca32a7026ceafaf2e312f13b5fb7dcc639afa1536b18368d058`, manifest SHA-256 `74eb411620b07d47d5b89f46656eea01e3290f8f4c478f3d3fe4c4b1e510c0cc`. Aday çevrimdışı/izole hazırlanmış, aktif sürüme alınmamış ve yayımlanmamıştır.

Mekânsal deney girdisinin SHA-256'sı `cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d`; deney cohort CSV hash'i `4a2ca97afd0a4e0b966de0590959f05558f10935b1e962c64d203a41982e2a22`; ortak örnek anahtarı hash'i `0df131de47f131ec4fce9fb43f334a42041ff5607d8fcc5ee99d79bd61988fc2`.

## 4. Mekânsal A/B/C/D değerlendirmesi

Gruplar: **A** NDVI/NDBI; **B** A + SRTM yükseklik/eğim; **C** B + Dynamic World dokuz sınıfı; **D** C + ERA5-Land sıcaklık/çiğ noktası. Beş algoritma (Mean, LinearRegression, Ridge, RandomForest, XGBoost) deney skor dosyasında bulunur. Aşağıdaki tablo her şehir/grup için XGBoost satırlarını gösterir; test anahtarları grup başına aynı ortak örneklemdir.

| Şehir | Grup | Test n | MAE °C | RMSE °C | R² | Bias °C |
|---|---:|---:|---:|---:|---:|---:|
| Antalya | A | 491 | 5.925 | 6.581 | −1.328 | −5.042 |
| Antalya | B | 491 | 5.130 | 5.882 | −0.860 | −3.703 |
| Antalya | C | 491 | 4.783 | 5.375 | −0.553 | −3.571 |
| Antalya | D | 491 | 4.261 | 4.874 | −0.277 | −3.847 |
| Erzurum | A | 944 | 4.320 | 5.396 | −0.879 | +3.680 |
| Erzurum | B | 944 | 3.449 | 4.425 | −0.264 | +0.934 |
| Erzurum | C | 944 | 3.104 | 4.074 | −0.071 | +0.650 |
| Erzurum | D | 944 | 2.954 | 3.897 | +0.020 | −0.724 |
| İstanbul | A | 1.413 | 2.309 | 2.794 | +0.672 | +0.613 |
| İstanbul | B | 1.413 | 6.029 | 6.719 | −0.897 | +6.020 |
| İstanbul | C | 1.413 | 3.206 | 4.231 | +0.248 | +2.396 |
| İstanbul | D | 1.413 | 3.020 | 3.890 | +0.364 | +2.361 |

Bu test dönemi 2024–2025 önceki proje çalışmalarında incelendiğinden sonuçlar **keşifsel yeniden analizdir, yeni kör doğrulama değildir**. Antalya ve Erzurum A/B/C/D R² değerlerinin çoğu sıfırın altındadır; İstanbul B belirgin biçimde kötüleşir. Özellik eklemek genel başarı garantisi değildir. 9.690 satırın doğrudan ortak skoru ve diğer algoritma ayrıntıları `results/spatial-experiments/gee49-abcd-20261205-v1/scores.csv` içindedir.

### Seçilim ve sıcak hücreler

| Şehir | Geçerli LST | ABCD ortak | LST'nin tutulanı | En sıcak %10'da dışlanan | Ortak ortalama − tüm hedef ortalaması |
|---|---:|---:|---:|---:|---:|
| Antalya | 4.707 | 2.491 | %52,92 | %9,77 | +2,58 °C |
| Erzurum | 5.091 | 3.595 | %70,61 | %8,63 | +1,76 °C |
| İstanbul | 4.846 | 3.604 | %74,37 | **%17,32** | +0,44 °C |

Eksikler mekânda kümelidir; İstanbul'un en sıcak üst diliminde kayıp oranı daha yüksektir. Bu nedenle A/B/C/D ortak kohort metrikleri bütün Landsat hücrelerine genellenemez. Farklar betimseldir; eksiklik mekanizmasının nedensel etkisini ispatlamaz. Gerçek eksik kayıtlar korunmuştur.

## 5. Zamansal model sonuçları

Arşivdeki deneyler 2003 sonrası tek değişkenli, 2018 sonrası ortak/çok değişkenli modları ve 8/16/24/32 günlük ufukları kapsar. Zamansal modeller LSTM, XGBoost ve Seasonal Naive'dır. Eski 2024–2025 holdout'u yeniden bağımsız kör test sayılmıyor.

Antalya il ortalamasının arşiv test örnekleri:

| Ufuk | Model | n | MAE °C | RMSE °C | R² | Bias °C |
|---:|---|---:|---:|---:|---:|---:|
| 8 gün | LSTM | 71 | 1.985 | 2.646 | 0.935 | +0.436 |
| 8 gün | XGBoost | 71 | 2.583 | 3.188 | 0.905 | +0.553 |
| 8 gün | Seasonal Naive | 71 | 2.963 | 3.722 | 0.871 | +0.335 |
| 32 gün | LSTM | 68 | 2.653 | 3.160 | 0.906 | +0.067 |
| 32 gün | XGBoost | 68 | 2.760 | 3.483 | 0.885 | +0.214 |
| 32 gün | Seasonal Naive | 68 | 3.057 | 3.796 | 0.864 | +0.315 |

Airflow adayının dondurulmuş temporal modellerle 2026 retrospektif/out-of-time skorları:

| Cohort | Model | n tahmin | MAE °C | RMSE °C | R² | Bias °C | Dönem |
|---|---|---:|---:|---:|---:|---:|---|
| `common_three` | LSTM | 7.156 | 4.9152 | 6.2646 | 0.6858 | +4.3495 | 01-01–06-26 |
| `common_three` | Seasonal Naive | 7.156 | 5.2128 | 6.1386 | 0.6983 | +3.7490 | 01-01–06-26 |
| `common_three` | XGBoost | 7.156 | 3.7963 | 5.2995 | 0.7751 | +2.6380 | 01-01–06-26 |
| `paired_models` | LSTM | 12.668 | 4.1643 | 5.4226 | 0.7717 | +3.5024 | 01-01–11-09 |
| `paired_models` | XGBoost | 12.668 | 3.7602 | 5.1087 | 0.7974 | +2.7966 | 01-01–11-09 |

2026 tahminleri model sürümleri sabit tutularak hesaplandı; model eğitimi veya model seçimi yapılmadı. `common_three` Naive'nin bulunduğu ortak hedef dönemidir; `paired_models` LSTM/XGBoost çift karşılaştırmasıdır. `n`, bağımsız istasyon sayısı değil, 81 il ve ufuklar üzerindeki tahmin kayıt sayısıdır; zamansal/şehir içi bağımlılık vardır. Bias `tahmin − gerçek` tanımıyla verilir. LSTM sürüm hash'i `a2b118b700d65c7355f0ad4b72110412e4fbd35bec1f43199d550416ec56fbc7`, XGBoost hash'i `3dbea3c085c552255453fd5c689989cb09089c6ca1347648d3baceeac686b4e4`.

2026-12-06 tarihinde 32 günlük LSTM adayının hedefi 2026-12-11'dir ve bu tarih henüz gelmemiştir. Bu çıktı ileriye dönük doğrulanmış tahmin başarısı değil, yayınlanmamış gelecek hedef aday kaydıdır.

## 6. Backend, veritabanı, frontend ve servis testi

**Bu oturumun önceki canlı doğrulama çalıştırmalarında** ayrı test ortamında Compose, PostgreSQL/PostGIS, ASP.NET API ve Airflow çalıştı. Test DB'sinde PostgreSQL 17.5/PostGIS 3.5.2, 81 il satırı, Antalya 6.400, Erzurum 6.400, İstanbul 6.800 deney hücresi, GiST indeksleri (`lst_release_province_geom`, `province_geom`) ve Ankara için `ST_Covers` sorgusu doğrulandı. API sözleşme denetimi 13 kontrolü geçti; `candidate-spatial-abcd-full-grid-20261206` adayında 81 il ve 648 tahmin satırıyla 49-sahne grid verisi test edildi. DB yalnızca test projesiydi; üretim veritabanına yayın yapılmadı.

Airflow run `manual__candidate_test_2026_12_06` içinde detect/data/quality/evaluate/prepare adımlarının tümü başarılıydı (5/5). DAG test sonunda paused bırakıldı. Ayrıca no-change akışı downstream görevleri atladı; hatalı test fixture akışı retry sonrası başarısız oldu. Kanıtlar `work/airflow-live-evidence-20261206/` içindedir; snapshot/manifest hash'leri ve skor CSV'leri korunmuştur.

PySpark/Spark 4.0.1 ile gerçek 19.600 satırlık 49-sahne CSV üzerinde il-yıl LST ortalaması 24 satırda Pandas ile 1e-9 toleransında eşleşti; max fark 5,3290705182007514e-14. Pandas süreleri 0,2364/0,1875/0,1836 sn; Spark başlangıç 11,3403 sn, actions 6,9223/1,0832/0,7364 sn; ölçülen tepe RSS 819.838.976 bayt; local[2], driver 3 GB. JSON: results/verification/pyspark4-clean-20261206/comparison.json.

Frontend/API canlı kabul koşusunda 10/10 Playwright testi geçti (önceki test JSON: `work/playwright-report-final2-20261206.json`); özel gerçek API E2E betiği de canlı API'de `liveApi=true` ile geçti. Akışta Antalya 2018 filtresi, 2024 tek piksel/46 dönem, 32 günlük ortak model skorları, arşiv görünümü, 8 LSTM/XGBoost-horizon harita seçimi, üç şehirde 19.600 hücre, klavye seçimi, 390 px mobil taşmasız görünüm, erişilebilir select adları ve provenance CSV'si kontrol edildi.

### Son tekrar çalıştırması ve mevcut ortam

| Test | Son tekrar sonucu | Kanıt |
|---|---|---|
| Python | 70 test; 69 geçti, 1 platform koşulu atlandı | work/clean-install-20261206/clean-python-tests-final2.log |
| .NET | 8/8 geçti | work/clean-install-20261206/dotnet-tests-final2.log |
| TypeScript + Vite | tsc ve production build geçti | work/clean-install-20261206/npm-build-final2.log |
| Playwright UI | Önceki canlı API koşusu 10/10; bu temiz tekrarında offline candidate snapshot smoke 390 px boyutta geçti, canlı API suite servis erişimi olmadığı için tekrarlanmadı | results/verification/clean-install-20261206/playwright-offline-smoke.json; offline smoke canlı E2E değildir |
| API/DB/Airflow canlı portları | Bu son tekrar anında erişilemiyor/zaman aşımı | `127.0.0.1:5274` ve `:8081` kontrolü; Docker engine pipe `permission denied` |
| Spark | PySpark/Spark 4.0.1 gerçek veride yeniden çalıştı; 24 aggregate Pandas ile 1e-9 içinde eşleşti | results/verification/pyspark4-clean-20261206/comparison.json; max fark 5,33e-14 |
| GEE | Yeni GEE işi çalıştırılmadı; bu turdaki yeni EECU tüketimi 0 | GEE reduction/indirme yok; geçmiş pilotun ölçülebilir EECU toplamı bilinmiyor |

İlk UI tekrarında Chromium binary eksikti; Chromium 141.0.7390.37 kuruldu ve candidate snapshot için offline 390 px smoke testi geçti. Canlı API suite son temiz koşuda çalışmadı; önceki 10/10 live koşu ayrı tarihsel kanıttır.

## 7. Güvenlik ve kalite denetimi

- `api`, `scripts`, `web/src`, `.github` altında literal parola/token/API-key ataması arayan tarama 0 aday buldu. Bu desen taraması tam secret-scanning/SAST sertifikası değildir.
- `npm-audit.json`: 82 npm paketi için metadata'daki açık sayısı 0.
- Python denetim dosyaları sırasıyla 68 ve 59 bağımlılık listeliyor; kaydedilmiş vulnerability listeleri boş, otomatik fix önerisi yok.
- .NET denetim çıktısı, mevcut NuGet kaynaklarına göre savunmasız paket bildirmedi.
- API giriş doğrulama/parametre sınırları .NET testlerinde; SQL ve coğrafi sorgular izole PostGIS çalışma testinde kontrol edildi. Tam penetrasyon testi, uzak CI çalışması ve bütün endpoint'ler için güvenlik incelemesi yapılmış değildir.
- GitHub'a push yapılmadı; yeni ücretli Google Cloud servisi açılmadı. Gerçek veri/önceki modeller silinmedi, üretim yayın pointer'ı değiştirilmedi.

## 8. GEE OAuth, kota ve deney sınırı

Normal Chrome OAuth akışı `403 restricted_client` gösterdi; hata istemcinin `https://www.googleapis.com/auth/monitoring.read` kapsamını kayıtlı bulmamasıdır. Hesap seçimi ve kullanıcı onayı bu istemci yapılandırma hatasını çözmez. Uygun kayıtlı OAuth istemcisi veya yetkili kapsam yapılandırması gerekir. Bu nedenle EECU Monitoring ölçümü alınamıyor. Bu turda yeni GEE reduction/indirme yapılmadı ve EECU tüketilmedi; önceki pilotun workload bazlı EECU ölçümü bilinmiyor. Başka Google Cloud hizmeti etkinleştirilmedi ve yeni GEE sahnesi başlatılmadı.

## 9. Aday sürümler ve bütünlük

- Mekânsal aday: `releases/candidate-spatial-abcd-full-grid-20261206/`; durum `prepared-not-activated`, `database_published=false`. Manifest SHA-256 `727bd66fbeb3aba78b9c31351534f78b744bc3436aaa81a17521029bb3e89fc5`; snapshot SHA-256 `254ac4ad13abbcab873b1e84cbefa9da0ee912b64a03593b35ba9b29a6b2afd1`.
- Temporal Airflow adayı: `2026-12-05T22-40-00.128293+00-00-92435952`, yalnız aday; snapshot/manifest hash'leri yukarıda verilmiştir.
- Airflow no-change kanıt SHA-256 `ee08e905c064b25826cf885e0f8e427c9d1701beeae6d792815dd93cec5395d6`; failure/retry kanıt SHA-256 `5e86d7bb66559fe645537387761dd9e33c6b9cda0b9bd6752466bd4ee0fa13c2`.
- Spark 4.0.1/Pandas kıyas JSON SHA-256 4D8D41149394536F8397560B40713DE81AE795481364799BDBA4FD3706BA5C89.
- Proje kopyasında Git metadata'sı yok; GitHub push yapılmadı.

## 10. Tamamlanma durumu ve kalan zorunlu işler

**25 kabul senaryosu:** 24 tamamlandı, 1 kısmi (24/25, %96 yalnızca bu tanımlı senaryo kümesi). **A–K:** 4 tamamlandı (B, D, G, H), 7 kısmi (A, C, E, F, I, J, K). Özgün TÜBİTAK planı yok, resmi kapsam oranı belirlenemiyor. Kalan işler: GEE yetkisi ve EECU erişimi; yeni, daha önce görülmemiş dönem/şehir için kilitli kör bilimsel test; Airflow test DB migration/yayın entegrasyonu; tüm API/security ve erişilebilirlik uçları; başka geliştiricide tam temiz servis kurulumu.

Sunuma hazırlık: mevcut gerçek mekânsal/temporal sonuçların, örneklem kısıtlarının ve sürümlü adayların sunumu yapılabilir. Sistem bütünü dağıtıma hazır veya %100 tamamlanmış değildir. Negatif R²'ler, ortak örneklem kaybı, İstanbul sıcak hücre seçilimi, retrospective temporal değerlendirme ve eksik resmi plan açıkça belirtilmelidir.

Sonraki zorunlu adımlar:

1. Özgün TÜBİTAK planını getirip resmi gereksinim maddelerini ayrı izleme tablosuna bağla.
2. Google OAuth uygulama sahibi Monitoring kapsamını kayıtlı istemciye eklesin veya GEE-only yetkili istemci sağlasın; kullanıcı oturum açtıktan sonra yalnızca küçük bağlantı testi ve onaylanmış örnek kapsamı yürütülsün. Daha büyük GEE işinden önce kapsam/kota ayrıca onaylansın.
3. Kullanıcı/BT, Docker Desktop Linux engine pipe ve WSL erişimini düzeltince test Compose servislerini tekrar başlatıp API/PostGIS/Airflow/browser canlı testlerini yeniden koş.
4. Exact PySpark 4.0.1 benchmark bu çalışmada gerçek veride tamamlandı; büyük ölçek ölçümü ayrıca gerekir.
5. Yeni ve önceden incelenmemiş şehir/yıl testini önceden belirlenmiş protokolle; yalnız yeni GEE kapsamı ayrı onaylandıktan sonra gerçekleştir.
6. Model adayının üretim yayın/DB aktivasyonu ayrı güvenli sürümleme adımı olarak yapılmalı; bu çalışmada gerçekleştirilmedi.

Güncel 25 senaryo ve A–K matrisi: `FINAL_GEREKSINIM_MATRISI_2026-12-06.md`. Oturum devam kaydı: `PROJE_SON_GELISTIRME_DURUMU.md`.

## 11. Son doğrulama eki — 6 Aralık 2026

Bu ek, önceki son tekrar bilgilerini günceller. A–K durumu artık 4 tamamlandı (B, D, G, H), 7 kısmi (A, C, E, F, I, J, K). 25 kabul senaryosundan 24'ü tamamlandı, #25 temiz kurulum kısmi kaldı. Resmi TÜBİTAK planı kopyada yoktur; resmi kapsam oranı hesaplanamaz.

Bu çalışmada scripts/spatial_feature_importance.py, scripts/spatial_test_maps.py ve scripts/benchmark_spark_comparison.py eklendi. 48 kayıtlı spatial estimator için 408 betimleyici feature-importance satırı üretildi; bağımsız test satırı okunmadı, yeniden eğitim/model seçimi yapılmadı. Üç şehirde 400'er hücrelik observed/predicted/residual haritaları çıkarıldı. Bunlar daha önce incelenmiş 2024–2025 test dönemidir, yeni kör test değildir. İstanbul'da en sıcak %10 içinde ortak örneklem dışı kalma oranı %17,32.

PySpark/Spark 4.0.1 gerçek 19.600 satırla çalıştırıldı; 24 il-yıl agregasyonu Pandas ile 1e-9 toleransında eşleşti, en büyük fark 5,3290705182007514e-14. Karşılaştırma JSON'u results/verification/pyspark4-clean-20261206/comparison.json içindedir.

web/src/Province.tsx ve web/src/style.css mobil tablo taşmasını düzeltti. Playwright Chromium 141.0.7390.37 ile offline gerçek candidate snapshot smoke testi geçti: 81 il, A/B/C/D paneli, iki harita, 390 px viewport/390 px scroll, sıfır dış istek ve sıfır page error. Canlı API suite'i bu son clean koşuda tekrar edilmedi; önceki 10/10 live koşu tarihsel kanıttır.

Temiz kopyada Python 70 test (69 geçti, 1 platform skip), Ruff, .NET 8/8, TypeScript/Vite build geçti. npm audit sıfır açık; pip 26.2 sonrası main/Airflow pip-audit bilinen açık bulmadı. setup.ps1 parser'dan geçti fakat RemoteSigned + NotSigned + Zone.Identifier sebebiyle çalıştırılmadı. Docker pipe permission denied, WSL E_ACCESSDENIED; Airflow Windows CLI fcntl modülünde durdu. Önceki Compose/PostGIS/API/Airflow live testleri ayrı koşulardır.

Bu turda yeni GEE reduction/indirme yapılmadı; EECU tüketimi 0. OAuth hatası tekrarlanmadı. Aday yayınlanmadı, GitHub'a push ve veri silme yapılmadı.

## 12. v7 staging devamı — 11 Aralık 2026

Bu ek, 10–11 Aralık yerel staging devamını kaydeder. Önceki 49 Landsat sahnesi, 19.600 hücre, 9.690 ortak A/B/C/D satırı, modeller ve deney skorları korunmuştur; bu oturumda C/D yeniden eğitilmedi veya yeniden ölçülmedi.

### Airflow hesabı, hata giderme ve çalışma sonucu

Airflow yönetici parolası yerel gizli girişle güncellendi; parola değeri terminale veya rapora yazılmadı. İlk `yayin_adayi` denemesi npm önbelleğinin salt-okunur Earth Engine kimlik bilgisi bağlamasına yönelmesi nedeniyle `EACCES` ile durdu. Staging Compose dosyasında npm önbelleği `/tmp/npm-cache` konumuna taşındı. Sonraki deneme, parola sıfırlama yardımcısının `scripts/*.py` girdi parmak izini değiştirdiğini gösterdi. Yardımcı `support/airflow/` altına taşındı ve adayın kaydedilmiş girdi hash'leriyle yeniden karşılaştırması eşleşti. Yalnızca başarısız `yayin_adayi` görevi temizlenip tekrar çalıştırıldı; DAG `v7-staging-statusfix2-20261211` 5/5 görevle başarılı bitti. Önceki görevler ve GEE adımı yeniden çalıştırılmadı.

### MODIS adayı ve yayın kapısı

İzin verilen sınırdaki tek gerçek dönem kontrolü `MODIS/061/MOD11A2` üzerinde 2026-01-09 tarihini yeni dönem olarak buldu (önceki yerel son tarih 2026-01-01; sorgu sınırı bir dönem). Aday arşiv 81 ilde 27.786 satır, 27.248 geçerli LST ve 538 eksik/QA-maskeli gözlem içeriyor. Son dönemde 69 ilde geçerli gözlem, 12 ilde QA nedeniyle eksik değer var. Yeni CSV SHA-256 `5c8305efcaa45df6b91ed9dbfb2fb05f3897a6415efbf555f5e2020b619ff6df`; hazırlanmış manifest SHA-256 `37ce1aabcdaadfc76afec2ba6d417e5a571bfc3978c22b7f9390c48a262021c8`; snapshot SHA-256 `6a542d756711b417376284124fa5831270e20db58891e5ddf980f3c461f07b2b`. Özet sayımlar `work/airflow-live-evidence-20261211/staging-candidate-summary.json` içindedir.

Hazırlanan sürüm `2026-12-10T22-06-37.414016+00-00-fe9515b0`; `prepared` durumundadır. Model yeniden eğitilmedi. Dondurulmuş LSTM ve XGBoost ile 648 aday tahmin üretildi (81 il × 2 model × 4 ufuk); 648/648 satır `publishable=false`, `verification_status=unverified_forecast`. Tahmin kaynak tarihi 2026-01-01–2026-01-09, hedef tarih 2026-01-09–2026-02-10 olup güncel değildir; bu çıktılar doğrulanmış tahmin başarısı olarak sunulamaz. Adayın aktif sürüme geçişi kalite/yayın kapısında reddedildi. Aktif sürüm `2026-11-22T23-09-56.674884+00-00-6092fc63` olarak kaldı; adayın tahminleri gerçek gözlem veya yayınlanabilir tahmin olarak gösterilmedi.

Canary kaydı iki GEE metadata isteği olduğunu, EECU'nun ölçülmediğini açıkça belirtiyor. Cloud Monitoring `monitoring.read` yetkisi önceki `restricted_client` engelinde kaldığından kota tüketimi doğrulanamadı. İlk Python test çağrısında ortamın `LST_MODIS_SOURCE=earth_engine` değeri birkaç mocked testin metadata algılama koluna yönelmesine yol açtı; büyük sorgu, reduction veya export başlatılmadı. Nihai test tekrarında `LST_MODIS_SOURCE=planetary_computer` açıkça seçildi ve testler GEE yolundan yalıtıldı. İlk denemenin EECU kullanımı ölçülemedi; sıfır olduğu iddia edilmemektedir.

### PostGIS/API kabulü ve otomasyon sınırı

İzole `lst_v7_staging` veritabanında aynı mevcut snapshot'ın `staging-acceptance-only` kopyasıyla aday geçişi, beş gerçek API yolu (`/api/atlas`, `/api/iller`, `/api/iller/Antalya`, `/api/konum`, `/api/tahmin-katmani`), geçersiz adayın reddi, yinelenen kimliğin reddi ve önceki aktif sürüme rollback doğrulandı. Test sonunda aktif kimlik önceki sürüme döndü; yeni MODIS adayı API'ye aktive edilmedi. API `/health` ve Airflow `/api/v2/monitor/health` yanıtları 200 oldu.

Airflow DAG kayıtlı ve `is_paused=false`, ancak `LST_AIRFLOW_SCHEDULE` boş olduğundan periyodik zamanlayıcı yoktur; iş manuel tetiklemelidir. Günlük 06:00 UTC zamanlaması açılmadı: gerçek yeni aday taze/yayınlanabilir tahmin kapısını geçmedi ve yeni adayla PostGIS/API uçtan uca aktivasyon tamamlanmadı. Yeni veri olmadan yeniden indirme veya işlem başlatılmadı. Üretim veritabanı, kamuya açık HTTPS yayını ve aktif sürüm değiştirilmedi.

### Yedekleme düzeltmesi ve doğrulaması

Staging yedekleme hizmetindeki Compose komutu YAML'den yalnız `umask 077` olarak ayrıştırılıyordu; tam shell betiği tek bir komut argümanı olacak şekilde düzeltildi. Staging parola dosyasının CRLF satır sonları saptandı; parola ekrana çıkarılmadan `CR/LF` temizliği shell içinde yapıldı. İzole PostGIS veritabanından [doğrulanmış custom-format dump](C:/Users/bayra/Documents/Codex/lst-v7-staging-backups-20261211/lst-v7-staging-20261210T225353Z.dump) alındı: 1.575.851 bayt, SHA-256 `3f971592305480316d6a41f5a168dc8e855a92a5848e85e54f5ac3a15650d5ee`; sidecar hash eşleşti ve `pg_restore --list` 36 katalog girdisini okuyabildi. İlk hatalı parola denemesinden kalan sıfır baytlık dosya silinmeyip `.failed-incomplete` adıyla korundu. Tam restore provasında ilk hedef DB'de önceden kurulu PostGIS ile çakışma ve sonraki denemelerde PostGIS imajının geçici init sunucusunu `pg_isready`'nin fazla erken yakalaması görüldü. Test, imajın init tamamlanma işaretini bekleyip `template0` tabanlı boş DB'ye restore edecek şekilde düzeltildi. Son tam `pg_restore` başarıyla tamamlandı: 41 kullanıcı tablosu, 21.834.899 bayt veritabanı, PostGIS 3.5.2. Kaynak staging veritabanı değiştirilmedi; hedef ağsız geçici konteyner test sonunda kaldırıldı. Kanıt `staging-backup-restore.txt`; önceki hata günlükleri de denetim izi olarak korundu. Kamuya açılmadan önce şifreli dış-yedek ve periyodik restore provası hâlâ gerekir.

### Tekrar testleri ve kanıtlar

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Airflow veri güncelleme DAG'i | 5/5 görev başarılı; `yayin_adayi` üçüncü denemede tamamlandı | `work/airflow-live-evidence-20261211/airflow-dags-final.txt` |
| Airflow görev kayıtları / canlı sağlık | Beş görev `success`; API ve Airflow sağlık yolları 200 | `airflow-task-states-final.txt`, `healthchecks-final.json` |
| Aday metadata özeti | Dönem, il/LST sayımları, tahmin yayın durumu ve manifest/snapshot hash'leri kaydedildi | `staging-candidate-summary.json` |
| Python | 89 geçti, 1 atlandı; atlanan test Windows'a özel fallback, Linux Airflow konteynerinde uygulanmıyor | `work/airflow-live-evidence-20261211/python-tests-final.log` |
| .NET API | 8/8 geçti | `work/airflow-live-evidence-20261211/dotnet-tests-final.log` |
| React/TypeScript | `tsc --noEmit` ve Vite production build geçti | `work/airflow-live-evidence-20261211/web-build-final.log` |
| Playwright | 10 geçti, 2 atlandı, 0 beklenmeyen hata; atlananlar ayrı gerçek 49-sahne provenance ve live-status kapılarıdır | `work/airflow-live-evidence-20261211/playwright-report-final.json` |
| Staging PostGIS/API geçişi | test kopyası öncesi, test sırasında ve rollback sonrasında beş yol da başarılı; geçersiz ve duplicate adaylar reddedildi | `work/airflow-live-evidence-20261211/staging-acceptance-existing-release.json` |
| Staging yedeği/restore | Dump SHA-256 sidecar ve 36 öğeli katalog kontrolü geçti; ağsız geçici tam restore 41 tabloyla ve PostGIS 3.5.2 üzerinde geçti | `staging-backup-integrity.txt`, `staging-backup-restore.txt` |

Çalışma kodu ve kanıt hash'leri `work/airflow-live-evidence-20261211/SHA256SUMS.txt` dosyasındadır. Runtime değişiklikleri yalnız staging Compose/npm önbelleği ve staging backup servisini kapsar. Reset yardımcısı girdi parmak izine girmeyen `support/airflow/` konumuna alındı; güvenli retry testi gerçek `isolated_pipeline.report` sınırını patch eder ve hata manifestini `failures/detect-*.json` biçiminde doğrular. Bilimsel veri, model ve sonuç dosyaları değiştirilmedi.

### Güncel karar ve kalan işler

- **Gerçek bir yeni MODIS dönemi tespit edildi ve staging adayına işlendi:** Evet; bir dönem, 81 il sınırı.
- **Airflow manuel staging hattı:** Evet; kaynak algılama, aday, kalite, dondurulmuş model değerlendirmesi ve hazırlama görevleri tamamlandı.
- **Yeni dönem aktif PostGIS/API'ye güvenli biçimde yayımlandı:** Hayır; 648 tahminin tamamı eski ve doğrulanmamış olduğundan yayın kapısı doğru biçimde engelledi.
- **Periyodik staging otomasyonu:** Hayır; zamanlama boş/manual-only.
- **React ve API gerçek staging verisi:** Mevcut aktif sürüm için kabul yolları ve UI senaryoları geçti; yeni MODIS adayı canlı API'ye geçirilmedi.
- **A/B/C/D:** Önceki 49-sahne bilimsel sonuçları ve sınırları korundu; bu tur yeni mekânsal C/D sonucu üretmedi.
- **İnternet yayını ve üretim:** Yapılmadı; HTTPS, uzaktan yedek ve operasyonel güvenlik incelemesi tamamlanmalı.

Öncelikli devam adımları: MODIS kaynağındaki en yeni gerçek dönemi yeniden kontrol etmeden otomatik yeniden indirme yapmamak; güncel/taze gözlem yoksa aday yayınını engellemeye devam etmek; monitoring yetki engelini Google OAuth istemci sahibinin çözmesi; iki Playwright provenance/status kapısını uygun gerçek veri onayıyla çalıştırmak; şifreli dış-yedek ve periyodik restore provası hazırlamak; ancak taze aday gerçek API akışını geçtikten sonra staging 06:00 UTC zamanlamasını değerlendirmek. Özgün TÜBİTAK planı bu checkout'ta hâlâ bulunmadığından resmi kapsam oranı hesaplanamaz.

## 13. v7 staging mekânsal sonuçların canlı API/UI entegrasyonu — 11 Aralık 2026

### Bilimsel sonuçların korunması ve anlamı

Önceki raporlardaki “v6'da C/D sonucu yok” ifadesi, v6 çalışmasında yeni C/D eğitimi veya skoru üretilmediği anlamına gelir; önceden üretilmiş 49-sahne sonuçlarının kaybolduğu ya da geçersiz olduğu anlamına gelmez. Kaynak deney paketi `results/spatial-experiments/gee49-abcd-20261205-v1/`, hazırlanan mekânsal kaynak snapshot `releases/candidate-spatial-abcd-full-grid-20261206/` içindedir. Paket manifestindeki 63 dosyanın SHA-256 değerleri ve kaynak dataset/cohort/audit kayıtları kontrol edildi.

Yeni staging snapshot'ı `releases/candidate-v7-spatial-ui-merge-20261211/` mevcut snapshot'tan türetildi. Bu ek yalnızca `release.spatial_cell_map` ile Antalya, Erzurum ve İstanbul'un `spatialExperiments`/`experimentCells` alanlarını aldı; temel sürümün tahminleri, skorları, tarihçeleri, 81 il sınırı ve eski hücre alanlarının tamamı yapısal karşılaştırmayla aynı kaldı. Mekânsal sonuçlar yeniden eğitilmedi veya yeniden skorlanmadı.

Önemli örneklem notu: 9.690, 49-sahne/üç-il verisinin **tek ortak tam-vaka cohort** büyüklüğüdür; her il için ayrı 9.690 satır demek değildir. İl/model/grup test `n` değerleri kendi skor satırlarındadır. 2.848 benzersiz held-out test anahtarı ayrı bir sayım birimidir; 9.690 veri satırıyla karıştırılmamıştır. A/B/C/D karşılaştırması aynı ortak cohort üzerindeki önceden hesaplanmış sonuçları gösterir.

Yeni adayın ilk manifestinde `common_complete_case_rows_per_city` alan etiketi yanlışlıkla “il başına” izlenimi verdi. Manifest değiştirilmedi; hash'i kayda alındı ve `work/airflow-live-evidence-20261211/spatial-ui-manifest-correction.json` dosyasında 9.690'ın ortak cohort olduğu açıklandı. Yeni hazırlama betiği doğru `shared_common_complete_case_rows` alanını kullanır.

### İzole staging aktivasyonu ve canlı ürün testleri

Yeni snapshot SHA-256 `f3acc756e5f3f599925eaae1085bc36aaa3d27a706ee9b1422c3518510db7679`; eklenmiş staging sürüm kimliği `v7-staging-spatial-ui-merge-20261211-01` oldu. Staging DB'de önceki aktif sürüm `2026-11-22T23-09-56.674884+00-00-6092fc63` korunarak rollback provası yapıldı. API beş temel yolu (`/api/atlas`, `/api/iller`, `/api/iller/Antalya`, `/api/konum`, `/api/tahmin-katmani`) önce, yeni aday sırasında ve rollback sonrasında geçerli yanıt verdi. Geçersiz snapshot ve yinelenen release kimliği reddedildi. Rollback'ten sonra yalnızca mekânsal ek içeren aynı sürüm staging'e geri alındı ve UI doğrulaması için orada aktif bırakıldı; eski release kaydı korunuyor.

Canlı staging API Antalya'da 6.400, Erzurum'da 6.400, İstanbul'da 6.800 hücre kaydı; her il payload'ında 20 A/B/C/D grup-model skor satırı ve aynı deney/cohort sürüm kimliğini döndürdü. Tam suite Playwright **12/12 geçti**. Bu sonuç, var olan bilimsel metriklerin gerçek API'den React'e eriştiğini doğrular; yeni bilimsel doğrulama veya kör test oluşturmaz.

Son tekrarlar: .NET **8/8**; React `tsc --noEmit` ve Vite production build geçti. Airflow araştırma yorumlayıcısında `pytest` kurulu olmadığından `pytest` komutu başlatılamadı; onun yerine standart runner'da 87 test geçti, 1 Linux platform testi atlandı ve unittest'in keşfetmediği iki pytest biçimli fonksiyon doğrudan çalıştırılıp geçti. Böylece toplam test kapsamı **89 geçti / 1 platform atlandı** oldu. Kanıtlar `python-unittest-spatial-ui-final.log`, `python-pytest-style-final.log`, `dotnet-tests-spatial-ui-final.log`, `web-build-spatial-ui-final.log` ve `playwright-spatial-ui-final.json` dosyalarındadır.

Airflow kullanıcı adı `admin` olarak yerel SimpleAuthManager ayarından doğrulandı. Kullanıcının gizli terminalde belirlediği parola rapora alınmadı; yalnız Airflow konteyneri yeniden başlatıldı. Restart sonrası metadatabase, scheduler, triggerer ve DAG processor sağlıklı; eski manuel DAG run'ı 5/5 başarılı görev durumunda kaldı. Zamanlama hâlâ boş/manual-only.

### Güncel aktiflik ve sınırlar

- Staging'de aktif olan sürüm yalnızca mevcut temporal baseline'a önceden hesaplanmış A/B/C/D mekânsal gösterimini ekler. Yeni MODIS adayı `2026-12-10T22-06-37.414016+00-00-fe9515b0` hâlâ `prepared`, eski/doğrulanmamış tahminler nedeniyle aktif değildir.
- Otomatik günlük Airflow zamanlaması açılmadı; yeni GEE sorgusu/export/reduction yapılmadı; EECU tüketimi ölçülmedi ve bilinmiyor.
- Üretim DB, dış ağ/HTTPS yayını ve kullanıcıya açık sürüm değiştirilmedi; GitHub'a push yapılmadı.
- 2024–2025 mekânsal test dönemi önceki analizlerde görüldüğünden sonuçlar keşifseldir, yeni kör test değildir. İstanbul'un en sıcak %10 hedef hücrelerinin %17,32'sinin ortak örneklem dışında kalması seçilim yanlılığı riskini sürdürür.
- Özgün TÜBİTAK planı checkout'ta yoktur; resmi plana göre tamamlanma yüzdesi hesaplanamaz.

Aktivasyon, API kapsamı ve rollback kanıtı `work/airflow-live-evidence-20261211/staging-spatial-ui-activation.json`; live Playwright raporu aynı klasörde `playwright-spatial-ui-final.json` içindedir. Kaynak manifest, snapshot ve test dosyalarının son hash listesi `SHA256SUMS.txt` altında yenilenmiştir.

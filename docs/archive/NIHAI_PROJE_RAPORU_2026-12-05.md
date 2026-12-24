> **Tarihsel kopya.** Bu metin 5 Aralık 2026 durumunu anlatır. Güncel belge: [NIHAI_PROJE_RAPORU.md](../NIHAI_PROJE_RAPORU.md).

> **Güncel durum notu (5 Aralık 2026, ikinci geliştirme aşaması):** Bu ilk denetim metni tarihsel kayıttır. Güncel tamamlama, gereksinim matrisi, test ve geliştirme durumu için PROJE_100_TAMAMLANMA_RAPORU.md, FINAL_GEREKSINIM_MATRISI.md, TEST_SONUCLARI_NIHAI.md ve GELISTIRME_ILERI_DURUM.md belgelerini kullanın.

# Türkiye LST Bitirme Projesi — Nihai Denetim Raporu

**Tarih:** 5 Aralık 2026  
**Denetlenen kök:** C:\Users\bayra\Desktop\Bitirme_Projesi_Denetim_2026_11_30  
**Genel karar:** Proje; gerçek MODIS verisi, kayıtlı zamansal modeller, API, arayüz ve araştırma kodu içeren çalışan bir prototip. Uygulanabilir testlerin çoğu geçti. Bununla birlikte mekânsal XGBoost modelleri bu Windows ortamında yeniden yüklenemedi; MODIS arşivinde dönem boşlukları var; GEE C/D ve canlı PostGIS/Docker çalışması doğrulanmadı. Proje, bilimsel sınırlamalarıyla sunulabilir; tamamlanmış ülke geneli 300 m harita veya üretim sistemi olarak sunulamaz.

## Kapsam ve kanıt

İlk olarak klasör kökü doğrulandı, sonra proje üzerinde değişiklik yapılmadan 22.327 dosya / 1.270.829.029 bayt yedek alındı ve SHA-256 ile dosya kümesi doğrulandı. 507 mevcut kaynak/belge dosyasının yedekle hash karşılaştırması eşleşti. Bu denetim proje kodu, veri CSV’leri veya model ağırlıklarını değiştirmedi.

Kopyada .git bulunmadığından güncel git status, dal, HEAD veya diff raporlanamaz. Eski belgelerde yazılı commit/dal bilgileri tarihsel kanıttır. İlk bulgular docs/PROJE_ILK_DENETIM.md; ayrıntılı veri, model, güvenlik ve test kayıtları bu raporun yanındaki belgelerde yer alır.

## Bilimsel değerlendirme

### Zamansal modeller

Kayıtlı modellerin eğitim veri bitişi 2022. LSTM ve XGBoost, 2024–2025 arşivi ve 2026-11-17’ye kadar gelen gözlem adayı üzerinde yeniden değerlendirildi. Ağırlıklar değiştirilmedi; eğitim yapılmadı. Model yükleme ve tekrar tahmin tutarlılığı test edildi.

| Dönem/örneklem | LSTM pooled RMSE | Seasonal Naive pooled RMSE | XGBoost pooled RMSE | Not |
|---|---:|---:|---:|---|
| 2024–2025, üç-model ortak, n=21.940/model | 4,2301 °C | 4,8517 °C | 4,6274 °C | 81 il × 4 ufuk; dönem 09.01.2024–27.12.2025 |
| 2024–2025, LSTM/XGBoost eşleşmiş, n=22.919/model | 4,2507 °C | — | 4,6313 °C | Seasonal Naive referansı olmayan örnekler dahil değildir |
| 2026, üç-model ortak, n=7.156/model | 6,2646 °C | 6,1386 °C | 5,2995 °C | Ortak hedef dönemi 01.01–26.06.2026 |
| 2026, LSTM/XGBoost eşleşmiş, n=12.980/model | 5,4004 °C | — | 5,0869 °C | Hedefler 01.01–17.11.2026; gözlem sonrası retrospektif değerlendirme |
| 2026, Naive referansı olmayan, n=5.824/model | 4,0961 °C | — | 4,8129 °C | Ayrı alt örneklem; genel üstünlük kanıtı değildir |

2024–2025 ortak örneklemde LSTM düşük hata verdi; 2026 ana eşleşmiş örnekleminde XGBoost düşük hata verdi. Farklı dönem ve eksik Seasonal Naive referanslı alt örneklemler tek bir “genel en iyi model” sonucuna birleştirilmemelidir. 2026 verisi 17 Kasım’da bittiği ve artık geçmiş olduğu için bu değerlendirme canlı ileri tahmin kanıtı değildir.

2025 arşivinde 18 sekiz günlük dönem eksik. Seasonal Naive 46 dönem geriye bakar; eksik geçmiş ölçüm referansı engeller. Önceki ortak maske Naive referansını diğer modellere de zorunlu tutarak 2026 kıyasını 26 Haziran’da bitiriyordu. Güncel değerlendirme kohortları ayırıyor: üç model ortak 26 Haziran’a, LSTM/XGBoost çifti 17 Kasım’a kadar sürüyor. Gerçek ölçüm veya referans uydurulmadı.

### n=46 ve n=65 örneklemleri

Eski raporlardaki n=46/n=65 değerleri ayrı örneklemlerdir. n=46, İstanbul nokta MODIS serisinde uni/common/multi gruplarının h=1–3 hedeflerinde (09.01.2024–19.12.2025, 23 hedef/yıl); h=4’te n=44 ve son hedef 30.09.2025’tir. 63 geçerli nokta ölçümünden 15–16 Seasonal Naive referansı ve 1–3 son-dört-girdi desteği eksikliği nedeniyle bu büyüklük kalır. n=65 ise province il-ortalaması grubunda 25 farklı il-ufuk hücresinde, üç modelin her biri için görülür. İstanbul h=2 örneğinde 72 geçerli hedeften 5 referans ve 2 yakın dönem giriş eksikliği çıkar; kalan hedefler 09.01.2024–27.12.2025 aralığındadır. 25 il/ufuk ve tarih aralıkları MODEL_DOGRULAMA.md’de listelenmiştir. Bu iki n değeri aynı kapsamı ölçmediği için doğrudan eşitlenemez.
2026 Erzurum h=4 Ocak–Şubat diliminde 8 hedefte LSTM RMSE=13,7519 °C ve bias=+12,8985 °C; XGBoost RMSE=13,3815 °C ve bias=+11,8073 °C. Bu kış fazla tahmini iki modelde de görülüyor. Nedensel kök neden bu denetimde kanıtlanmadı.

### Mekânsal modeller ve negatif R²

Çok yıllı kaydedilmiş bölünme eğitimde 2018–2023, testte 2024–2025 ve tutulan ilin eğitim illerinden ayrılması şeklindedir. A grubunda NDVI/NDBI; B’de bunlara ek rakım/eğim kullanılır. Önceki kayıt Antalya B XGBoost için n=971, RMSE=8,04295 °C, R²=−0,04357; Mean eğitim ortalaması referansı için RMSE=8,99685 °C verir.

Negatif R², hata kareleri toplamının test gözlemlerinin kendi ortalamasını tahmin eden ölçüte göre daha yüksek olduğunu belirtir. Mean modeli eğitim ortalamasını kullandığı için bu iki karşılaştırma farklıdır; modelin bu referans RMSE’sini geçmesiyle negatif test R² çelişmez. Tutulan şehir/yıl dağılımı kayması olasıdır, ancak verideki belirli bir nedensel kaynak doğrulanmadı.

Güncel yeniden oynatımda dört mekânsal XGBoost joblib dosyası açılamadı ve XGBoosterUnserializeFromBuffer / input stream corrupted hatası verdi. Dosya SHA’ları eski doğrulama tablosuyla aynı. Bu nedenle kaydedilmiş mekânsal skorlar tarihsel sonuçtur; bugünkü Windows ortamında modelden üretilmiş teyitli sonuç değildir. XGBoost dokümantasyonuna göre JSON/UBJSON model formatları için geri uyumluluk vardır; pickle/joblib bellek anlık görüntüleri sürümler arasında kararlı değildir. Tam artefakt üretim sürümü bilinmediği için neden sürüm/platform uyumsuzluğu olarak kesinleştirilemedi. Model yükleme hatası P1’dir.

## Veri ve uzaktan algılama

- 2026 MODIS adayı: 81 il × 41 dönem = 3.321 kayıt; 3.245 geçerli LST. İl başına geçerli değer dağılımı 36–41 olduğundan “her ilde 39 geçerli gözlem” doğru değildir.
- 2018–2025 il arşivi: 27.624 satır, 81 il, 342 benzersiz dönem. Dönem sayıları 2018–2021 ve 2024’te 46; 2022’de 40; 2023’te 44; 2025’te 28. Boşluklar başka gerçek kaynakla tamamlanmadı.
- Nokta serisi MODIS 2003–2025 ve üç konumla sınırlı. Çok değişkenli deneyde NDVI/NDBI ve ERA5-Land yeniden analizi kullanımı dokümante edilmiş; geçmiş yeniden analiz, gelecekteki erişilebilir tahmin olarak sunulamaz.
- MOD11A2.061 için LST Kelvin ve 0,02 ölçek, yaklaşık 1 km/8 gün olarak resmî katalogla karşılaştırıldı. QC, ürün bitleriyle uygulanıyor; tüm tarihsel ham karoları yeniden işleme bu oturumda yapılmadı. [MOD11A2 katalog](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2)
- Mevcut Landsat tek sahne pilotlarında Antalya 255/400 ve Erzurum 393/400 geçerli LST hücresi var. 2023 İstanbul için 389/400 sayısı eski kaynak kataloğu/sonuç dosyalarında mevcut fakat bu kopyada kaynak CSV yok; ham veriyle yeniden sayılmadı.
- Landsat ST dönüşümü resmî DN × 0,00341802 + 149 K. 30 m ürün ızgarasına örneklenmiş olsa da Landsat 8/9 termal sensörün doğal çözünürlüğü 100 m olup 30 m’ye yeniden örneklenir. Seçili 300 m hücreler tüm Türkiye haritası değildir. [USGS sıcaklık ölçeği](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature), [USGS çözünürlük](https://www.usgs.gov/faqs/what-are-band-designations-landsat-satellites)
- GEE Dynamic World/ERA5-Land C/D aktarımı yok. Proje kimliği ve yetki verilmediğinden bu deneyler erişim bekliyor. Dynamic World 10 m olsa da C verisi yok; ERA5-Land doğal ızgarası yaklaşık 11 km’dir ve 300 m gerçek çözünürlük sağlamaz. [Dynamic World](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1), [ERA5-Land](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR)

Veri kalitesi ve sınırlamaları docs/VERI_KALITESI.md içinde ayrıntılıdır.

## Uygulama ve altyapı

| Katman | Bulgular |
|---|---|
| Backend | ASP.NET API testleri 6/6 geçti. Koordinat doğrulaması, DB’siz liveness ve erişilemeyen DB için kontrollü 503 testi var. Bu, canlı PostgreSQL/PostGIS doğrulaması değildir. |
| Frontend | TypeScript/Vite üretim derlemesi geçti. Playwright 7/7 yerel snapshot API fikstürüyle geçti. Tarayıcı/API/DB gerçek dağıtım entegrasyonu bu koşuda çalışmadı. |
| PostgreSQL/PostGIS | Şema/Compose kaynakları var; gerçek DB, migration veya spatial index çalışma testi yapılmadı. Kullanıcı DB’sine dokunulmadı. |
| Spark | Gerçek veri ve Pandas/Spark karşılaştırma çıktıları eski kanıt klasöründe var. Bu oturumda Spark benchmarkı ve kaynak kullanımı tekrar ölçülmedi. |
| Airflow | DAG, bağımlılık ve eski kabul testi kanıtları mevcut. Bu Windows oturumunda Linux/WSL gerektiren bir test atlandı; scheduler/worker canlı çalıştırılmadı. |
| Docker | Docker CLI var, Docker Desktop Linux engine erişilemiyor. Araştırma Compose YAML statik kontrolü geçti; ana Compose LST_DB_PASSWORD olmadan çözümlenemedi. İmaj build, up, volume veya imaj taraması yok. |
| CI | Workflow dosyası incelendi; uzak GitHub Actions koşusu yok. Kopyada Git metadata’sı bulunmadığından branch/clean durumu belirlenemedi. |
| GEE | Yetkili proje/hesap yok; C/D veri işi yok. |
| Yeniden kurulum | Sabit Python bağımlılıkları ayrı venv’de geçti; frontend build ve .NET testleri çalıştı. Projenin kendi .venv’i bozuk. Docker, PostGIS gizli ayarları ve GEE yetkisi olmadan uçtan uca kurulum doğrulanmış sayılamaz. |

## Güvenlik, değişiklik ve testler

- npm audit, iki NuGet proje taraması ve Python 76 paket taraması sıfır bilinen açık verdi. Airflow 132 sabit paket taraması da sıfır bilinen açık verdi. Geçici denetim venv’inde saptanan pip advisory’leri pip 26.3 ile giderildi; proje bağımlılık dosyası değişmedi.
- Anahtar/token örüntü taramasında bulgu ve .env dosyası bulunmadı. Tarama heuristic’tir; güncel Git geçmişi yoktur.
- CI’daki seçili kritik Ruff kuralları geçti. Geniş varsayılan biçim taraması 494 E701/E702 uyarısı üretti; CI bunları seçmiyor.
- Python testleri 45 toplam: 44 başarılı, 1 platform testi atlandı. .NET 6/6; Playwright 7/7. Toplam 57 başarılı, 1 atlanan, 0 başarısız test.
- Oluşturulan yedi belge: PROJE_ILK_DENETIM, MODEL_DOGRULAMA, VERI_KALITESI, GUVENLIK_DENETIMI, TEST_SONUCLARI, DUZELTME_GUNLUGU, NIHAI_PROJE_RAPORU.
- Ürün kodu, bilimsel veri ve model ağırlıkları değiştirilmedi. Eğitim, GEE işi, gerçek DB/volume işlemi ve GitHub push yapılmadı. Değişiklik listesi docs/DUZELTME_GUNLUGU.md’dedir.

## 25 denetim sorusunun yanıtı

| No | Soru | Yanıt ve durum |
|---:|---|---|
| 1 | Başlangıçta hangi özellikler çalışıyordu? | **DOĞRULANDI:** MODIS dönem/doğrulama kodu, kayıtlı zamansal modeller, ASP.NET API sözleşme testleri ve React arayüzü vardı. Python testleri, API testleri, web derlemesi ve yerel fikstürlü UI testi geçti. |
| 2 | Neler kısmen tamamlanmıştı? | **KISMEN DOĞRULANDI:** Zamansal model araştırması ve 81 ilde 2026’ya uzanan MODIS serisi; birkaç şehir ve tarihle sınırlı Landsat/Sentinel mekânsal deney; API/DB/arayüz kaynakları. |
| 3 | Neler yapılmamıştı? | **ERİŞİM BEKLİYOR:** GEE C/D verileri ve bütün ülke 300 m Landsat haritası. **ÇALIŞTIRILAMADI:** Canlı PostGIS/Docker dağıtımı ve uzak CI. |
| 4 | Hangi hatalar bulundu? | **BAŞARISIZ:** Dört mekânsal XGBoost joblib yüklemesi. **KISMEN DOĞRULANDI:** 2025 arşivinde 18, 2022’de 6, 2023’te 2 dönem yok; İstanbul 389/400 ham CSV’si yok. Proje .venv’i bozuk; Git metadata yok. |
| 5 | Hangi hatalar giderildi? | **DÜZELTİLDİ VE TEST EDİLDİ:** Altı pip uyarısı yalnızca geçici audit venv’inde pip 26.3’e yükseltilerek giderildi. **KODDA BU TUR DEĞİŞİKLİK YOK:** Kohort/Naive ve API güvenli kontrolleri proje kopyasında zaten bulunuyor ve test edildi. |
| 6 | Hangi dosyalar değiştirildi? | **DOĞRULANDI:** Yedi yeni docs raporu. Ürün kodu, CSV, model ağırlığı ve requirements değişmedi. Derleme klasörlerine yerel geçici çıktılar üretildi. |
| 7 | Yeni özellik eklendi mi? | Ürün özelliği eklenmedi. Denetim, veri kalite, model doğrulama, güvenlik, test, değişiklik ve final raporu eklendi. |
| 8 | Hangi testler çalıştı? | Python 45 (44 geçti, 1 atlandı), .NET 6/6, Playwright 7/7; kritik Ruff, iki zamansal tekrar ve güvenlik taramaları. Tam komutlar TEST_SONUCLARI.md’de. |
| 9 | Hangi modeller tekrar değerlendirildi? | **DOĞRULANDI:** Zamansal LSTM ve XGBoost, 2024–2025 ve 2026 gerçek gözlem CSV’lerinde; Seasonal Naive ortak örneklemde. **BAŞARISIZ:** Mekânsal XGBoost artefaktları açılamadığı için tekrar tahmin edilemedi. Eğitim yok. |
| 10 | Performans nasıl değişti? | Ağırlıklar değişmedi; performans iddiası güncellenmedi, tekrar üretim ölçüldü. 2024–25 ortakta LSTM düşük RMSE (4,230 °C), 2026 eşleşmişte XGBoost düşük RMSE (5,087 °C). Kohortlar ayrıdır. |
| 11 | Negatif R² neden? | Antalya B kaydında R²=−0,0436, test örneklemi ortalamasını tahmin etmeye göre SSE’nin yüksek olduğunu gösterir. Eğitim Mean referansından düşük RMSE ile çelişmez; test ortalaması ve eğitim ortalaması farklıdır. Nedensel özellik kayması kanıtlanmadı. |
| 12 | Seasonal Naive referansı neden eksik? | **DOĞRULANDI:** 46 dönem geriye bakışın gerektirdiği 2025 ölçümlerinden 18’i arşivde yok. Naive’siz hedefler ayrı değerlendiriliyor; boş gözlem doldurulmadı. |
| 13 | 2024–25 bağımsız testleri güvenilir mi? | **KISMEN DOĞRULANDI:** Eğitim bitişi 2022, hedefler 2024–25; zamansal ayırım uygundur. Ancak eski model geliştirme/denetiminden sonra tekrar analiz edildiği için artık kör yeni doğrulama değildir; 2025 veri boşlukları da vardır. |
| 14 | 2026 arşiv ve ileri tahmin ayrımı doğru mu? | **DOĞRULANDI:** 2026 hedefleri 17 Kasım’a kadar gerçekleşmiş gözlemlerle retrospektif değerlendirildi. 5 Aralık itibarıyla ileri tahmin değil; model eğitim yılı 2022, model dosya tarihi farklıdır. |
| 15 | Landsat 300 m analiz doğru mu? | **KISMEN DOĞRULANDI:** Seçili 300 m hücre örnekleri ve maske oranları tutarlı; ürün pikseli 30 m’ye örneklenmiştir, termal doğal ölçüm 100 m’dir. Tam il/ülke rasteri değil. İstanbul 389 sayımı ham CSV yokluğunda doğrulanmadı. |
| 16 | MODIS piksel ve il ortalamaları doğru mu? | **KISMEN DOĞRULANDI:** MOD11A2 ölçek/QC kuralları ve 2026 satır/il sayıları kontrol edildi. 39 geçerli değer 10 il için geçerlidir; tüm iller için değil. Tüm tarihsel ham karo akışı yeniden işlenmedi. |
| 17 | GEE nedeniyle ne bekliyor? | **ERİŞİM BEKLİYOR:** Yetkili proje/hesap olmadan Dynamic World, GEE ERA5-Land C/D çıktısı, GEE sınır/DEM aktarımı yok. Kimlik bilgisi veya proje ID uydurulmadı. |
| 18 | Backend, frontend ve PostGIS ne durumda? | **KISMEN DOĞRULANDI:** API 6 testten geçti; frontend derleme ve 7 yerel fixture UI testi geçti. PostGIS canlı hizmeti, migration ve gerçek API/DB entegrasyonu çalıştırılmadı. |
| 19 | Spark, Airflow ve Docker çalışıyor mu? | **KISMEN DOĞRULANDI / ÇALIŞTIRILAMADI:** Spark eski çıktılarla belgeli, bu oturumda benchmark yok. Airflow kodu/lock mevcut, scheduler yok ve bir Linux test atlandı. Docker motoru yok, imaj/Compose runtime yok. |
| 20 | Güvenlikte ne kaldı? | Tarama kapsamlarında npm/NuGet/Python/Airflow bilinen açık bulmadı; gizli bilgi örüntüsü bulgusu yok. Git geçmişi ve canlı imaj güvenliği yeniden taranamadı. Mekânsal joblib taşınabilirliği P1 risktir. |
| 21 | Başka bilgisayarda baştan sona kurulur mu? | **KISMEN:** Sabit Python bağımlılıkları, testler, UI derlemesi ve .NET testleri tekrarlanabilir. Tam dağıtım için Docker motoru, DB parolası/cluster, güncel Git kaynak kopyası ve GEE erişimi gerekir; uçtan uca kurulum kanıtlanmadı. |
| 22 | Bilimsel sınırlamalar neler? | 2025/2022/2023 MODIS boşlukları, 2026 verisinin 17 Kasım’da bitmesi, seçili Landsat sahaları, 100 m termal doğal çözünürlük, 11 km ERA5-Land, kış pozitif yanlılığı, mekânsal artefakt yükleme sorunu ve tekrar kullanılan test setleri. |
| 23 | Jüri sunumuna hazır mı? | **KISMEN:** Uygulama akışları ve zamansal sonuçlar demo edilebilir; 2026 dönemi retrospektif, kış hatası ve negatif mekânsal R² açıkça söylenmeli. Ülke geneli 300 m harita veya canlı operasyon iddiası yapılmamalı. |
| 24 | Son işlemler neler? | Eski uyumlu XGBoost/Python ortamını veya kaynak model sürümünü bulup JSON/UBJSON’e güvenli dönüşüm; eksik MODIS dönemleri için yetkili gerçek kaynak; İstanbul CSV’sini geri getirme; Docker/PostGIS/CI/GEE erişimini yetkili ortamda test etme. |
| 25 | Öncelik sırası nedir? | **P1:** Mekânsal XGBoost taşınabilirliği ve bilimsel veri boşlukları. **P2:** GEE C/D, PostGIS/Compose entegrasyonu, bozuk .venv ve eksik İstanbul kaynağı. **P3:** Tek satır stil lint borcu. P0 kritik/gizli anahtar bulgusu yok. |

## Öncelikli kalan işler

| Öncelik | İş | Tamamlama kanıtı |
|---|---|---|
| P1 | Mekânsal XGBoost artefaktlarının uyumlu üretim ortamını/sürümünü belirle; onaylı işlemde JSON/UBJSON saklama biçimine geçir. | Her dört dosyanın yüklenmesi, test tahminlerinin saklı sonuçlarla tolerans içinde eşleşmesi ve ortam manifesti. |
| P1 | 2025’in 18, 2022’nin 6, 2023’ün 2 MODIS dönem boşluğu için yetkili gerçek kaynak araştırması. | Kaynak kimliği, tarih/il kapsamı, QC ve hash; bulunamayan dönemleri eksik bırak. |
| P2 | İstanbul 2023 ham hücre CSV’sini ve üretim manifestini geri getir veya 389/400 iddiasını kapsam dışına al. | 400 aday satırdan valid/LST-mask koşulunun tekrar sayımı. |
| P2 | Yetkili GEE erişimi geldiğinde C/D veri ürünlerini üret ve alan/izinleri kaydet. | Gerçek export manifesti; sahte ölçüm kullanmadan model ve test çıktısı. |
| P2 | Ayrı boş test DB’si ve Docker Linux engine ile Compose/PostGIS entegrasyonunu çalıştır. | Şema, index, migration ve API tarayıcı testi; mevcut kullanıcı volume’una dokunmadan. |
| P2 | Kopya/branch Git metadata’sını geri yükle; .venv’i yeni ve temiz bir path’te kur. | git status çıktısı ve check_environment/test kayıtları. |
| P3 | Geniş Ruff stil kurallarını proje standardına ekleyip düzenli biçim dönüşümünü ayrı değişiklik olarak ele al. | Dar CI kuralları korunarak test geçen, review edilmiş format değişikliği. |

## Nihai durum

Kod/test kapsamının ana bölümü doğrulandı; zaman serisi modelleri gerçek gözlemler üzerinde eğitim olmadan tekrar değerlendirildi. Mekânsal XGBoost tekrar üretimi başarısız olduğu ve altyapı/GEE bileşenleri çalıştırılamadığı için tüm proje baştan sona doğrulanmış değildir. Bu sınırlamalar sonuçların tez/sunum metninde açıkça belirtilmelidir.

Proje içinde oluşturulan belgeler: docs/PROJE_ILK_DENETIM.md, docs/MODEL_DOGRULAMA.md, docs/VERI_KALITESI.md, docs/GUVENLIK_DENETIMI.md, docs/TEST_SONUCLARI.md, docs/DUZELTME_GUNLUGU.md ve docs/NIHAI_PROJE_RAPORU.md. GitHub’a push yapılmadı; git status bu kopyada alınamadı.

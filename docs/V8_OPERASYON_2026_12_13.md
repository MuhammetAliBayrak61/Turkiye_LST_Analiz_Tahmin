# Türkiye LST v8 teknik çalışma raporu

**Tarih:** 13 Aralık 2026, Türkiye saati  
**Kapsam:** 11 Aralık v7 staging tabanından, ayrı v8 kanıt ve aday dosyaları  
**Yayımlanma durumu:** Yalnız yerel staging. Kamuya açık hizmete geçiş ve üretim etkinleştirmesi yapılmadı.

## Sonuç

MODIS il serisi, üç pilot nokta, model tahminleri, Airflow güncellemesi, PostGIS adayı, API ve React aynı staging sürümünde uçtan uca çalıştı. 25 Kasım 2026 tarihli gerçek MOD11A2.061 Terra dönemiyle hazırlanan sürüm staging veritabanında yayımlandı, API/Playwright kontrollerinden geçirildi ve önceki staging sürümüne döndürüldü. Aktif staging işaretçisi testten sonra `v7-staging-spatial-ui-merge-20261211-01` olarak kaldı.

Günlük Airflow çizelgesi 06:00 UTC için yalnız staging’de etkin. 12 Aralık 2026 tarihli ilk planlı koşunun DAG durumu `success`; yeni dönem denetimi de `success` döndü ve yeni veri bulunmadığı için aday, kalite, model değerlendirme ve yayın adayı görevleri beklenen biçimde `skipped` kaldı. Bir sonraki koşu 13 Aralık 2026 06:00 UTC için planlıdır. Kanıt `results/v8-20261212/final-live-state-2026-12-13.json` içindedir.

Kamu kataloğunda doğrulanan 18 eksik 2025 döneminden kullanıcı onayıyla yalnızca 4 Temmuz dönemi işlendi. Geriye kalan 17 tarih üretim veya staging arşivine eklenmedi. Earth Engine maliyeti için kullanılabilir EECU ölçümü bulunmadı.

## Koruma ve başlangıç doğrulaması

Çalışma kopyasının değişiklik öncesi arşivi `../lst-v8-backup-20261212/project-v7-before-v8.zip` dosyasında. 828 dosyanın SHA-256 değerleri manifestle karşılaştırıldı. ZIP 101.497.492 bayt ve SHA-256 değeri `a8951285a8339d715bfc37b07a214ef121fb8be13733e3f55dc2d34d08135de5`. Mevcut 48 model artefaktı, önceki A/B/C/D deney paketi ve aktif v7 snapshot korunuyor.

İlk backup, aday aktivasyon/rollback provası öncesinde alındı. Provadan sonra veritabanının yeni bir custom-format yedeği alındı. `lst-v7-staging-20261212T234232Z.dump` 5.477.663 bayt, SHA-256 `cbd94e40d84898aba22ccf7f0ffc42315b68db57f2b79b508aa5ddefe9c74c3d`. SHA dosyası kontrol edildi. Yedek ağ bağlantısı olmayan geçici PostGIS 17 ortamına geri yüklendi. 41 tablo ve 243 PostGIS satırı okundu, geçersiz veya SRID’si farklı geometri sayısı sıfırdı. Aktif sürüm ve 81 il doğrulandı. İlk restore denemesinde yedek içindeki okuyucu rolü hedefe aktarılmadığı için izin hatası oldu. İzole restore kümesine login yetkisi olmayan bir rol eklenerek ikinci, başarılı prova yapıldı.

CMS AES-256-GCM ile bir şifreleme ve geri çözme provası, silinen geçici alıcı anahtarını kullandı. Düz metin SHA-256 değeri geri çözülen kopyada eşleşti. Bu, harici anahtarla şifreli yedek taşımasının yerel algoritma provasıdır. Harici alıcı sertifikası veya off-site saklama kurulmadı.

Operasyon için önerilen başlangıç hedefi günlük yedeklemeye dayalı RPO ≤24 saat ve geri yükleme RTO ≤4 saattir. Bunlar hedef değerlerdir, ölçülmüş hizmet taahhüdü değildir. `deploy/backup.ps1` tek seferlik backup komutudur. Düzenli harici saklama, rotasyon, alıcı sertifikası ve bu RPO/RTO hedeflerine göre zamanlanmış tatbikat kurulmadı.

## Veri kataloğu ve aday gözlemler

Planetary Computer STAC kataloğunda 25 Kasım 2026 ürünü bulundu. Seçilen tarih için h19v04–h21v05 aralığındaki altı MODIS karo doğrulandı ve gerçek COG’lardan veri alındı. Önceki 30.945 il-dönem satırı bayt düzeyinde korundu. Yeni dönem 81 satır ekleyerek dosyayı 31.026 satıra çıkardı. 80 ilde kalite eşiğini geçen LST var. Balıkesir’de geçerli piksel oranı %49,34 olduğu için %50 sınırında ortalama yayınlanmadı. Başka değerle doldurulmadı. 81 ilin ortalama geçerli piksel oranı %91,72. Adayın SHA-256 değeri `94e5dce328178deb4be18bd197c388b432757cf3d6a06ed97b8f113d11e44b57`.

Aday `staging-data/v8-period-2026-11-25/` altında. Kaynak varlıkların, altı karo dosyasının ve baselinedaki verinin özetleri manifestte yer alıyor. Aynı döneme yeniden işleme, eksik karo veya checksum uyuşmazlığı kod tarafından reddediliyor.

ORNL DAAC kayıtları 17 Kasım 2026’yı, Microsoft kataloğu 25 Kasım 2026’yı göstermişti. 2026 tek-piksel canary’si, daha yeni kaynağı algıladığı için Planetary Computer COG’larını kullandı. Antalya, Erzurum ve İstanbul noktalarının 17 Kasım 2026 ham MOD11A2 değeri ile QA bitleri, ORNL ve COG kaynaklarında üç noktada bire bir eşleşti. Kaynaklar arasındaki sınır toleransı, ORNL piksel merkezini kullanarak giderildi. 25 Kasım sonuna kadar her şehirde 42 gözlem dönemi bulundu. QA sonrası geçerli dönem sayıları sırasıyla Antalya 41, Erzurum 34 ve İstanbul 27. Optik indisler, ERA5-Land saatlik kayıtları ve rakım/eğim seçmeli eksik değerlerini koruyor. Sekiz günlük meteoroloji özelliği yalnız bütün saatler varsa yazılıyor.

Daha önce doğrulanan 18 eksik tarih NASA CMR ve Earth Engine kataloğunda bulundu. Planetary Computer bu aralıkta karşılık gelen karo döndürmedi. 4 Temmuz 2025 Earth Engine canary’si 81 ilin tamamını döndürdü. 908.092 geometri pikselinden 905.139’u kalite koşulunu geçti. İllere göre geçerli oran %93,66–100, ortalama %99,52. Earth Engine merkez-piksel sınır sayımı, eski COG rasterleştirmesinden 64 ilde farklı. En büyük göreli fark %1,35. Yeni dönem, kaynak tanımı ve ayrı paydasıyla `staging-data/v8-history-2025-07-04/` altında ayrı tutuluyor ve tam arşive ekli değil. EECU ölçümü alınmadı.

## Zamansal modeller ve ileri doğrulama

25 Kasım adayı mevcut LSTM ve XGBoost modelleriyle yeniden değerlendirildi. Eğitim veya otomatik model değiştirme yapılmadı. 81 il, 2026 dönemleri, ortak LSTM/XGBoost test kümesi 13.300 hedef. LSTM MAE 4,12 °C, RMSE 5,36 °C, R² 0,779 ve bias +3,30 °C. XGBoost MAE 3,77 °C, RMSE 5,11 °C, R² 0,799 ve bias +2,76 °C. Bunlar 2026 retrospektif dönem puanlarıdır.

Üç pilot noktanın 404 ortak 2026 hedefinde tek değişkenli LSTM RMSE 4,88 °C, XGBoost 5,47 °C. Çok değişkenli LSTM 5,43 °C, XGBoost 5,05 °C. Bu puanlar üç noktanın birlikte puanıdır, şehir başına 404 değildir.

Ayrı araştırma adayı, mevsim takvimini, son gözlemi, geçmiş 3/6 dönem ortalamalarını ve önceki yıllık dönemi Ridge modeliyle inceliyor. Hiperparametre, 2021/2022 genişleyen doğrulamadan seçildi. 2023 yalnız kalibrasyonda, 2026 yalnız değerlendirmede. 6.891 aynı hedefte XGBoost RMSE 5,16 °C, LSTM 6,05 °C, Seasonal Naive 6,19 °C ve sabit ayarlı `Ridge-rolling` 4,00 °C. Yeni Ridge modelleri araştırma çıktısıdır, üretim tahmincisi değildir. Nominal %90 konformal aralıkların 2026 gözlenen kapsaması ufka göre %86,3–89,1 çıktı. Bu kalibrasyon hedefi karşılamadığı için aralıklar arayüzde sunulmuyor.

Dondurulmuş modellerin 19 ve 27 Aralık hedefleri için 322 aday tahmini hedef tarihlerinden önce ayrı manifestle mühürlendi. Anahtar şehir, hedef tarihi, model sürümü, ufuk ve tahmin başlangıcı. Tahmin dosyası SHA-256 `f52c7d49269a7bb4e581878f9b6b52bdb36c5f8bca1d0c093b839fc29d357536`. Gözlemler henüz yayımlanmadı, ileri test metriği yok. Sonraki kaynak güncellemeleri geldiğinde yalnız kalite onaylı gerçek hedeflerle eşlenecek.

## Mekânsal deney ve veri kaybı

Önceden üretilmiş 49 sahne, 19.600 hücre, 9.690 ortak satır, 2.848 benzersiz held-out hücre anahtarı ve 48 model paketi değiştirilmedi. 9.690 satır ile 2.848 held-out anahtar farklı sayaçlardır. 25 Kasım v8 çalışması yeni mekânsal GEE veya Landsat deneyi başlatmadı.

Kaynak kapsamı 19.600 hücrede toplamda Landsat LST 14.644, optik indisler 16.914, SRTM 19.600, Dynamic World 14.371, ERA5-Land 17.200 hücre. A/B/B/C/D tam veri örnekleri sırasıyla 13.370, 13.370, 11.437 ve 9.690. Şehir bazında D sayıları Antalya 2.491, Erzurum 3.595, İstanbul 3.604. Eksik kombinasyonları ve 49 tarih-sahne tablosunu `spatial-coverage/` kanıtı içeriyor. Landsat/Sentinel tarih farkı en fazla 3 gün.

2024–2025 held-out testinde 9.690 satırlık A/B/C/D ortak deneyden XGBoost puanları: Antalya D RMSE 4,87, R² −0,277; Erzurum D RMSE 3,90, R² 0,020; İstanbul A RMSE 2,79, R² 0,672; İstanbul B RMSE 6,72, R² −0,897; İstanbul D RMSE 3,89, R² 0,364. Her şehrin test anahtarları aynı grup karşılaştırmalarında kullanıldı.

Daha önceki seçilim denetimiyle aynı 2.848 test anahtarında, İstanbul’un en sıcak %10 hücresinin %17,32’si D örnekleminden dışlandı. İstanbul’da ortak örneklem ortalaması hedef tüm örneklemden 0,44 °C daha yüksek. Antalya farkı +2,58 °C, Erzurum +1,76 °C. Bu sonuçlar eksiklikle ilişkili risk göstergeleridir, neden-sonuç kanıtı değildir.

Yeni ExtraTrees modelleri sabit parametreyle aynı 2.848 anahtarda, model seçimi yapmadan değerlendirildi. XGBoost’u aşmadı. Örneğin Antalya D XGBoost R² −0,277, ExtraTrees −0,291; İstanbul A XGBoost 0,672, ExtraTrees 0,642. Aday etkinleştirilmedi. XGBoost permütasyon önemleri iç doğrulama katında hesaplandı. Gerçek ve tahmin edilen hücre değerleri ortak ölçekte, tahmin hatası ve D grubu özellik önemleri için v8 API/React katmanı eklendi.

## Airflow, PostGIS, API ve tarayıcı

Airflow günlük kaynak kontrolü `public_stac` kullanıyor. 12 Aralık’ta el ile yapılan beş aşamalı çalışma başarıyla bitti: katalog denetimi, tek yeni dönemi indirme, kalite, dondurulmuş model değerlendirmesi, aday/snapshot hazırlığı. Aktif işaretçi değiştirilmedi. Çıktı 648 il tahmin satırı; 322’si 19/27 Aralık hedeflerinde yayınlanabilir. Aday SHA `ecc18cbcb1135222cdecee52ac3395c312467d7ab221f365f2edf359444fa5ae`, snapshot release kimliği `2026-12-12T13-50-24.596355+00-00-7bbd2d0b`.

Beklenen başlık altındaki staging profilinde aday 81 il olarak PostGIS’e aktarıldı. Beş veri API kontratı adaydan önce ve sonra geçti. Bozuk il kapsamı reddedildi. Yinelenen release kimliği reddedildi. Aday test boyunca etkinleştirildi, API ve tarayıcı kontrolleri geçti, rollback compare-and-swap ile önceki staging sürümüne döndü. PostGIS aktif işaretçisi testten sonra v7 sürümüdür. Üç test release kaydı append-only arşivinde duruyor, etkin değiller. Canlı API kullanıcı hesabı başlangıçta kurulum hesabıydı, staging’de değiştirildi.

React, 81 il, gözlem/aday tarihi, ufuk, geçmiş veriler, CSV, model performansı, A/B/C/D puanları, eksik veri bilgisi, held-out hücre haritası ve değişken önemini gerçek API’den yükledi. Hepsi `127.0.0.1:5277` üzerinde. Playwright 13/13 geçti. API 200 health, veri endpointleri ve mobil 390 px görünüm doğrulandı. Tarayıcı CSV testi ilk denemede sıkı CSP nedeniyle Blob okumasını engelledi. `connect-src blob:` yalnız bu yerel CSV akışına eklendi. Son tam koşuda CSV testi dahil 13 test geçti. Aktif API release rollback sonrasında eski sürümdür.

## Güvenlik ve dağıtım

Ayrı `lst_api_reader` rolü izole staging’de açıldı. 48 karakter eşdeğeri kriptografik rastgele sır yalnız dış dizinde, Docker Secret olarak tutuldu. API konteynerinde kurulum hesabı sırrı bulunmuyor. Hesap yalnız `lst_release`, `lst_release_province`, `lst_active_release` tablolarını okuyabiliyor. Rol bağlantı kurabildiği tek veritabanı staging. PUBLIC’tan etkili ilave tablo yetkisi, yazma yetkisi, rol üyeliği ve kullanılabilir başka staging veritabanı yok. INSERT, UPDATE, DELETE, TRUNCATE, ALTER, CREATE, geçici CREATE, DROP ve `SET ROLE lst_staging` işlemleri SQLSTATE 42501 ile reddedildi.

İnternet Compose dosyası API okuyucusu için ayrı Docker Secret bekliyor. `deploy/provision-api-reader.sql` ve Caddy HSTS başlığı hazırlandı. Caddy ve TLS gerçek alan adı/DNS olmadan başlatılmadı. `public` Compose profili açılmadı. Üretim PostgreSQL’i, sırları, API sürümü, DNS, HTTPS ve harici yedek konumu değiştirilmedi.

Airflow yönetim UI’si 127.0.0.1:8087, API 127.0.0.1:5277 ile loopback’te. Sistem başlatıcısı `deploy/start-v8-staging.ps1` mevcut yerel GEE credentials dizinini salt-okunur bağlıyor. Günlük akış MODIS kaynak denetiminde Earth Engine kullanmıyor. 4 Temmuz GEE canary’sinin EECU ölçümünde Cloud Monitoring, `ACCESS_TOKEN_SCOPE_INSUFFICIENT` ile 403 verdi. Yeni Google hizmeti, ücretli servis, ilave OAuth kapsamı veya IAM yetkisi açılmadı.

## Testler

| Alan | Sonuç |
|---|---|
| Python | 93 geçti, 1 atlandı. Atlanan test Airflow aday alanının Linux/WSL gerektirmesiyle platforma özgü. |
| .NET | 8/8 geçti. |
| Playwright | 13/13 geçti, gerçek staging API ile. |
| Airflow | Yeni veri bulunan elle koşu 5/5 başarılı; 12 Aralık ilk planlı koşu `success`, veri denetimi başarılı ve dört aşağı-akış görevi yeni veri olmadığı için atlandı. |
| Veri karşılaştırması | Aday arşiv SHA, önceki bütün satırlar, tek tarih, 81 il ve QA maskesi doğrulandı. |
| PostGIS | Aday/bozuk kapsam/duplicate/rollback testleri geçti. |
| Yetki | API salt-okunur ve PUBLIC ACL denetimleri geçti. |
| Backup | SHA eşleşmesi, geçici restore 41 tablo, 243 geometri satırı, 0 bozuk geometri. |
| Spark/Pandas | 266.636, 1.333.181 ve 2.666.362 gerçek pikselde 3 tekrar. Son boyutta ilk işlem ortalaması Spark 4,30 s, pandas 1,38 s; sıcak tekrar Spark 1,46 s, pandas 1,33 s. Bu veri/ortamda Spark hız kazandırmadı. |

## 15 aşamaya göre kalan işler

1. **Kapsam denetimi:** Güncellendi. Özgün TÜBİTAK planı checkout içinde bulunmadığından resmi plan gereksinim listesi ve tamamlama yüzdesi belirlenemiyor.
2. **2025 MODIS boşlukları:** Dört Temmuz canary’si tamamlandı. Kalan 17 dönem, şehir arşivine birleştirme ve sınır sayımı yönteminin geriye dönük tutarlılık kararı bekliyor.
3. **GEE kota:** Bir metadata doğrulaması ve bir canary reduction işlendi. EECU yok. Monitoring salt-okunur OAuth scope henüz yok.
4. **Zamansal modeller:** Güncel dondurulmuş model testi ve doğrulama katı Ridge ablation tamam. Mühürlü ileri testin gerçek hedefleri henüz yayımlanmadı.
5. **Mekânsal modeller:** A/B/C/D eski sonuçları doğrulandı. ExtraTrees karşılaştırması, domain-shift ve residual analizleri tamam. Yeni bağımsız Landsat sahnesi ve harici il testi yok.
6. **Veri kaybı:** 49 sahnede gerçek kaynak kapsamı ve seçilim riski ölçüldü. Yeni sahne eklenmedi.
7. **Airflow:** 06:00 UTC staging çizelgesi etkin. 12 Aralık planlı koşusu başarıyla çalıştı; yeni veri yok dalı aşağı-akış işlerini doğru biçimde atladı. 13 Aralık 06:00 UTC sonraki koşudur. No-new-data kısa devresi manuel ve planlı koşularda geçti.
8. **Arayüz:** V8 ölçüm, harita, tarih ve kalite ekranları staging’de geçti. Kamu internetinde test edilmedi.
9. **Yayın mekanizması:** staging aktivasyon ve rollback testi geçti. Production yayını yok.
10. **API/PostGIS:** canlı veri kontratları ve salt-okunur rol staging’de geçti. Production migration çalıştırılmadı.
11. **Güvenlik:** staging tehdit sınırı ve ACL kontrolleri tamamlandı. Üretim erişim/DNS/TLS ve dış tarama yapılmadı.
12. **Kurulum:** Yeni staging başlatma komutu sağlandı. Temiz, bağımsız Windows/Docker kurulum testi yapılmadı.
13. **Backup/restore:** Yerel restore ve şifreleme round-trip testi geçti. Off-site alıcı sertifikası, güvenli anahtar saklama, yedek rotasyonu ve gerçek RPO/RTO provası bekliyor.
14. **Test:** Python, .NET, Playwright, Airflow, restore, rollback ve Spark kontrolleri geçti. İleri bilimsel değerlendirme tarih bekliyor.
15. **Akademik teslim:** V8 raporu ve kaynakça güncellendi. Özgün TÜBİTAK planı kullanıcıdan sağlanırsa madde bazında eşleştirme yapılabilir.

Tarihsel MODIS toplu düzeltmesi 49 dönem işlemi değildir. Kullanıcı 2025 boşluğundan sadece bir dönem canary’sini onayladı; diğer 17 tarihi işlemek ve çoklu-provider tutarlılığını incelemek için ayrı kapsam onayı gerekir. Kamu dağıtımı, üretim veritabanı, yeni OAuth kapsamı, üretim zamanlama ve GitHub push için ayrıca onay gerekiyor.

## Çıktı bütünlüğü

`results/v8-20261212/SHA256SUMS.json` v8 kanıtlarını, v8 veri adaylarını, sabit modelleri, 49 sahnelik A/B/C/D bilimsel paketini ve ilgili kaynak/deployment kodunu SHA-256 ile doğrular. Manifest kendi hash kaydını içermez. Parola, OAuth credential, secret dosyası ve Airflow hesabı kurulum terminal çıktısı kapsam dışıdır. Staging DB dump ve önceki proje arşivi bu manifestin dışında tutulmuştur; bunların SHA-256 değerleri backup bölümünde ayrı kaydedilmiştir.

## Kaynaklar

- [NASA MOD11A2 ürünü ve QA bilgisi](https://lpdaac.usgs.gov/products/mod11a2v061/)
- [Earth Engine MOD11A2.061 veri kataloğu](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2)
- [Earth Engine kullanım izleme ve EECU metrikleri](https://developers.google.com/earth-engine/guides/monitoring_usage)
- [NASA ORNL MODIS alt küme servisi](https://modis.ornl.gov/data/modis_webservice.html)
- [Microsoft Planetary Computer MODIS 11A2](https://planetarycomputer.microsoft.com/dataset/modis-11A2-061)
- [PostgreSQL pg_dump/pg_restore](https://www.postgresql.org/docs/17/backup-dump.html)
- [OWASP REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
- [Spark CSV veri kaynağı](https://spark.apache.org/docs/latest/sql-data-sources-csv.html)
- [Zaman serisi çapraz doğrulaması](https://otexts.com/fpp3/tscv.html)
- [Mekânsal blok çapraz doğrulama makalesi](https://doi.org/10.1111/ecog.02881)

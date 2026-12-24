# Türkiye LST v7 — Gereksinim matrisi ek kaydı

**Tarih:** 2026-12-06  
**İlişkili rapor:** [implementation-report-v7.md](../../platform-update-v7/implementation-report-v7.md)  
**Amaç:** Önceki gereksinim matrisi ile 2026-12-06 v7 kanıtlarını karıştırmadan eklemek. Önceki deneyler ve başarı kanıtları geçerliliğini korur.

| Alan | v7 sonucu | Kanıt / kalan şart |
|---|---|---|
| Gerçek GEE MODIS canary | **Tamamlandı, sınırlı kapsam** | MODIS/061/MOD11A2, 2026-01-01; 1 reduction, 81 il, 81 gözlem. Manifest ve aday SHA-256 ile doğrulandı. EECU okunamadı. |
| Otomatik yeni dönem keşfi | **Kısmi** | GEE metadata/tek dönem okuması başarılı. Airflow detect aşaması “supplied real candidate; no network check” kullandı; otomatik son dönem bulma/yeniden indirme doğrulanmadı. |
| Aday kalite/sürüm/checkpoint | **İzole aşamada kısmi** | Detect, copy/verify, quality, evaluate, prepare adımları başarıyla işlendi; gerçek GEE→Airflow edinimi ve canlı DB işlemi kanıtı değildir. |
| 06:00 UTC Airflow zamanlaması | **Etkinleştirilmedi** | İlk başarılı manuel canlı staging E2E şartı sağlanmadı. Otomatik zamanlama açılmadı. |
| PostGIS aday yükleme/aktivasyon/rollback | **v7’de doğrulanmadı** | Docker API named pipe erişimi permission denied; önceki tarihli izole test kanıtları korunur. |
| Tahmin üretimi | **Tamamlandı, yayımlanamaz** | 648 tahmin kaydı; 8/16/24/32 gün × LSTM/XGBoost; tüm hedef tarihleri arşiv ve doğrulanmamış, yayımlanabilir satır 0. Model eğitimi/aktivasyonu yok. |
| Bilimsel A/B/C/D | **Önceki sonuçlar korundu; v7’de yeni deney yok** | 49 sahne, 19.600 girdi satırı, 9.690 tam-vaka kayıt ve 2.848 benzersiz held-out anahtarı farklı sayımlardır. İstanbul seçilim yanlılığı notu korunur. |
| React / API | **Build ve snapshot testi geçti; canlı bağlantı kısmi** | TypeScript/Vite geçti, Playwright 11 geçti + 1 live test skip; snapshot mock API kullanıldı. Gerçek PostGIS/API→React v7 E2E yok. |
| Otomatik kurtarma/rollback | **Kısmi** | Dosya/checkpoint adımları mevcut; canlı Airflow hata kurtarma ve DB rollback v7’de test edilmedi. |
| Güvenlik ve yayın | **Hazır değil / üretim dışı** | Kamuya açık HTTPS, dış yedek/geri yükleme ve güvenlik işletimi v7’de doğrulanmadı; üretim aktivasyonu yok. |
| Python / .NET testleri | **Kısmi başarılı v7 tekrarı** | Python 86 geçti, 1 atlandı; frozen-model tekrar testi hariç tutuldu ve tam koşu zaman aşımına uğradı. .NET 8/8 geçti. |
| Özgün TÜBİTAK planı | **Değerlendirilemiyor** | Dosya proje kopyasında bulunamadı; resmi gereksinim kapsamı ve tamamlanma yüzdesi belirlenemez. |

## Sayım koruması

Önceki matristeki 24/25 kabul senaryosu sayımı tarihsel/user-defined kapsam olarak korunur; v7 canlı zinciri doğrulanmadığından yeni tamamlanan senaryo olarak sayılmaz. 9.690 örnek sayısı, 2.848 benzersiz held-out test anahtarıyla eşdeğer değildir. Tahmin kaydı, gözlem kaydı değildir.


### 2026-12-10 yeniden deneme

Docker Desktop uygulama penceresi çalışıyor görünmesine karşın CLI named pipe erişimi (desktop-linux/default/docker_engine_linux/dockerDesktopEngine) permission denied verdi. İlgili servis portları dinlemiyordu. PowerShell’i CUA ile açma denemesi ürün politikası tarafından engellendi; izin yükseltmesi veya ACL değişikliği yapılmadı. Canlı DB/API doğrulaması hâlâ engelli.


### 2026-12-10 kullanıcı terminali kanıtı

PowerShell çıktısı Docker Engine 29.4.0 ve docker ps için sıfır çalışan konteyner gösterdi. Ayrı v7 staging Compose yapılandırması incelendi: izole DB/volume’lar, 127.0.0.1’e bağlı API/UI ve kapalı varsayılan Airflow zamanlaması. Agent’ın Docker pipe izni hâlâ yok; staging servisleri bu yüzden başlamadı.

Compose v7 staging YAML için docker compose config --quiet geçti; gerçek image build/start ve servis health doğrulaması henüz yok. Kullanıcı PowerShell’inde compose servislerini başlatması gerekiyor çünkü agent Docker pipe erişimi reddediliyor.


2026-12-10 kullanıcı terminali build/start çıktısı: staging imajları ve ayrı network/volume’lar oluşturuldu; DB Healthy, API/Airflow Started, seed Exited (başarı kodu doğrulanmadı). Agent oturumundan host portları erişilemedi. Gerçek sağlık/API/Airflow kontrolü bekliyor.


2026-12-10 user PowerShell: PostGIS healthy; seed exited 0; API/Airflow containers up. API GET /health returned HTTP 200 with release_id 2026-11-22T23-09-56.674884+00-00-6092fc63, verifying a DB-backed API call. Province/spatial data routes and Airflow health still pending.


### 2026-12-10 canlı servis kanıtı

Airflow health 200 (metadata DB/scheduler/triggerer/dag processor healthy); API /iller 81 il; Antalya koordinatı PostGIS üzerinden bulundu; /iller/Antalya 200, 166,766 bayt; /health aktif release’i döndürdü. Gerçek PostGIS→API ve Airflow sağlık doğrulandı. React tarayıcı testi ve GEE→Airflow aday güncellemesi bekliyor.


### 2026-12-10 canlı React ve Airflow baseline

React gerçek API’den 81 ili yükledi; il seçimi Antalya→Erzurum ile güncellendi ve MODIS geçmişi gösterildi. Tahminler arşiv/doğrulanmamış olarak etiketli. Aktif snapshot C/D sonuçlarını içermiyor; UI bunu açıkça bildiriyor, 49-sahne sonuçları ayrı arşivde korunuyor. Doğrulanmış Jan 1 canary CSV staging-data içine aynı SHA ile kopyalandı ve staging Airflow baseline’ı buna yöneltildi; Compose config geçti, schedule boş; DAG henüz tetiklenmedi.

### 2026-12-10 ilk gerçek Airflow DAG denemesi

Run `v7-staging-manual-20261210`: `yeni_veri_var_mi` başarısız, kalan dört görev upstream-failed. Aday indirme/reducer, kalite, sabit model değerlendirme ve aday hazırlama kanıtlanmadı. EECU okunamadı; tüketim bilinmiyor, sıfır varsayılmıyor. Kaynakta iç içe subprocess çıktısının gizlendiği bulundu; token/parola/özel anahtar maskeleyen sınırlı tanılama eklendi. `py_compile` ve iki doğrudan test assertion’ı geçti; pytest runner bu yerel sanal ortamda yok. Hata kaynağı ve gerçek veri hattı doğrulaması bekliyor; zamanlama boş ve üretim/aktif sürüm değişmedi.


### 2026-12-10 kontrollü tek dönem retry

Airflow servisi yeniden oluşturuldu; konteyner içi güvenli tanılama smoke kontrolü geçti (`diagnostic=ok`). `v7-staging-retry-20261210` aynı metadata algılama görevinde başarısız oldu; indirme/reducer/kalite/model/aday görevleri çalışmadı. Aynı MODIS penceresi dışına çıkılmadı. İki denemede EECU ve kesin metadata çağrı adedi ölçülemedi. Görev logu incelenene kadar yeni GEE denemesi durduruldu; schedule boş, staging aktif sürümü değişmedi.


### 2026-12-11 status volume kök nedeni

Airflow task logu `PermissionError` ile `/run/lst-status/status.json.<uuid>.tmp` yazımında, `status_start` aşamasında durduğunu kanıtladı; retry Earth Engine’e ulaşmadı. Yeni `v7status_v2` volume, Airflow image içinde `airflow:root` 0755 dizininden initialize olacak; API yalnız okunur bağlanacak ve Airflow önce başlatılacak. Eski volume korunuyor. `docker compose config --quiet` geçti; build/runtime yazma testi ve tek dönem DAG retry’ı bekliyor. Bu retry için GEE/EECU kullanımı sıfırdır; ilk run logu yok, onun çağrı sayısı bağımsız doğrulanmadı.


### 2026-12-11 status volume build doğrulaması

Airflow imajına yeni status dizini sahipliği eklendi; Docker build cache ile geçti ve yeni `v7status_v2` volume’u yaratıldı. DB healthy, Airflow/API started, seed exited. `stat -c` kontrolü kabuk argüman hatası verdi, bu yüzden yazma erişimi kanıtlanmadı; tetikleme güvenlik koşulu durdurdu. Ardından gelen trigger komutu birleşik yapıştığından Airflow CLI reddetti; başarılı DAG run yok, bu adımda yeni GEE isteği doğrulanmadı. Python `os.access` izin kontrolü bekleniyor.



### 2026-12-11 status yazma izni

Python kontrolü `/run/lst-status`: uid 50000, gid 0, mode 0755, `writable=True`. Yeni volume artık Airflow tarafından yazılabilir. Önceki hatalı birleştirilmiş trigger komutu CLI tarafından reddedildi; başarılı DAG run yok. Tek dönemlik yeni manuel trigger bekleniyor, schedule boş.



### 2026-12-11 status düzeltmesi sonrası DAG trigger

`v7-staging-statusfix2-20261211` manuel DAG run başarıyla oluşturuldu; Airflow durumu `queued`. Bu görev veya GEE başarı kanıtı değildir. Aynı run task durumları bekleniyor; schedule kapalı.



### 2026-12-11 tek dönem DAG görevleri

`v7-staging-statusfix2-20261211`: detect, candidate download, quality ve frozen-model evaluation görevleri `success`; `yayin_adayi` `failed`. Tek dönem aday işlemesi Airflow tarafından başarılı sayıldı, ancak tarih, kapsam, kalite/hash manifesti ve EECU henüz doğrulanmadı. Candidate prepare başarısız; aktif release değişmedi. Airflow task UI login ekranında; kullanıcıdan yalnız son task logu isteniyor. Yeni GEE çağrısı başlatılmadı.



### 2026-12-11 `yayin_adayi` hata ayrıntısı

Airflow task logu `scripts/run_update.py` exit 1 gösteriyor; gerçek stderr/stdout `/opt/airflow/candidates/da33e47ec105484ba6f0b669/prepare.log` dosyasına yönlendirilmiş ve dış task logunda görünmüyor. Candidate prepare başarısız, aktif sürüm değişmedi. Aynı GEE dönemini tekrar çalıştırmadan bu log incelenecek.


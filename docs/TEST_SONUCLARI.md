# Test sonuçları — 23 Aralık 2026

Testler Windows 11 ve Docker Desktop üzerinde, projenin geçici kopyalarında çalıştırıldı. Canlı testler ayrı proje adları, veritabanları ve portlarla yapıldı. Son adımda 5281'deki kurulu uygulama, veritabanı yedeklendikten sonra bu sürüme geçirildi.

| Alan | Komut | Düzeltmeden önce | Son durum |
|---|---|---|---|
| Python | `python -m pytest tests -v` | 103 test: 102 geçti, 1 atlandı | 109 test: Windows'ta 108 geçti. Linux isteyen son test Airflow konteynerinde geçti |
| .NET | `dotnet test api.Tests` | 8/8 geçti | 10/10 geçti |
| Tarayıcı | `playwright test` | Yalnızca çevrimdışı Atlas testi: 1/1 geçti | Gerçek API, PostGIS ve Airflow ile 17/17 geçti |
| Arayüz derlemesi | `tsc --noEmit`, `vite build` | Geçti | Geçti |
| Kritik lint | `ruff check scripts tests --select E9,F63,F7,F82` | Geçti | Geçti |
| Bağımlılıklar | `pip-audit`, `npm audit`, `dotnet list package --vulnerable` | Bilinen açık yok | Bağımlılıklar değişmedi |
| Kayıtlı tahminlerin yeniden üretimi | `scripts/predict.py`, üç başlangıç tarihi | 1.870 tahmin, en büyük fark 0,000005 °C | Model ve veri değişmedi |

## Canlı sistem

| Denetim | Sonuç |
|---|---|
| `setup.ps1`, temiz kopya | Baştan sona tamamlandı: 108 geçti, 1 atlandı |
| `deploy/start-v11-staging.ps1` | Temiz kurulumda çalıştı (yalnızca proje adı ve portlar değiştirildi). Kurulu sistemde ilk denemede hata verdi, düzeltmeden sonra tamamlandı |
| 5281'deki kurulu uygulama | Bu klasördeki sürüme geçirildi. 3 yayın ve 243 il kaydı korundu, 13 API denetimi ve 17/17 tarayıcı testi geçti |
| Kökteki `compose.yaml`, `scripts/test_compose.ps1` | İlk açılış ve yeniden başlatma geçti |
| `scripts/test_api.py` | 13 denetim geçti: 81 il, 322 tahmin, 49 sahnenin hücreleri |
| PostGIS 3.5.2 | API hesabı okuyabiliyor, silme isteği reddedildi |
| Airflow `lst_daily_inference` | 23 Aralık için 324 satırın 316'sında tahmin üretti. Sonraki çalışma da başarılı |
| Airflow `turkiye_lst_guncelleme` | Beş görev de geçti. Girdi pakette bulunan 25 Kasım verisiydi, indirme ve eğitim yapılmadı |
| Yayın ve geri alma, `scripts/v11_publication_test.py` | API hatasında önceki yayına dönüldü, tekrar yayın reddedildi, son yayın geri yüklendi |
| Yeni gözlem içermeyen aday | Yayıncı reddetti |
| Veritabanı kesintisi | İlk denemede API boş 500 döndü. Düzeltmeden sonra 503 ve açıklama dönüyor, veritabanı açılınca kendiliğinden toparlanıyor |

## Spark ve Pandas

Gerçek MODIS pikselleri, üç tekrarın ortancası, iki Spark iş parçacığı. İki motorun sonuçları aynı. Spark'ın yaklaşık 14 saniyelik açılışı süreye dahil değil. Ham ölçümler: `results/benchmark-2026-12-23`.

| Satır | Pandas (sn) | Spark (sn) |
|---:|---:|---:|
| 266.636 | 0,31 | 1,34 |
| 1.333.181 | 1,42 | 3,16 |
| 2.666.362 | 2,92 | 4,70 |

## GitHub Actions (24 Aralık 2026)

[Son çalışmada](https://github.com/MuhammetAliBayrak61/Turkiye_LST_Analiz_Tahmin/actions/runs/51649999191) beş iş de geçti: Python (Linux ve Windows), API ve arayüz, Docker imajları, Airflow. Tarayıcı testlerinde 16 geçti, 1 atlandı. İlk iki çalışma başarısızdı. Bulunan hatalar [düzeltme günlüğünde](DUZELTME_GUNLUGU.md).

## Çalıştırılamayanlar

| Test | Neden |
|---|---|
| `LST_PLATFORM_STATUS` tarayıcı testi, GitHub üzerinde | Çalışan Airflow istiyor, GitHub'da atlanıyor. Yerelde 23 Aralık'ta geçti |
| İkinci bilgisayarda kurulum | İkinci bilgisayar yok |
| Konteyner imajlarının güvenlik taraması | Yapılmadı |


---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Test Sonuçları — 5 Aralık 2026

## Ortam

Proje kökü Windows üzerinde doğrulandı. Projedeki .venv açılamadı: pyvenv.cfg eski Windows Store Python ve farklı bir proje klasörüne bağlı. Proje .venv’ine dokunmadan çalışma alanındaki ayrı work/.venv-audit kullanıldı. Bu ortam requirements-dev.txt ile kuruldu; Python 3.12.7, Keras backend JAX ve requirements.txt ile sürüm kontrolü geçti. Çalışma venv’inde pip güvenlik bulgusu giderildikten sonra Python regresyonu tekrar koşuldu.

## Çalıştırılan testler ve doğrulamalar

| Alan | Komut / yöntem | Sonuç | Sınır |
|---|---|---|---|
| Python | python -B -m unittest discover -s tests -p 'test_*.py' -v | 45 test; 44 geçti, 1 atlandı, 0 başarısız. | Atlanan test Airflow aday çalışma alanı için Linux/WSL sembolik bağlantı davranışı gerektiriyor. WSL dağıtım listesinde yalnızca docker-desktop bulundu; Docker Linux engine de erişilemediği için genel amaçlı Linux/WSL testi yok. |
| Python ortamı | python scripts/check_environment.py --report <work raporu> | Başarılı; sabit gereksinimler uyumlu. | Proje .venv’i değil, geçici denetim venv’i kullanıldı. |
| Kritik lint | python -m ruff check --no-cache scripts tests --select E9,F63,F7,F82 | Başarılı. | GitHub Actions’taki seçili kritik kurallarla aynı. |
| Geniş varsayılan lint | python -m ruff check --no-cache scripts tests | Başarısız: 494 biçim kuralı bulgusu, ağırlıkla E701/E702 tek satırlı yapılar. | Mevcut CI bu biçim kurallarını seçmiyor; kod biçimlendirme değişikliği yapılmadı. |
| .NET API | dotnet test api.Tests/Lst.Api.Tests.csproj --no-restore | 6 geçti, 0 başarısız. | İlk sandbox denemesi obj manifest yazma izni alamadı; çalışma alanı çıktısı için izinli tekrar başarılı oldu. Test bağlantısı 127.0.0.1:1 adresine sabitlenmiştir; kullanıcı DB’si kullanılmadı. |
| Web üretim derlemesi | npm run build -- --outDir <work/frontend-build> | TypeScript ve Vite başarılı; 30 modül derlendi. | Çıktı work klasörüne yönlendirildi; web/dist üzerine yazılmadı. |
| Tarayıcı UI | web içindeki npm run test:ui (Playwright) komutu, yerel test API’si ve release/snapshot.json fikstürü | 7 geçti. | Gerçek üretim API’si/PostGIS değil; ağ erişimi ve veritabanı gerektirmeyen yerel fikstür. |
| Zamansal tekrar değerlendirmesi | scripts/evaluate_temporal.py; 2024-01-01 başlangıcıyla data/province-modis.csv ve 2026 aday CSV’si | İki çalışma da 0 kodla tamamlandı; sonuçlar MODEL_DOGRULAMA.md’de. | Dondurulmuş modeller; eğitim yapılmadı. |
| Mekânsal model yeniden yükleme | scripts/audit_existing.py --candidate …province-modis-2026-11-17.csv --out <yeni work klasörü> | Başarısız: dört mekânsal XGBoost joblib dosyasının yüklemesinde input stream corrupted. | Çalışma diğer artefakt ve test dosyalarını değiştirmedi; mekânsal skor tekrarı yapılamadı. |
| Python bağımlılık taraması | pip-audit --local; pip 26.3 güncellemesinden sonra | 76 paket, sıfır bilinen açık. | Yalnızca çalışma venv’i tarandı. |
| Airflow bağımlılık taraması | pip-audit -r airflow/constraints-tested.txt --no-deps --disable-pip | 132 sabit paket, sıfır bilinen açık. | Kurulum veya scheduler başlatma yapılmadı. |
| npm bağımlılık taraması | npm audit --json | Sıfır bilinen açık. | Lock dosyası taraması; canlı servis testi değil. |
| .NET bağımlılık taraması | dotnet list package --vulnerable --include-transitive; API ve test projesi | Her iki proje için açık bulunmadı. | NuGet’in erişilebilen güvenlik kaynakları. |
| Compose statik kontrolü | docker compose -f compose.research.yaml config -q | Başarılı. | Yalnızca yapılandırma. |
| Ana Compose statik kontrolü | docker compose -f compose.yaml config -q | Çalışmadı: LST_DB_PASSWORD ortam değişkeni eksik. | Gerçek gizli bilgi gerekirdi; değer uydurulmadı veya istenmedi. |
| Docker runtime | docker info / docker ps | Çalıştırılamadı: Docker Desktop Linux engine named pipe bulunamadı. | Build/up/volume işlemi yapılmadı. |
| Git durumu | git status / rev-parse | Çalıştırılamadı: proje kopyasında Git metadata’sı yok. | Dal/clean/dirty durumu verilemez. |

## Test kapsamının yorumu

Python regresyonu veri QC, eksik dönemlerin korunması, tahmin ufku/yıl sınırı, kohort eşleştirmesi, model sürümü bütünlüğü ve başarısız yayın işleminin önceki işaretçiyi koruması kontrollerini içeriyor. Fixture kullanan testler açıkça test verisidir; bilimsel gözlem veya metrik değildir.

.NET testleri liveness, veritabanı olmadan kontrollü hata ve koordinat doğrulamasını kapsıyor. Gerçek PostgreSQL/PostGIS geçici kümesi bu oturumda açılmadığı için migration, indeks ve spatial sorgu entegrasyonu yeniden çalıştırılmadı.

Playwright tarayıcı testi yerel snapshot fikstürüyle çalıştı. API/DB arası gerçek entegrasyon için önceki denetim raporlarında kayıtlı 10 HTTP kontrolü bu oturumda yeniden çalıştırılmadı. Eski CI, Spark benchmarkı, Airflow scheduler ve Docker imajları uzaktan/yerel olarak çalıştırılmış sayılmaz.

## Sayılar

- Python: 44 başarılı, 1 atlandı, 0 başarısız.
- .NET: 6 başarılı, 0 başarısız.
- Playwright: 7 başarılı, 0 başarısız.
- Toplam test sonucu: 57 başarılı, 1 atlandı, 0 başarısız.
- Model tekrar üretimi bağımsız doğrulama olarak sayılmaz; mekânsal XGBoost yükleme kontrolü ayrıca başarısızdır.

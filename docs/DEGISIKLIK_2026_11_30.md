# Dosya bazlı değişiklik ve doğrulama

30 Kasım 2026. Başlangıç `15fcecd`, dal `audit/2026-11-29`. Aşağıdaki kontroller birbirinin yerine geçmez: birim test GEE erişimini, dag.test Docker zamanlayıcısını kanıtlamaz. Yeni kaynak, test, rapor ve kanıt dosyaları ayrı dalda; başlangıçtaki 281 veri/model/sonuç dosyasının hash’i değişmedi.

| Dosya | İşlem ve gerekçe | Gerçek kontrol / sınır |
|---|---|---|
| `.dockerignore` | Model/DB yedeği, anahtar ve geçici dosyaları imaj bağlamından dışlama. | Diff ve sakıncalı yol taraması; yeni imaj derlenmedi. |
| `.github/workflows/test.yml` | Airflow 3 loader ve bağımlılık taraması; yeni imaj için tarama işi. | Yerel loader geçti; bu dalın uzak CI işi henüz koşmadı. |
| `.gitignore` | Bundle, DB dump, özel anahtar ve logların yanlışlıkla eklenmesini engelleme. | 382 Git blob örüntü taraması; tam güvenlik garantisi değildir. |
| `Atlas_Denetim_2026_11_30.html` | Test edilen yeni adayın bağımsız, çevrimdışı demo kopyası. | Gerçek API üzerinde 7 Playwright; ayrıca file:// açılışı, dönem/kış uyarısı ve JS hatası kontrolü geçti. |
| `CALISTIRMA.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `DENEY_RAPORU.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `DUZELTME_TAKIBI.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `GELISTIRME_DURUMU.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `ONCE_BUNU_OKU.txt` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `README.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `airflow/Dockerfile` | Airflow 3.4.0; ML ortamını /opt/research altında ayrı tutma. | Yerel ayrı ortamda görev testleri geçti; Docker imajı bu tur derlenmedi. |
| `airflow/constraints-tested.txt` | İzole Airflow ortamının tam sürüm listesini sabitleme. | 132 Python paketinde bildirilen açık bulunmadı; imaj/OS taraması değildir. |
| `airflow/lst_pipeline.py` | Manuel beş aday görevi; max_active_runs=1; retry; yayın/eğitim ve DB erişimi yok. | dag.test başarı, failure ve no_change kanıtları. Scheduler/worker dağıtımı koşmadı. |
| `airflow/requirements.txt` | Airflow 3.4.0, SMTP 3.2.2 ve dnspython 2.9.2 sürümleri. | Aynı sürümlerde loader, gerçek görev ve bağımlılık taraması. |
| `api/Program.cs` | 404 il yok, 409 sürüm değişti, 503 etkin yayın yok ayrımı; 429 ProblemDetails. | 6 .NET ve gerçek izole DB/API durum kontrolleri geçti. |
| `compose.research.yaml` | Salt okunur proje, ayrı aday alanı ve yeni v3 volume; DB bilgilerini kaldırma. | Statik inceleme; mevcut volume korunur. Compose çalıştırılmadı. |
| `docs/AUDIT_2026_11_30.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `docs/DEGISIKLIK_2026_11_30.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `docs/GEE_KURULUM.md` | Gerçek erişim adımlarını koruma; eğitim için ayrıca onay gerektiğini açıklaştırma. | Şifre/token istenmedi; kurulum ve gerçek görev kullanıcı erişimi bekliyor. |
| `docs/MIMARI_VE_KAYNAKLAR.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `docs/TEKRAR_2026_11_30.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `docs/VERI_SOZLUGU.md` | Güncel bulguları ve sınırlılıkları yazma; eski raporu docs/archive altında koruma. | Kaynak CSV/JSON ve test kayıtlarıyla karşılaştırıldı; otomatik TÜBİTAK başvuru metni değildir. |
| `docs/plot_audit.py` | Gerçek kayıtlı CSV’lerden üç bilimsel grafiği PNG/SVG/PDF üretme. | 9 grafik dosyası üretildi; veri SHA’sı method.json içinde; görsel kontrol yapıldı. |
| `scripts/audit_existing.py` | Mevcut modelleri eğitmeden yükleyip veri/split/skor/kaynak incelemesini tekrar edilebilir yapma. | 24 mekânsal model; 30 skor kombinasyonu; mevcut veri takvimi ve model SHA kontrolü. |
| `scripts/benchmark_pixels.py` | Tam eski sahne kimlikleriyle seçime izin verme; eksik sahnede durma. | 18 kayıtlı sahne incelendi; büyük CSV yeniden indirilmedi. CLI/sözdizimi kontrolü. |
| `scripts/benchmark_repeated.py` | Yeni benchmarklarda Java, paket, RAM ve CPU ortamını kaydetme. | Kayıtlı 9 çıktı çifti 1e-9 içinde eşit; yeni zamanlama çalıştırılmadı. |
| `scripts/boundaries.py` | Ayrı --output zorunluluğu ve eski dosyayı koruma. | Sözdizimi/CLI incelemesi; sınır indirme yeniden çalıştırılmadı. |
| `scripts/dashboard_data.py` | Yeni değerlendirmeyi veri/model hash eşleşmesiyle ekleme; bağımsız mekânsal sonuçları seçme. | Aday snapshot üretimi, gerçek API ve tarayıcı doğrulaması. |
| `scripts/data_quality.py` | Takvimde yok olan dönemi QC nedeniyle boş LST’den ayırma; saatli tarihleri reddetme. | 7 kalite testi ve yeni tarih sözleşmesi; gerçek 2025/2026 takvim raporu. |
| `scripts/earthengine_export.py` | MODIS ölçek/QC, geçerli/total piksel, kapsam ve kompozit tarihi sözleşmesini düzeltme. | Yerel şema kontrolleri; GEE görevi koşmadı: ERİŞİM BEKLENİYOR. |
| `scripts/enrich_summer.py` | Kısmen boş Dynamic World olasılıklarındaki geçersiz değerleri de reddetme. | Sonsuz ve aralık dışı olasılık fikstürleri geçti; gerçek C/D indirilmedi. |
| `scripts/evaluate_temporal.py` | Naive olmayan gerçek hedefleri koruma; atomik yeni çıktı; eğitim tarihi/kesim yılı ayrımı. | Eski 21.468 tahmin tolerans içinde eşleşti; 9 ve 17 Kasım gerçek gözlemleriyle frozen inference. |
| `scripts/evaluation_cohorts.py` | Üç ortak model, iki ortak model ve naive bulunmayan örneklemleri ayırma; bias ve blok bootstrap. | Eksik referans, eşleşmeyen hedef, duplicate ve metrik testleri geçti; güven aralığı keşifseldir. |
| `scripts/import_ee.py` | GEE CSV şemasını doğrudan il serisine uygun hale getirme; ayrı, atomik çıktı ve kaynak SHA. | Yerel sözleşme testleri; gerçek GEE CSV erişimi yok. |
| `scripts/integration_check.py` | Üretim ortam değişkenlerini devralmayan geçici DB; dump/restore, rollback, kesinti, kapsam testleri; zorunlu yeni --out. | Gerçek izole PostGIS testi geçti; son çıktı-koruma kontrolü ayrıca geçti. Kullanıcı DB yedeği kullanılmadı. |
| `scripts/isolated_pipeline.py` | İzole görev alanı, sabit komut listesi, kilit, atomik çıktı ve tekrar çalıştırma kayıtları. | Gerçek beş görev geçti. Son web/requirements hash koruması unit testinde doğrulandı; bu son eklemeden sonra DAG bütünü yeniden koşulmadı. |
| `scripts/modis.py` | Tek piksel verisini mevcut arşiv yerine zorunlu yeni --output yoluna yazma. | Sözdizimi/CLI kontrolü; tek piksel indirme yeniden koşulmadı. |
| `scripts/provenance.py` | Başarısız adayın yarım klasörünü temizleyip yalnızca yeni dizine atomik tamamlama. | Enjekte hata → geri alma → başarılı retry → mevcut çıktı reddi testi geçti. |
| `scripts/province_archive.py` | Ham bant SHA, kaynak sahne/grid, izole cache, --after ve yalnız seçilen sahneleri birleştirme. | 17 Kasım 6 gerçek karo/12 bant indirme; 81 il kaydı; yeni CSV kalite kontrolü. |
| `scripts/publish.py` | Yayınlanabilir il/model/ufuk kapsamını koruma; beklenen aktif sürümü doğrulayan eski sürüme dönüş. | İzole DB’de kapsam azalması ve stale rollback reddi, başarılı geri dönüş. Üretim yayını yok. |
| `scripts/run_update.py` | Yeni değerlendirme dizinini aday snapshot/HTML üretimine bağlama. | Gerçek aday üretildi; snapshot/API/tarayıcı eşleşmesi geçti. |
| `scripts/snapshot.py` | Değerlendirme dizinini açık parametreyle alma. | Hash kontrollü snapshot ve bağımsız HTML üretimi. |
| `scripts/spatial_data.py` | Mevcut veri dosyasının üzerine yazmayı reddetme. | Sözdizimi incelemesi; eski verinin SHA’sı değişmedi. |
| `scripts/spatial_train.py` | Gelecek eğitimler için zorunlu ayrı --out, model/sonuçları aday altında tutma. | Sözdizimi/CLI; bu tur hiçbir eğitim yapılmadı. |
| `scripts/summer_archive.py` | Çok yıllı mekânsal veriyi zorunlu yeni --output ile koruma. | Sözdizimi/CLI; mevcut çok yıllı verinin bağımsız analizi yapıldı, indirme tekrarlanmadı. |
| `scripts/temporal_features.py` | Çok değişkenli veriyi zorunlu ayrı --output ile koruma. | Sözdizimi/CLI; mevcut MOD09A1 ve ERA5 kaynağı belgeli, yeniden indirme yok. |
| `scripts/test_compose.ps1` | Benzersiz test proje adı; mevcut container/volume varsa durma. | Statik inceleme; PowerShell/Docker bulunmadığından çalışma kanıtı yok. |
| `scripts/topography.py` | Ayrı --out, mevcut dosya koruması. | Sözdizimi/CLI; gerçek kaynak saf SRTM olarak sunulmadı. |
| `scripts/update_forecasts.py` | Model oluşturma tarihi yanında training_end_year taşıma. | Yeni aday CSV/snapshot/arayüz alanı doğrulandı. |
| `tests/airflow_acceptance.py` | Yeni test metadata alanı; gerçek success/no_change ve açık bozuk fikstürle failure senaryoları. | Üç senaryo Airflow 3.4.0 altında koştu; üretimden bağımsız. |
| `tests/test_audit.py` | 13 yeni regresyon/sözleşme/güvenlik testi; Windows’ta Linux Airflow symlink testi ayrı tutulur. | Linux’ta 13/13 geçti. Windows çalıştırılmadı; beklenen 12 test + 1 Linux test skip. |
| `web/playwright.config.ts` | Yeni test raporunu ayrı ortam değişkeniyle yönlendirme. | Eski rapor korunarak yeni 7 test sonucu yazıldı. |
| `web/src/Province.tsx` | 2026 örneklemi/son hedef, MAE/R²/bias/kış hatası ve eğitim veri yılı gösterimi. | 7 Playwright, çevrimdışı gerçek Erzurum h4 ekranı. |
| `web/src/main.tsx` | Sonsuz/NaN metrikleri geçerli sayı gibi göstermeme; bağımsız veri yılı seçimi. | Derleme, gerçek API tarayıcı testi ve hata/yıl fikstürü. |
| `web/tests/atlas.spec.ts` | Eksik değerlendirme, ayrı veri yılı ve yayın/API akışı regresyon kontrolleri. | 7/7 geçti; fikstürler bilimsel veri olarak kullanılmadı. |

## Kanıt dosyaları

`results/audit-2026-11-29/` altında `evidence/` (CI, yedek, kalite, hash, Airflow, taramalar), `incoming/` (gerçek 17 Kasım CSV ve kaynak), `temporal-2026/` ve `temporal-2026-11-17/` (iki ayrı dönem), `spatial/` ve `datasets/` (30 mevcut skor ve kaynak sözlüğü), `integration/` (izole DB/API/browser), `api-unit/` (6 .NET), `candidate/` (etkinleştirilmemiş yayın), `figures/` (gerçek CSV grafikleri) bulunur. Eski dokümanlar `docs/archive/*_2026_11_24.md` olarak kopyalandı.

Son dosya-koruma, CLI ve test kontrolleri `evidence/final-checks.json` içindedir. Yeni kodun tamamı için Windows/uzak CI/Docker kanıtı henüz yok.

## Başarısız denemeler ve geri alma

İlk yerel testte hata mesajı eşleşmesi düzeltildi. İzole PostGIS kurulumunda kontrol dosyası, tarayıcı kurulumunda Chromium eksikliği giderildi. Airflow testinde DAG dizini ve yeni loader API’si düzeltildi. Bunlar başarı sayısına dahil değildir. Son unit test kaydı `audit-tests-final.txt` dosyasıdır.

Geri alma: başlangıç commitinden ayrı clone/worktree veya doğrulanmış bundle aç; mevcut kullanıcı klasörüne reset/clean uygulama. Yeni aday otomatik etkinleştirilmez. DB dump teslim paketine eklenmez. Ayrıntılı 15 açık iş ve nedenleri `AUDIT_2026_11_30.md` içindedir.

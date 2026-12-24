# Düzeltme günlüğü

## 24 Aralık 2026, GitHub testlerinden sonra

| Dosya | Değişiklik | Neden |
|---|---|---|
| `airflow/Dockerfile`, `requirements.txt`, `constraints-tested.txt` | Airflow 3.4.0 yerine 3.4.1 | 3.4.0'da orta düzey güvenlik açığı duyuruldu (CVE-2026-101030) |
| `web/src/main.tsx` | Yeni sahne tablosu yatay kaydırma alanına alındı | Yazı tipi geniş olan telefonlarda sayfa yana taşıyordu |
| `scripts/isolated_pipeline.py` | Klasör yolları karşılaştırmadan önce tam yola çevriliyor | Windows'un kısa yollarında (`RUNNER~1`) geçerli aday reddediliyordu |
| `tests/test_archived_models.py` | Arşivdeki 12 modelin açılmaması şart koşulmuyor. Listede olmayan her model açılmalı, arşiv dosyaları değişmemiş olmalı | Dosyalar temiz Linux ortamında açılıyor. 23 Aralık'taki "açılmıyor" tespiti yalnızca geliştirme bilgisayarı için geçerli |
| `.github/workflows/test.yml`, `scripts/ci_annotations.py` | Kalan testler GitHub sayfasında gösteriliyor | Hatalar okunabilsin |
| `.gitattributes` | Satır sonları dönüştürülmüyor | SHA-256 denetimleri bozulmasın |
| `README.md`, `docs/images` | Yeni proje sayfası | GitHub sunumu |

## 23 Aralık 2026

Uydu verisi, model ağırlıkları ve Atlas HTML dosyaları değişmedi. Uygulama kodunda bir satır değişti. Eğitim, veri indirme ve GitHub'a gönderim yapılmadı. Hiçbir proje dosyası silinmedi. Canlı testler ayrı test veritabanlarında yapıldı, ardından 5281'deki kurulu uygulama bu sürüme geçirildi.

| Dosya | Değişiklik | Neden | Doğrulama |
|---|---|---|---|
| `tests/test_daily_inference.py` (yeni) | 5 test: takvim ve yıl geçişi, dört dönem sınırı, İstanbul gece yarısı, gelecekteki gözlemin reddi, tekrar çalıştırma ve bozuk aday | V11.6 günlük tahmininin kalıcı testi yoktu | 5/5 geçti |
| `tests/test_archived_models.py` (yeni) | Açılmayan XGBoost dosyaları arşiv listesiyle aynı olmalı | Yeni bir modelin bozulması fark edilsin | Geçti |
| `docs/ARSIV_XGBOOST_MODELLERI.json` (yeni) | 12 eski dosyanın adı, SHA-256 özeti ve hatası | Arşiv olarak işaretleme. Dosyalar yerinde duruyor | Yukarıdaki test |
| `api/Program.cs` | Veritabanı adı çözümlenemediğinde de 503 yanıtı (`SocketException`) | Docker'da veritabanı durunca API boş 500 dönüyordu | Yeni test eski kodda başarısız, yeni kodda başarılı. Canlı kesinti denendi |
| `deploy/start-v11-staging.ps1` | Kurulu sistemin parola dosyası yolları JSON çıktısından okunuyor | Windows PowerShell 5.1 komuttaki tırnakları bozduğu için betik, kurulu sistemde ikinci kez açılmıyordu | Kurulu sistemde çalıştı |
| `api.Tests/ContractTests.cs` | `/api/daily-forecasts` ve kesinti yanıtı için iki test | Uçlar test edilmiyordu | 10/10 geçti |
| `web/tests/offline-html.spec.ts` | Tahmin ufku bittikten sonra tarihli son hesaplama açılabiliyor | Jüri gösterimi bu ekrana dayanıyor | Geçti |
| `.github/workflows/test.yml` | pytest, 25 Kasım 2026 yayını ve bu yayının tarayıcı testleri için gereken ayarlar | 6 test atlanıyor, eski yayın yükleniyordu | Adımlar yerelde çalıştırıldı. 24 Aralık'ta GitHub üzerinde geçti |
| `setup.ps1` | `requirements-dev.txt` kuruyor ve pytest çalıştırıyor | Temiz kurulumda test adımı hata veriyordu | Temiz kopyada baştan sona çalıştı |
| `results/benchmark-2026-12-23` (yeni) | Spark ve Pandas ölçümleri | Ölçüm yinelendi | Sonuçlar eşit |
| README, `ONCE_BUNU_OKU.txt`, `docs/` raporları, `docs/SUNUM.md` | V11.6 durumuna getirildi | Eski ve çelişkili bilgiler vardı | Sayılar dosyalardan yeniden hesaplandı |
| `docs/archive/` | README, sunum ve nihai raporun eski metinleri eklendi | Önceki kayıtlar kaybolmasın | — |
| `PAKET_KONTROL.json` | Yeni dosya özetleri | Dosyalar değişti | Paket doğrulaması |

İlk denemede iki test hatası çıktı ve nedenleri giderildi:

- Günlük arşivin dosya adı iki model özetini ve veri özetini içeriyor. Windows geçici klasöründe 260 karakter sınırını aştı. Test kısa kimlik kullanıyor. Uygulama Linux konteynerinde çalıştığı için kod değişmedi.
- 2026 değerlendirmesini denetleyen tarayıcı testi, güncel yayında `LST_RECENT_EVALUATION` ayarını istiyor. Ayar CI'a eklendi.

---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Düzeltme ve Değişiklik Günlüğü — 5 Aralık 2026

## Kapsam

Bu denetim, 30 Kasım denetiminden sonra sağlanan proje kopyası üzerinde yapıldı. Çalışma başlamadan 22.327 dosyalık, 1.270.829.029 baytlık yedek oluşturulup dosya kümesi ve SHA-256 değerleri doğrulandı. Kopyada .git olmadığı için güncel dal/diff durumu saptanamadı.

## Proje içinde oluşturulan belgeler

| Dosya | Değişiklik |
|---|---|
| docs/PROJE_ILK_DENETIM.md | Kök klasör, ilk bulgular, bileşen durumu, yedek ve sınırlar. |
| docs/MODEL_DOGRULAMA.md | 2024–2025 ve 2026 dondurulmuş model tekrarları; Seasonal Naive kohortları; kış ve mekânsal model yükleme sonuçları. |
| docs/VERI_KALITESI.md | MODIS dönem/veri kalitesi, eksik dönemler, Landsat pilot kapsamı ve çevresel kaynaklar. |
| docs/GUVENLIK_DENETIMI.md | Python, Airflow, npm, NuGet taramaları; anahtar örüntü taraması; kalan çalışma zamanı sınırları. |
| docs/TEST_SONUCLARI.md | Python/.NET/Playwright testleri, üretim derlemesi, yeniden değerlendirme ve çalıştırılamayan kontroller. |
| docs/DUZELTME_GUNLUGU.md | Bu dosya; değişikliklerin kapsamı ve tekrarlanabilir kanıt. |
| docs/NIHAI_PROJE_RAPORU.md | 25 denetim sorusunun kanıta dayalı yanıtı, öncelik ve sunuma hazırlık kararı. |

## Sınırlı ortam düzeltmesi

- Denetim için çalışma alanında yeni bir Python sanal ortamı oluşturuldu; projedeki bozuk .venv silinmedi veya değiştirilmedi.
- Tam paket taraması bu geçici venv’de pip 24.2 için 6 bilinen advisory buldu. Aynı çalışma venv’inde pip 26.3’e güncellendi; yeniden taramada 76 paket için bilinen açık bulunmadı.
- requirements.txt, requirements-dev.txt, model dosyaları veya kaynak kodu güncellenmedi.
- Frontend derlemesi work/frontend-build klasörüne yönlendirildi. Playwright raporları ve model değerlendirme çıktıları work altında kaldı.
- .NET testleri api/bin, api/obj, api.Tests/bin ve api.Tests/obj gibi derleme klasörlerine geçici çıktı üretti. Bunlar kaynak/veri dosyası değildir ve proje teslimi olarak eklenmedi.

## Düzeltilmeyen doğrulanmış bulgular

- Dört mekânsal XGBoost .joblib artefaktı güncel Windows ortamında yüklenmedi. Kaynak ortam sürümü belgelenmediğinden; orijinal uyumlu ortamla kurtarma veya yeniden eğitim gerekir. Bu denetimde eğitim yasaktı; dosya değiştirilmedi.
- 2025 il MODIS arşivindeki 18, 2022’deki 6 ve 2023’teki 2 dönem eksikliği veri boşluğu olarak korundu. Yeni uydu ölçümü edinilmedi ve gözlem uydurulmadı.
- Tarihsel İstanbul 2023 389/400 sayısının kaynak CSV’si mevcut kopyada bulunmadığından yeniden hesaplanmadı.
- Docker engine, canlı PostgreSQL/PostGIS, Airflow scheduler ve GEE projeleri çalıştırılmadı/erişilebilir değildi. Bu alanlar tamamlandı olarak gösterilmedi.

## Koruma ve yayın durumu

507 mevcut kaynak/belge dosyasının başlangıç yedeğiyle SHA-256 eşleşmesi raporlar yazılmadan önce doğrulandı; 7 yeni rapor dosyası bu başlangıç listesine dahil değildir. Bilimsel veri ve model ağırlıklarında değişiklik yapılmadı. Veritabanı/volume, Compose up/down, GEE görevi ve GitHub push çalıştırılmadı.

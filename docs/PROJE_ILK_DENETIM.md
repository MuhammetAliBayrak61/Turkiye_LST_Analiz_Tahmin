# İlk denetim — V11.6, 23 Aralık 2026

İncelenen sürüm `Bitirme Projesi 21 12 2026 V11.6.zip` paketidir. "son deneme" klasörünün 1.311 dosyası bu paketle SHA-256 düzeyinde aynı çıktı. Düzeltmeler ayrı bir kopyada yapıldı, "son deneme" ve ZIP geri dönüş noktası olarak değişmeden duruyor. Klasörde `.git` olmadığı için Git durumu incelenemedi.

| Bileşen | Durum | Başlangıçta bulunan |
|---|---|---|
| MODIS il verisi (`results/v10/province-source.csv`) | TAMAMLANDI VE DOĞRULANDI | 31.026 satır, 81 il, 30.423 geçerli LST, tekrarlı il-dönem yok |
| Zamansal modeller (`models/province-*`) | TAMAMLANDI VE DOĞRULANDI | Üç başlangıç tarihinde kayıtlı tahminler yeniden üretildi, en büyük fark 0,000005 °C |
| Mekânsal A/B/C/D (`results/spatial-experiments/gee49-abcd-20261205-v1`) | TAMAMLANDI VE DOĞRULANDI | 49 sahne, 9.690 ortak satır. Yeni model dosyaları açılıyor |
| Eski XGBoost anlık görüntüleri | HATALI | 12 `.joblib` dosyası bu Windows bilgisayarında açılmıyor (24 Aralık: Linux'ta açılıyor) |
| Günlük tahmin (`scripts/daily_inference.py`) | TAMAMLANDI ANCAK TEST EKSİK | Kalıcı test yoktu. 27 Aralık 2026'dan sonra yeni değer üretmiyor |
| ASP.NET Core API (`api/Program.cs`) | HATALI | 8 sözleşme testi geçti, günlük tahmin ucunun testi yoktu. Canlı denemede veritabanı durunca 503 yerine boş 500 döndü |
| React arayüzü (`web/src`) | TAMAMLANDI VE DOĞRULANDI | Derleme ve çevrimdışı Atlas testi geçti |
| `setup.ps1` | HATALI | `requirements.txt` pytest içermiyor. `tests/test_v11.py` pytest istediği için temiz kurulumda test adımı hata verir |
| GitHub Actions (`.github/workflows/test.yml`) | HATALI | `unittest` 103 testin 6'sını çalıştırmıyordu. API testi 2025'te biten eski yayını yüklüyordu |
| PostGIS, Airflow, Docker | TAMAMLANDI VE DOĞRULANDI | Boş veritabanından kuruldu ve çalıştı. [Test sonuçları](TEST_SONUCLARI.md) |
| Spark | TAMAMLANDI VE DOĞRULANDI | Ölçüm yinelendi, Pandas ile aynı sonuç |
| Zorunlu belgeler, README, sunum | HATALI | 24 Kasım, 5 ve 13 Aralık'ta kalmıştı. C/D deneylerini yapılmamış gösteriyordu |

---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Türkiye LST Bitirme Projesi — İlk Denetim

**Denetim tarihi:** 5 Aralık 2026  
**Kök klasör:** `C:\Users\bayra\Desktop\Bitirme_Projesi_Denetim_2026_11_30`  
**Durum:** İlk fotoğraf, kaynak ve veri dosyalarında değişiklik yapılmadan kaydedildi.

## Başlangıç ve koruma

Kök dizinde beklenen `api`, `api.Tests`, `airflow`, `data`, `docs`, `models`, `scripts`, `sql`, `tests`, `web`, `.github` ve araştırma çıktıları doğrulandı. Klasör, açık proje olarak doğrulandı.

Proje üzerinde değişiklikten önce 22.327 dosyanın tamamı, toplam 1.270.829.029 bayt ile çalışma alanındaki `work/Bitirme_Projesi_Denetim_2026_11_30_pre-audit` konumuna kopyalandı. Her dosyanın SHA-256 değeri ve dosya kümesi karşılaştırıldı; yedek doğrulandı. Denetim sonrasında kaynak ve belgelerden oluşan 507 dosyanın yedekle adı ve SHA-256 düzeyinde eşleştiği de kontrol edildi; bu denetim sırasında kaynak kodu veya bilimsel veri değiştirilmedi.

Bu proje kopyasında `.git` metadata’sı bulunmuyor. Dolayısıyla `git status`, dal, HEAD ve mevcut değişiklikler doğrulanamıyor. Eski belgelerdeki `15fcecd` ve `audit/2026-11-29` bilgileri tarihsel kanıttır; bu kopyanın bugünkü Git durumu olarak sunulamaz.

## Bileşen envanteri

| Bileşen ve kanıt | Durum | İlk bulgu |
|---|---|---|
| Python veri/model kodu — `scripts/`, `tests/`, `requirements.txt` | **KISMEN TAMAMLANDI** | Dönem ve veri kalite kontrolleri, kayıtlı LSTM/XGBoost çıkarımları ve testler mevcut. Projedeki `.venv` başka bir eski klasöre/Windows Store Python’a işaret ettiği için açılamadı; doğrulama için ayrı çalışma venv’i kuruldu. |
| Zamansal LST — `models/{uni,common,multi,province}-*`, `scripts/evaluate_temporal.py` | **DOĞRULANDI** | Dondurulmuş modeller yüklenip 2024–2025 ve 2026 gözlem adaylarında yeniden değerlendirildi; eğitim yapılmadı. 2025 veri arşivi eksikleri Seasonal Naive ortak örneklemini kısaltıyor. |
| Mekânsal pilot modeller — `results/revision/spatial-blocked/`, `scripts/audit_existing.py` | **BAŞARISIZ / KISMEN DOĞRULANDI** | Saklanan skor tabloları ve SHA’lar var. Dört mekânsal XGBoost `.joblib` dosyası Windows doğrulama ortamında yüklenirken `XGBoosterUnserializeFromBuffer: input stream corrupted` hatası verdi; bu nedenle mekânsal skorlar yeni ortamda modelden tekrar üretilemedi. |
| MODIS — `data/province-modis.csv`, `results/audit-2026-11-29/incoming/province-modis-2026-11-17.csv` | **KISMEN DOĞRULANDI** | 81 il ve 2026’da il başına 41 dönem kaydı var; geçerli gözlem sayısı iller arasında 36–41. 2025 arşivinde 18 dönem eksik; 2022 ve 2023’te de boşluklar var. |
| Landsat/Sentinel mekânsal veri — `data/spatial-Antalya.csv`, `data/spatial-Erzurum.csv`, `data/summer.csv` | **KISMEN TAMAMLANDI** | Mevcut tek sahne örnekleri ve çok yıllı sınırlı sahalar pilot niteliğinde. Türkiye’nin tamamını kapsayan 300 m tahmin haritası değil. Eski 2023 İstanbul CSV’si bu kopyada bulunmadığından 389/400 tarihsel kayıt ham veriden yeniden sayılamadı. |
| Ek çevresel özellikler — `data/modis-multi.csv`, `data/summer.csv` | **KISMEN DOĞRULANDI** | NDVI/NDBI, rakım/eğim ve Open-Meteo ERA5-Land yeniden analiz değişkenleri mevcut deneylere göre ayrılmış. GEE Dynamic World ve GEE ERA5-Land C/D çıktıları yok. |
| GEE — `scripts/earthengine_export.py`, `docs/GEE_KURULUM.md` | **ERİŞİM BEKLİYOR** | Doğrulanmış kullanıcı projesi/kimlik bilgisi verilmedi; veri aktarımı ve C/D deneyleri tamamlanmış sayılamaz. |
| ASP.NET API — `api/Program.cs`, `api.Tests/ContractTests.cs` | **TEST EDİLDİ** | 6 .NET testinin tümü geçti. Test bağlantısı erişilemeyen `127.0.0.1:1` adresine yönlendiriliyor; gerçek kullanıcı veritabanı kullanılmadı. |
| React/TypeScript — `web/src/`, `web/tests/atlas.spec.ts` | **KISMEN DOĞRULANDI** | Üretim derlemesi ve 7 tarayıcı testi geçti. Tarayıcı testleri yerel snapshot fikstürlü API ile çalıştı; canlı API/PostGIS entegrasyonu değildir. |
| PostgreSQL/PostGIS — `sql/`, `compose.yaml` | **DOĞRULANAMADI** | Gerçek veritabanı/volume’a dokunulmadı. Docker Linux motoru erişilemedi; ana Compose yapılandırması `LST_DB_PASSWORD` verilmediği için çözümlenemedi. |
| Spark — `scripts/benchmark*.py`, `results/revision/benchmark-real/` | **TAMAMLANDI ANCAK BU TUR TEST EKSİK** | Önceki denetim çıktılarında gerçek kaynak envanteri ve Pandas/Spark eşitliği var; bu oturumda Spark zamanlama deneyi tekrarlanmadı. |
| Airflow — `airflow/`, `tests/airflow_acceptance.py` | **KISMEN TAMAMLANDI** | DAG ve ayrı sabitlenmiş ortam mevcut. Windows testinde Linux/WSL dosya bağlantısı gerektiren tek test atlandı; çalışan Airflow scheduler/worker doğrulanmadı. |
| Docker/CI — `Dockerfile`, `compose*.yaml`, `.github/workflows/test.yml` | **DOĞRULANAMADI** | Araştırma Compose tanımı statik olarak çözümlendi. Docker motoru bulunmadığından imaj, servis ve uzak GitHub Actions bu turda çalıştırılamadı. |

## Başlangıçta kayda alınan kritik sınırlamalar

- Yerel `.venv` kullanılamıyor; güvenli denetim için proje dışı geçici sanal ortam kullanıldı.
- Güncel Git durumu bu klasör için erişilebilir değil.
- 2026’da “81 ilin hepsinde 39 geçerli ölçüm” genellemesi doğru değil: 39 geçerli LST’si olan 10 il var; diğer illerde 36, 37, 40 veya 41 geçerli değer bulunuyor.
- 2025 MODIS arşivi 46 beklenen dönemden 28’ini içeriyor; 2022’de 40, 2023’te 44, 2024’te 46 dönem var. Boşluklar gerçek veri eksikliği olarak korunmalı.
- İstanbul 2023 için 389/400 sayısı eski kaynak kataloğu ve raporlarda kayıtlı; mevcut kopyada ham `data/spatial-İstanbul.csv` yok. Bu nedenle tarihsel sayıyı bağımsız biçimde yeniden üretmek mümkün değil.
- Mekânsal XGBoost `.joblib` kayıtları güncel Windows ortamında açılamadı. Model dosyalarının hash’i eski doğrulama tablosuyla eşleşiyor; olası XGBoost/pickle taşınabilirlik uyumsuzluğu kök nedeni henüz belirlenmedi.
- GEE C/D, gerçek PostGIS/Compose çalıştırması ve bütün ülke 300 m harita kapsamı mevcut kanıtla tamamlanmış sayılamaz.

## Test başlangıç özeti

Bu rapor hazırlanırken ilgili Python testleri, .NET testleri, web üretim derlemesi ve 7 Playwright testi çalıştırıldı. Python testleri 45 toplam, 44 başarılı ve Windows’ta çalışmayan Linux/WSL Airflow testinden bir atlama verdi. Tam komut ve sonuçlar `docs/TEST_SONUCLARI.md` içinde; model yeniden değerlendirmesi `docs/MODEL_DOGRULAMA.md` içinde kaydedildi.

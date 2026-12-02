# Türkiye Yüzey Sıcaklığı Atlası

MODIS il ortalamalarıyla 81 ilde zamansal tahmin; Antalya, Erzurum ve İstanbul'da Landsat/Sentinel tabanlı 300 m mekânsal karşılaştırma. **LST yüzey sıcaklığıdır; hava sıcaklığı değildir.**

30 Kasım 2026 inceleme adayı. ZIP'i yeni bir klasöre çıkar, **`Atlas_Denetim_2026_11_30.html`** dosyasını aç. Mevcut veri, model ve arşivler korunmuştur. Yeni 2026 gözlemleri 17 Kasım'a kadar ayrı aday dosyadadır. Git push, eğitim ve üretim yayını yapılmadı.

| Belge | İçerik |
|---|---|
| [Denetim ve açık işler](docs/AUDIT_2026_11_30.md) | On aşama, kanıt, sınırlılık ve yapılamayan 15 iş |
| [Dosya bazlı değişiklikler](docs/DEGISIKLIK_2026_11_30.md) | Hangi dosya neden değişti ve nasıl test edildi |
| [Kurulum, tekrar ve demo](docs/TEKRAR_2026_11_30.md) | Windows/Linux, eğitim yapmadan değerlendirme, Airflow/API testleri |
| [Veri sözlüğü](docs/VERI_SOZLUGU.md) | Kaynak, sürüm, lisans, tarih, kalite ve çözünürlük |
| [Mimari ve kaynaklar](docs/MIMARI_VE_KAYNAKLAR.md) | Eğitim/test ayrımları, model yapısı ve gerçek kaynakça |
| [GEE kurulumu](docs/GEE_KURULUM.md) | Giriş kullanıcı tarafından yapılır; gizli bilgi paylaşılmaz |

Eski ortak 2026 örneklemi **1 Ocak–26 Haziran** dönemidir: XGBoost ortalama RMSE 5,08 °C, LSTM 5,97 °C. Kesilme, 2025'teki eksik Seasonal Naive referanslarından kaynaklanıyordu. Yeni rapor bu karşılaştırmayı korur; gerçek hedefi bulunan iki model için 17 Kasım'a kadar ayrıca test verir. Farklı örneklemler model iyileşmesi gibi sunulmaz. Soğuk illerde kış hataları ve Antalya'nın negatif R²'si açıkça gösterilir.

26 Kasım'daki mevcut main GitHub Actions çalışması Windows/Linux, API, tarayıcı ve Docker build adımlarında başarılıydı. Bu değişiklikler için 34 ilgili Python testi, 6 .NET testi, 7 tarayıcı testi ve izole DB kontrolleri çalıştırıldı. Ayrıntılar `results/audit-2026-11-29/` altında. Yeni dalın uzak CI ve yeni Docker Compose çalışması henüz yok. Airflow 3.4.0 görev zinciri izole `dag.test` ile doğrulandı; bu çalışan Compose zamanlayıcısının kanıtı değildir.

**Bekleyenler:** GEE C/D gerçek verisi ve deneyleri; ayrı onaylı yeniden eğitim ve iyileşme; 81 ilde 300 m mekânsal genelleme; yeni Windows/CI/Docker dağıtım doğrulaması; kullanıcının gerçek DB yedeğiyle restore. Tam liste denetim raporundadır. TÜBİTAK için otomatik başvuru metni hazırlanmadı.

Python **3.12** ve `requirements.txt` sürümlerini kullan. `setup.ps1` mevcut kurulumu kontrol eder. Eğitim/yayın komutlarını izinsiz çalıştırma. Eski raporlar `docs/archive/` altında; `Atlas.html` ve `Atlas_2026_Aday.html` eski teslimlerdir.

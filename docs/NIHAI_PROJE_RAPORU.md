# Nihai proje raporu — V11.6, 23 Aralık 2026

**Karar:** Proje jüriye gösterilebilir durumda. Çevrimdışı Atlas, canlı API, PostGIS, Airflow ve arayüz 23 Aralık'ta bu bilgisayarda çalıştırıldı ve testlerden geçti. Kış hatası, negatif mekânsal R² ve doğrulanmış ileri tahminin olmaması sunumda açıkça söylenmeli.

## Yönetici özeti

1. **Başlangıç durumu:** V11.6 çalışıyordu. Raporlar, README ve sunum eskiydi, testlerde boşluk vardı.
2. **Kritik sorunlar:** C/D deneylerini yapılmamış gösteren raporlar, temiz kurulumda hata veren `setup.ps1`, 6 testi atlayan CI, 12 açılmayan eski model dosyası, veritabanı durduğunda boş 500 yanıtı dönen API, kurulu sistemde ikinci kez açılmayan başlatma betiği.
3. **Düzeltmeler:** Belgeler yenilendi, 9 yeni test eklendi, CI, `setup.ps1`, başlatma betiği ve API'nin kesinti yanıtı düzeltildi, eski modeller arşiv diye işaretlendi.
4. **Tekrar doğrulananlar:** MODIS sayıları, zamansal ve mekânsal metrikler, kayıtlı tahminler, API, PostGIS, Airflow, arayüz, Spark ölçümü.
5. **Bilimsel sonuç:** 2024–25'te LSTM (RMSE 4,23 °C), 2026'da XGBoost (5,34 °C) daha iyi.
6. **Testler:** Python 109/109 (biri Linux konteynerinde), .NET 10/10, gerçek API ile tarayıcı 17/17.
7. **Çözülemeyenler:** 2025 veri boşluğu, kış hatası, ileri tahmin doğrulaması, ikinci bilgisayarda kurulum.
8. **Earth Engine:** C/D deneyleri tamamlandı. Eksik dönemlerin doldurulması ve kota ölçümü yapılmadı.
9. **Sunuma hazırlık:** Çevrimdışı ve canlı gösterim bu bilgisayarda hazır.
10. **Bu raporun konumu:** `docs/NIHAI_PROJE_RAPORU.md`

## 25 sorunun yanıtı

| No | Soru | Durum | Yanıt ve kanıt |
|---:|---|---|---|
| 1 | Başlangıçta ne çalışıyordu? | DOĞRULANDI | Zamansal modeller, 49 sahneli mekânsal deney, API sözleşmeleri, arayüz ve çevrimdışı Atlas. [İlk denetim](PROJE_ILK_DENETIM.md) |
| 2 | Ne kısmen tamamlanmıştı? | DOĞRULANDI | Günlük tahmin (testi yoktu), CI, kurulum betiği, belgeler |
| 3 | Ne hiç yapılmamıştı? | DOĞRULANDI | 81 ilde 300 m harita, Terra yerine başka uyduya geçiş, internete yayın, ikinci bilgisayarda kurulum |
| 4 | Hangi hatalar bulundu? | DOĞRULANDI | Eski raporlar, 6 testi atlayan ve eski yayını yükleyen CI, bozuk `setup.ps1` test adımı, 12 açılmayan model dosyası, veritabanı kesintisinde 503 yerine boş 500 yanıtı, kurulu sistemde açılmayan `deploy/start-v11-staging.ps1` |
| 5 | Hangileri giderildi? | DÜZELTİLDİ VE TEST EDİLDİ | Eski modeller dışında hepsi. Onlar onarılmadı, arşiv diye işaretlendi. CI, GitHub üzerinde çalıştırılmadı |
| 6 | Hangi dosyalar değişti? | DOĞRULANDI | [Düzeltme günlüğü](DUZELTME_GUNLUGU.md). Uygulama kodunda yalnızca `api/Program.cs` içinde bir satır değişti. Veri ve modeller aynı |
| 7 | Yeni özellik eklendi mi? | DOĞRULANDI | Hayır. Test ve belge eklendi |
| 8 | Hangi testler çalıştı? | DOĞRULANDI | Python, .NET, tarayıcı, derleme, lint, bağımlılık taraması, canlı API, PostGIS, Airflow, yayın geri alma, veritabanı kesintisi, Spark. [Test sonuçları](TEST_SONUCLARI.md) |
| 9 | Kaçı başarılı? | DOĞRULANDI | 136 testin tamamı geçti: 109 Python, 10 .NET, 17 tarayıcı |
| 10 | Hangi modeller yeniden değerlendirildi? | DOĞRULANDI | LSTM, XGBoost, Seasonal Naive ve iki A/B/C/D deneyinin kayıtlı tahminleri. Eğitim yapılmadı |
| 11 | Performans nasıl değişti? | DOĞRULANDI | Değişmedi, model ve veri aynı |
| 12 | Negatif R² neden? | KISMEN DOĞRULANDI | İstanbul B'de R² −0,10, yanlılık +4,14 °C. Ortanca rakım eğitimde 1.669 m, testte 95 m. En olası neden rakım ilişkisinin taşınmaması, kesin kanıt yok |
| 13 | Seasonal Naive referansı neden eksik? | DOĞRULANDI | 2026'da 5.824 eksik referansın 5.796'sında dönem arşivde yok, 28'i maskeli. 39/20/19 örneği Eskişehir ve İstanbul'da görülüyor. Kod hatası yok |
| 14 | 2024–25 testleri güvenilir mi? | KISMEN DOĞRULANDI | Eğitim 2022'de bitiyor, sızıntı bulunmadı. Dönem daha önce incelendiği için kör test değil |
| 15 | 2026 arşiv ve ileri tahmin ayrılmış mı? | DOĞRULANDI | Arayüz testleri ayrımı denetliyor. Hedefinden önce üretilen 322 tahminin hiçbiri henüz gerçek ölçümle eşleşmedi (`results/v11/audit.json`) |
| 16 | Landsat 300 m analizi doğru mu? | KISMEN DOĞRULANDI | Hücre sayıları ve metrikler doğru. İstanbul'da elenen 11 hücrenin ham kaydı pakette yok. Pilot alanlar ili temsil etmez |
| 17 | MODIS ortalamaları doğru mu? | KISMEN DOĞRULANDI | Satır, dönem, kalite kuralları ve testler doğru. Bütün ham karolar yeniden işlenmedi |
| 18 | GEE nedeniyle ne bekliyor? | KISMEN DOĞRULANDI | C/D bitti. Eksik MODIS dönemlerinin doldurulması ve kota ölçümü yapılmadı |
| 19 | Backend, frontend ve PostGIS? | DOĞRULANDI | Boş veritabanından kurulum, 13 API denetimi ve gerçek API ile 17 tarayıcı testi geçti |
| 20 | Spark, Airflow ve Docker çalışıyor mu? | DOĞRULANDI | Docker kurulumu, iki Airflow akışı ve Spark ölçümü çalıştı. 2.666.362 pikselde ortanca süre Pandas 2,9 sn, Spark 4,7 sn (`results/benchmark-2026-12-23`) |
| 21 | Hangi güvenlik riskleri kaldı? | DOĞRULANDI | P0/P1 bulgu yok. Üç P2, bir P3. [Güvenlik](GUVENLIK_DENETIMI.md) |
| 22 | Başka bilgisayarda kurulur mu? | KISMEN DOĞRULANDI | `setup.ps1` ve Docker kurulumu bu bilgisayarda temiz bir kopyada çalıştı. İkinci bilgisayarda denenmedi |
| 23 | Bilimsel sınırlar neler? | DOĞRULANDI | Kış yanlılığı, 2025 boşluğu, üç pilot alan, yalnızca yaz sahneleri, küçük yeni sahne testleri, doğrulanmamış ileri tahmin |
| 24 | Jüriye ne kadar hazır? | DOĞRULANDI | Çevrimdışı ve canlı gösterim bu bilgisayarda hazır. Sunum günü Docker önceden açılmalı |
| 25 | Öncelikli işler? | — | Aşağıdaki tablo |

## Kalan işler

| Öncelik | İş |
|---|---|
| P1 | Kış yanlılığını eğitim ve doğrulama verisiyle araştırmak. Yeniden eğitim için ayrıca karar gerekir |
| P1 | Terra yerine Aqua veya VIIRS'e geçiş için karşılaştırmalı kalibrasyon |
| P2 | İkinci bir bilgisayarda kurulum |
| P2 | GitHub Actions'ı depoda çalıştırmak |
| P2 | [Güvenlik raporundaki](GUVENLIK_DENETIMI.md) hesap ayrımı ve imaj taraması |
| P2 | Kökteki `compose.yaml` 2025'te biten eski yayını yüklüyor. Güncel yayın için `deploy/start-v11-staging.ps1` kullanılmalı |
| P3 | İstanbul 2023 sahnesinin ham hücre dosyasını bulmak |

5 Aralık tarihli önceki rapor `docs/archive/NIHAI_PROJE_RAPORU_2026-12-05.md` dosyasındadır.

# V10 geliştirme raporu · 16 Aralık 2026

Lokalde etkin yayın v10-ada632e4f6585a709a890f27. Çevrimdışı HTML ve staging aynı aday snapshot'ından türetildi. Adayın kaynak CSV'si Airflow volume'undan özgün baytlarıyla alındı. Önceki sürümler ve eğitilmiş modeller saklandı.

| Bileşen | Değişiklik ve gerekçe |
|---|---|
| scripts/v10_staging_release.py ve deploy/compose.v10-staging.yaml | Airflow checkpoint'ini izler. SHA-256, kaynak, şehir listesi, yinelenen kayıt, model sürümü, tarih, geçmiş ve en az 65/81 geçerli il denetiminden sonra yerel aktif işaretçisini transaction içinde değiştirir. Aynı aday ve açık rollback tekrar yayımlanmaz. API denetimi başarısızsa karşılaştırmalı geri dönüş uygular. |
| deploy/start-v10-staging.ps1 | Taşınabilir Windows başlangıcı, dışarıda tutulan Docker sırları, boş veritabanı başlangıcı ve localhost portları. |
| api/Program.cs ve web/src/main.tsx | Yayınla birlikte her ilin son gözlemi döner. Haritada tahmin ile gerçek ölçüm seçilebilir. Tarih, maske ve kapsam görünür. Canlı araştırma tablosu gösterimi kayıtlı mekânsal deney kimliğine bağlıdır. |
| scripts/v10_coverage.py | Her ildeki gözlemlerin tarih ve değerlerini snapshot ile tek tek karşılaştırır. |
| scripts/v10_independent.py ve v10_spatial_diagnostics.py | İki yeni gerçek sahne, sabit hücre örneklemi, dondurulmuş modeller, aynı örnekte dört grup ve uydu geçiş saatine yakın ERA5-Land denetimi. |
| scripts/v10_temporal.py ve v10_alternatives.py | Manuel zaman penceresi, model mimarisi ve eksik veri deneyleri. Birleşik skorlar results/v10/alternatives altında. |
| web/tests, scripts/v10_rollback_drill.py, results/v10 | Arayüz regresyonu, gerçek servis, model ve geri dönüş kanıtları. |

İzole Airflow tekrarı 17 Kasım imlecinden gerçek 25 Kasım ürününü işledi. Güncel imleçle yapılan ikinci kontrol dört sonraki görevi atladı. Yerel yayın, önceki Airflow çalışmasından doğrulanmış aynı girdi özetiyle yapıldı. Zamanlama günlük 06.00 UTC'dir. [MOD11A2 ürün tanımı](https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/MOD11A2/)

Yeni sürüm sonunda çevrimdışı çıktıyı yenilemek için web dizininde LST_SNAPSHOT değişkenine doğrulanmış snapshot'ın tam yolunu, LST_OFFLINE_OUT_DIR değişkenine yeni ve boş bir çıktı klasörünü verin. npm run build:offline komutunun oluşturduğu index.html dosyasını yeni sürüm adıyla arşivleyin. Çıktıyı web/tests/offline-html.spec.ts ile ağ kapalı tarayıcıda kontrol edin.

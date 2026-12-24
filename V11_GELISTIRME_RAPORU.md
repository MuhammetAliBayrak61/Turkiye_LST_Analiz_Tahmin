# Türkiye LST V11 · 17 Aralık 2026

V11, SHA-256 özeti doğrulanan V10 tesliminin ayrı çalışma kopyasında geliştirildi. Yedek proje dışında v11-before klasöründe. Uygulama sürümü V11, etkin uydu yayını v10-ada632e4f6585a709a890f27. Aynı 25 Kasım verisini sürüm adı uğruna yeni gözlem olarak kaydetmedik.

| Uygulama veya deney | Değişen dosyalar | Doğrulama |
|---|---|---|
| Güncel kaynak ve alternatifler | scripts/v11_sensors.py, scripts/v11_overlap.py | NASA CMR granülleri, Earth Engine ve STAC yanıtları results/v11/catalogues.json içinde. Eşleşen noktalar sensor-pairs.csv ve overlap-year.csv içinde. |
| Yeni bağımsız sahneler | scripts/v11_independent.py, v11_spatial_diagnostics.py, v11_shift.py | Sahne kimlikleri, maskeler, saatlik meteoroloji, donmuş model özetleri, hata ayrıştırması ve özellik ilişkileri results/v11/spatial altında. |
| Manuel model araştırması | scripts/v11_select.py | Eğitim ve doğrulama tarihleri ile dört denemenin tamamı selection.csv içinde. Araştırma akışı DAG dışında çalışır. |
| Karşılaştırma ve belirsizlik | scripts/v11_evaluation.py, web/src/v11-uncertainty.json | Aynı anahtar, R² kontrolü, şehir ve ufuk bazında 2024–25 kalibrasyonu ve 2026 kapsamı. |
| Gözlemle tahmin eşleme | scripts/forecast_ledger.py, tests/test_gee_pipeline.py, tests/test_v11.py | Hedef başladıktan sonra kaydedilen tahminleri ileri tahmin skorundan çıkarır. Önceden maskeli, sonra ölçülen hedefi işleyebilir. |
| Arayüz | web/src/Province.tsx, main.tsx, v11-spatial.json, web/tests | İl ortalaması için sürüm eşleşmeli belirsizlik, üretim ve hedef tarihi, üç yeni sahanın ayrı sonuçları. Tek piksel deneyleri kendi bölümündedir. |
| İzole staging | deploy/compose.v11-staging.yaml, deploy/start-v11-staging.ps1, scripts/v10_staging_release.py, scripts/v11_publication_test.py | V11'e özel Compose projesi ve volume'lar. Yayın sırasında API erişimi kesilince önceki sürüme dönüş ve mükerrer işlem denemesi gerçek PostGIS ile yapıldı. |

Başarı koşulları results/v11/protocol.json içinde önceden kaydedildi. Günlük 06.00 UTC kontrol, veri hazırlama ve sabit model çıkarımı staging ortamındadır. Yayıncı yalnızca tamamlanmış aday kaydını işler. Veri yoksa aktif yayın korunur. GitHub, üretim veya dış ağ yayını yapılmadı.

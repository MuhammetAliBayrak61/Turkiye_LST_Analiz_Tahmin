# Türkiye LST v9 teslim paketi

**Sürüm:** V9 araştırma ve çevrimdışı Atlas  
**Tarih:** 13 Aralık 2026

- `Atlas_Guncel.html`: tarayıcıda çift tıklayarak açılan tek dosyalı offline Atlas.
- `docs/V9_SPATIAL_C_D_2026_12_13.md`: bilimsel yöntem, gerçek sonuçlar ve sınırlılıklar.
- `docs/V9_GELISTIRME_MATRISI.md`: isteklerin durum/kanıt matrisi.
- `results/v9-20261213/`: V9 aday skorları, iç doğrulama, kapsam, domain shift, residual'lar, model dosyaları ve SHA-256 manifesti.
- `results/spatial-experiments/gee49-abcd-20261205-v1/`: önceki 49-sahne veri, 48 model artefaktı ve A/B/C/D sonuçları.
- Diğer proje kaynak kodu, modeller, veri ve dokümantasyon ZIP içeriğinde korunur.

Gizli kimlik bilgisi, parola, OAuth dosyası, `.env`, özel anahtar ve kullanıcıya ait dış Docker secret dosyaları pakete dahil edilmez. Node/Python build önbellekleri, tarayıcılar ve geçici staging kanıtları da dışarıda bırakılır. Paket üretim yayını veya aktif veri/model değişikliği yapmaz.

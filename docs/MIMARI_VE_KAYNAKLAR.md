# Gerçek sistem, araştırma tasarımı ve kaynaklar

## Veri ile ürünün ilişkisi

```mermaid
flowchart TD
    A["MODIS Terra gözlemleri"] --> B["Kalite denetimli il serisi"]
    B --> C["Sabit LSTM ve XGBoost"]
    C --> D["Sürümlü yayın adayı"]
    D --> E["Onaylı DB etkinleştirme"]
    E --> F["API ve React"]
    D --> G["Bağımsız HTML raporu"]
    B --> H["Gerçek hedeflerle değerlendirme"]
    H --> D
```

Aday hazırlama DB etkinleştirmesini çağırmaz. API aktif yayın kimliğini tek sorguda seçer; stale release409, eksik il404, hizmet/aktif yayın yok503. Sorgular parametrelidir. Aynı origin dağıtımı kullanılır; geniş CORS izni yok. Yerel HTTP demo üretim TLS/kimlik doğrulama sertifikasyonu değildir.

Mekânsal araştırma ayrı kanaldır: Landsat/Sentinel 300 m hücreleri → A/B özellikleri → il/yıl dışında test. GEE C/D eklemesi ve tüm ülkeye 300 m yaygınlaştırma beklemektedir. RF bu deneyde karşılaştırılır; il serisi LSTM/XGBoost haritasıyla doğrudan aynı problem değildir.

## Model ve ayrımlar

- Tek değişkenli uzun seri: başlangıç 2003, eğitim hedefleri 2021 sonuna kadar; doğrulama 2022–2023; test 2024–2025.
- Ortak dönem / çok değişkenli / il serisi: başlangıç 2018, eğitim 2022 sonuna kadar; doğrulama 2023; arşiv test 2024–2025; yeni sabit-model incelemesi 2026.
- Pencere seçimi doğrulama verisinde; ölçekleyici sadece eğitimde. Sonradan sağlanan 2026 hedefleri model seçimi/eğitimi için kullanılmadı.
- LSTM mimarisi: 16 LSTM birimi + Dense(1), Adam/MSE, erken durdurma. Girdi geçmiş özellikler, gözlem maskeleri ve ufuk kodudur. Gerçek seçilen pencere her modelin `*-preprocess.joblib` dosyasında; v1 metadata'da pencere alanı yoksa uydurulmaz.
- XGBoost: zamansal pencereler düzleştirilir; 120 ağaç, max_depth 3, learning_rate 0,06, seed 42. Mevcut model JSON'u asıl kanıttır.
- Seasonal Naive: aynı MODIS yıllık yuvası, 46 dönem öncesi. 365 gün çıkarma kullanılmaz.
- Causal ffill en fazla3 geçmiş dönem; gözlem maskeleri korunur; gelecekten doldurma veya interpolasyon yok. Son4 dönemde gözlem yoksa çıkarım örneği üretilmez.
- Geçmiş kompozitin içeriği başlangıç gününde bilinmez. Bu retrospektif deney gerçek zamanlı veri ulaşım gecikmesi testini kanıtlamaz. Çok değişkenli ERA5 yeniden analizinin operasyonel erişim gecikmesi ayrıca araştırılmalıdır.
- Mekânsal güncel dış test: tutulan il 2024–2025; diğer iller 2018–2023. İç GroupKFold aynı sitedeki bütün tarihleri birlikte tutar. LR, Ridge, RF, XGBoost ve eğitim Mean referansı vardır. Aynı test döneminin sonradan bloklu yeniden analizi yeni bağımsız doğrulama seti değildir.
- Drift PSI/range eşikleri inceleme uyarısıdır; gerçek iklim değişimi veya zorunlu yeniden eğitim kararı değildir. Hata düşük değilse bunu arayüzde saklama.

## Doğrulanabilir literatür

Bu liste teknik çalışma notudur; TÜBİTAK başvurusunun yasaklanan üretken-AI teslim alanları için hazır metin değildir. Aşağıdaki çalışmaların sonuçları bu projenin sonuçları yerine kullanılmaz.

1. Arslan, N.; Şekertekin, A. (2019). *Application of Long Short-Term Memory neural network model for the reconstruction of MODIS Land Surface Temperature images*. Journal of Atmospheric and Solar-Terrestrial Physics, 194, 105100. [DOI](https://doi.org/10.1016/j.jastp.2019.105100), [NASA yayın kaydı](https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=31299). İlişki: LSTM ile LST rekonstrüksiyonu; Türkiye 81 ilde ileri tahmin başarısını kanıtlamaz.
2. Breiman, L. (2001). *Random Forests*. Machine Learning,45,5–32. [DOI](https://doi.org/10.1023/A:1010933404324). İlişki: RF yönteminin kaynağı, bizim test skorlarımızın kaynağı değildir.
3. Chen, T.; Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System*. KDD,785–794. [DOI](https://doi.org/10.1145/2939672.2939785), [yazar ön baskısı](https://arxiv.org/abs/1603.02754).
4. Brown, C. F.; Brumby, S. P.; Guzder-Williams, B.; vd. (2022). *Dynamic World, Near real-time global 10 m land use land cover mapping*. Scientific Data,9,251. [DOI](https://doi.org/10.1038/s41597-022-01307-4), [Google veri kataloğu](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1). Projede C grubu için planlanan kaynaktır; aktarım bekliyor.
5. Beck, H. E.; Zimmermann, N. E.; McVicar, T. R.; Vergopolan, N.; Berg, A.; Wood, E. F. (2018). *Present and future Köppen-Geiger climate classification maps at 1-km resolution*. Scientific Data,5,180214. [DOI](https://doi.org/10.1038/sdata.2018.214), [veri](https://doi.org/10.6084/m9.figshare.6396959.v2). Eski iklim dilimleri için kullanılmıştır; resmî MGM il sınıfı değildir.

Ürün/işleme kaynakları: [MOD11A2 QC ve ölçek](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD11A2), [Landsat ST ölçeği](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature), [ERA5-Land](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR), [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), [Open-Meteo tarihsel API](https://open-meteo.com/en/docs/historical-weather-api), [Natural Earth koşulları](https://www.naturalearthdata.com/about/terms-of-use/).

Airflow sürüm kararı: [resmî 3.4.0 duyurusu](https://airflow.apache.org/announcements/), [güvenlik duyuruları](https://airflow.apache.org/security/apache-airflow/). Paket taraması bilinen açık veri tabanına bağlıdır; yeni Docker imajının güvenlik taraması uzak CI'de ayrıca bekler.

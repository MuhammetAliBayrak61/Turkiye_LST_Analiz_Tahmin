> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Earth Engine kurulumu ve güncel erişim durumu

**Güncelleme tarihi:** 5 Aralık 2026  
**Proje ID:** turkiye-lst-bitirme  
**Kayıt:** Kullanıcı, Community Tier / noncommercial kaydını tamamladığını bildirdi.  
**Doğrulama:** Yerel Google OAuth callback ve Earth Engine API/koleksiyon erişim sonucu henüz alınmadı.

## Bu oturumdaki giriş

Google hesabıyla tarayıcıdan giriş ve Earth Engine kapsam onayı bekleniyor. Ekrandaki Google girişini kullanıcı tamamlamalıdır. Parola, tek kullanımlık kod, OAuth tokenı veya API anahtarı sohbet mesajına yazılmamalıdır. Çalışan doğrulama yardımcısı yalnızca Earth Engine scope ister ve geçici credentials dosyasını proje dışındaki çalışma klasörüne yönlendirir.

Giriş dönüşü alındığında şu düşük maliyetli kontroller yapılır:

1. Earth Engine turkiye-lst-bitirme projesiyle başlatılır.
2. Basit ee.Number(1).getInfo() isteği denenir.
3. Landsat 8/9, Sentinel-2 Harmonized, MODIS 061, SRTM, Dynamic World ve ERA5-Land koleksiyonlarının erişimi ve bant adları kontrol edilir.

Bu kontroller geçmeden gerçek veri aktarımı veya C/D metriği üretimi yapılmaz.

## İlk veri smoke çalışması

Koleksiyon erişimi doğrulanırsa tek Antalya sahnesi ve yaklaşık 400 hücreyle sınırlı smoke çalışması yapılır. Önbellek ve çıktı proje kaynak CSV’si dışında tutulur:

    python scripts/enrich_summer.py --project turkiye-lst-bitirme --city Antalya --limit-scenes 1 --cache-dir C:\Users\bayra\Documents\Codex\2026-12-05\files-pasted-by-the-user-g\work\gee-cache --output C:\Users\bayra\Documents\Codex\2026-12-05\files-pasted-by-the-user-g\work\gee-smoke.csv

Üretilirse .audit.json ile satır kapsamı, eksik alanlar ve kaynak/çıktı hash’leri gözden geçirilir. Dynamic World dokuz sınıf olasılığı [0,1] aralığında ve tam satırda yaklaşık 1 toplamlı olmalıdır. ERA5-Land meteoroloji 300 m hücreye eşlense de doğal yaklaşık 11 km gridinden geldiği için 300 m bağımsız ölçüm değildir. Kaynak data/summer.csv korunur.

## Büyük C/D çalışması

Tam iş 49 sahne grubu ve yaklaşık 19.600 aday hücreyi kapsayabilir. Önce smoke sonuçlarından sorgu sayısı, çıktı hacmi ve kota/işlem yükü tahmin edilir. Bu büyük dış servis işi kullanıcı onayı alınmadan başlatılmaz.

Onaydan sonra gerçek SRTM rakım/eğimi, dokuz Dynamic World olasılığını ve ERA5-Land air/dew değişkenlerini içeren sürümlü veri hazırlanır. A/B de aynı SRTM zenginleştirilmiş ortak satırlarda yeniden hesaplanır. A/B/C/D grupları aynı eksiksiz gözlemler, aynı dış şehir/yıl ayırımı ve yalnızca eğitim içi doğrulama ile karşılaştırılır. Boş ölçüm uydurulmaz veya imputasyonla bilimsel gözlem gibi gösterilmez.

## Kaynaklar

- [Earth Engine erişimi ve proje kaydı](https://developers.google.com/earth-engine/guides/access)
- [Earth Engine kimlik doğrulama](https://developers.google.com/earth-engine/guides/auth)
- [Dynamic World](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1)
- [ERA5-Land](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR)

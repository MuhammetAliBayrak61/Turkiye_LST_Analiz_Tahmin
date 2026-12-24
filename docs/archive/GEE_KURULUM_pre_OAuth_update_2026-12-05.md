> **Durum güncellemesi — 5 Aralık 2026:** Kullanıcı Earth Engine Community Tier noncommercial kaydını tamamladığını ve Project ID değerinin turkiye-lst-bitirme olduğunu bildirdi. Kimlik bilgileri bu belgeye eklenmedi. Google OAuth callback’i ve Earth Engine initialize/koleksiyon testleri halen bekliyor; erişim doğrulanmış sayılmaz. Sonraki adım düşük maliyetli API/metadata kontrolleri ve bir Antalya sahnesi/400 hücre smoke çalışmasıdır. Tam 49 sahne/19.600 hücre işi için önce hacim/kota tahmini çıkarılacak ve kullanıcı onayı alınacaktır. Yeni kod cache-dir seçeneğini destekler; gerçek C/D çıktısı henüz yoktur.
# Earth Engine — kullanıcı tarafından yapılacak kurulum

Durum: **Erişim bekleniyor.** Bu teslimde Google hesabı/projesi, API anahtarı, hizmet hesabı veya gizli kimlik bilgisi oluşturulmadı; Dynamic World/ERA5 çıktısı üretilmiş gibi gösterilmedi.

1. Earth Engine Community Tier noncommercial kaydı kullanıcı tarafından tamamlandı. Bu aşamada yeniden kayıt gerekmez. Kullanıcının verdiği Cloud Project ID turkiye-lst-bitirme.
2. Kullanıcı proje kaydını noncommercial Community Tier kapsamında yaptığını bildirdi. Hesap ve kullanım koşulları kullanıcı tarafında doğrulanır; giriş kimlik bilgileri paylaşılmaz.
3. Cloud Console üzerinde turkiye-lst-bitirme projesinde Earth Engine API etkinliğini ve hesabının projeye erişimini kontrol et. Bu bağlantı henüz yerel OAuth testinde doğrulanmadı.
4. Proje ID, kullanıcının verdiği turkiye-lst-bitirme değeridir; proje adı veya numarasıyla karıştırılmamalıdır.
5. Bu oturumdaki doğrulama aracı Earth Engine scope ile PKCE OAuth callback kullanır; geçici credential dosyası yalnızca çalışma klasöründeki work dizininde tutulur. Sohbete token, parola veya anahtar kopyalama.

```powershell
.\.venv\Scripts\python -c "import ee; ee.Authenticate()"
```

6. Tarayıcıda Google hesabını seçip Earth Engine erişimine onay ver. Giriş tamamlandığında Codex sohbetine haber ver; parola veya token gönderme.
7. OAuth callback sonrası doğrulama aracı Earth Engine başlatma, tek değer API testi ve Landsat, Sentinel-2, MODIS, SRTM, Dynamic World, ERA5-Land koleksiyon metadata kontrollerini çalıştırır. Sonuç alınmadan veri aktarımına geçme.

```powershell
.\.venv\Scripts\python -c "import ee,sys; ee.Initialize(project=sys.argv[1]); print(ee.Number(1).getInfo())" $GEE_PROJECT
```

Beklenen çıktı `1`. Erişim başarısızsa sonraki aktarıma geçme.

8. Erişim geçerse yalnızca bir Antalya sahnesi ve 400 hücrelik smoke deneyi workspace work/gee-cache önbelleği ve work/gee-smoke.csv çıktısıyla çalıştırılır; kaynak proje CSV üzerine yazılmaz.

```powershell
.\.venv\Scripts\python scripts/enrich_summer.py --project $GEE_PROJECT --city Antalya --limit-scenes 1 --output candidates/gee-smoke.csv
```

9. CSV yanında üretilen `.audit.json` dosyasında tam kayıt sayısını ve eksik oranlarını incele. Dokuz Dynamic World olasılığı 0–1 aralığında olmalı ve tam kayıtta toplamları yaklaşık 1 olmalı. ERA5 hava/çiy noktası Kelvin'den Celsius'a çevrilir. ERA5 doğal ölçeği yaklaşık 11 km'dir; 300 m hücrede bağımsız meteoroloji ölçümü değildir.
10. Tam 49 sahne ve 19.600 hücre aktarımından önce veri hacmi ile sorgu/kota tahmini çıkarılır. Bu büyük iş kullanıcı onayı gelmeden çalıştırılmaz. Onay ve veri doğrulamasından sonra A/B/C/D aynı SRTM zenginleştirilmiş ortak veri ve aynı dış il/yıl ayırımıyla yürütülür.

```powershell
.\.venv\Scripts\python scripts/enrich_summer.py --project $GEE_PROJECT --output candidates/summer-gee.csv
.\.venv\Scripts\python scripts/spatial_research.py --data candidates/summer-gee.csv --out results/gee-comparison-01 --require-all
```

Karşılaştırma dört grubun **aynı tam gözlemlerinde**, aynı dış il/yıl ayrımı ve yalnızca eğitim içi bloklarla yapılır. Yetersiz veya boş gerçek veri varsa deney durur; eksikler uydurma veriyle doldurulmaz.

Resmi kaynaklar: [kimlik doğrulama](https://developers.google.com/earth-engine/guides/auth), [Dynamic World](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1), [ERA5-Land](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR). Kontrol tarihi: 23 Kasım 2026.


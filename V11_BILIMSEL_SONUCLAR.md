# V11 bilimsel sonuçları · 17 Aralık 2026

## Uydu kaynağının sürekliliği

Terra MODIS 1 Aralık 2026 yaklaşık 15.50 UTC'de güvenli moda geçti. NASA CMR'deki son Türkiye kompoziti 25 Kasım başlangıçlı, nominal bitişi 2 Aralık. Bir granülün katalog güncellemesi 7 Aralık 14.40 UTC. Güncelleme zamanı ilk erişilebilirlik zamanını kesinleştirmez. Altı Türkiye karosu STAC'ta mevcut. Earth Engine'de en son MOD11A2 başlangıcı da 25 Kasım. Son dönemde bir ilin maskeli olması, sonraki kompozitin katalogda bulunmamasından ayrı bir durum. [NASA MODIS son durum](https://mcst.gsfc.nasa.gov/news/terra-modis-end-science)

Aqua MYD11A2 aynı nominal sekiz günlük düzeni kullanıyor. CMR ve Earth Engine'de 3 Aralık dönemi var. Ürünlerin yerel geçiş saatleri ve açık gökyüzü örneklemleri farklı. İlk dört tarih ve üç pilot noktanın hiçbirinde iki sensör aynı anda en sıkı kalite ölçütünü geçmedi. Açıklayıcı genişletmede 2025 yılının 46 dönemine aynı kural uygulandı. Antalya'da eşleşen altı nokta-dönem vardı. Aqua eksi Terra ortalama farkı ilkbaharda +4,77 °C (n=3), sonbaharda +6,02 °C (n=1), kışın +7,54 °C (n=2). Erzurum ve İstanbul'da geçerli çift yoktu. Bunlar il ortalaması değildir. Araştırılan bir başka kaynak Suomi NPP VIIRS VNP21A2 gündüz/gece 1 km sekiz günlük LST ürünüdür. Algoritması, gözlem saati ve QA alanları ayrı doğrulama ister. Hiçbir alternatif sensör etkinleştirilmedi. [Aqua ürün tanımı](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MYD11A2) · [NASA VIIRS ürün kataloğu](https://www.earthdata.nasa.gov/data/catalog/lpcloud-vnp21a2-002)

## Bağımsız mekânsal test

Eski 49 sahnenin veri ve model kayıtları korundu. Yeni üç Landsat kimliğinin eğitim arşivinde bulunmadığı kontrol edildi. Şehir başına 16 hücre önceden belirlendi. Antalya'da 3, Erzurum'da 0, İstanbul'da 1 hücre termal kalite eşiğini geçemedi. Bu alt örneklemde optik eşikten elenen hücre yoktu. Tüm 400 hücrelik gridlerin ayrı sayımları spatial/qa-loss.csv içinde. Bulut, gölge, doygunluk ve dolgu için birleşik kalite denetiminin her kaybını yalnız buluta bağlamak mümkün değil.

V10 Erzurum ekim sahnesindeki termal ve optik kayıp, temmuz sahnesinde tekrarlanmadı. V10 Antalya n=12 ve V11 Antalya n=13 iki ayrı sahne ve mevsim örneğidir. Bir sahnedeki komşu hücreler bağımsız iklim tekrarları oluşturmaz. Tüm aileler aynı tam-vaka hücrelerinde karşılaştırıldı.

| city | model | group | n | mae | rmse | bias | r2 |
|---|---|---|---|---|---|---|---|
| Antalya | Ridge | A | 13 | 6.977 | 7.187 | 6.977 | -15.639 |
| Antalya | RandomForest | A | 13 | 6.624 | 6.947 | 6.624 | -14.545 |
| Antalya | XGBoost | A | 13 | 6.611 | 6.947 | 6.611 | -14.546 |
| Antalya | Ridge | B | 13 | 6.950 | 7.147 | 6.950 | -15.452 |
| Antalya | RandomForest | B | 13 | 7.945 | 8.338 | 7.945 | -21.396 |
| Antalya | XGBoost | B | 13 | 7.940 | 8.337 | 7.940 | -21.388 |
| Antalya | Ridge | C | 13 | 7.275 | 7.571 | 7.275 | -17.463 |
| Antalya | RandomForest | C | 13 | 7.828 | 8.239 | 7.560 | -20.867 |
| Antalya | XGBoost | C | 13 | 8.044 | 8.428 | 8.044 | -21.881 |
| Antalya | Ridge | D | 13 | 5.949 | 6.163 | 5.949 | -11.234 |
| Antalya | RandomForest | D | 13 | 2.361 | 2.630 | 2.020 | -1.227 |
| Antalya | XGBoost | D | 13 | 2.889 | 3.188 | 2.833 | -2.273 |
| Erzurum | Ridge | A | 16 | 2.200 | 2.617 | 1.793 | -0.211 |
| Erzurum | RandomForest | A | 16 | 3.116 | 3.722 | 2.494 | -1.448 |
| Erzurum | XGBoost | A | 16 | 2.626 | 3.036 | 2.232 | -0.628 |
| Erzurum | Ridge | B | 16 | 3.340 | 3.710 | 2.935 | -1.432 |
| Erzurum | RandomForest | B | 16 | 2.563 | 2.951 | 1.721 | -0.539 |
| Erzurum | XGBoost | B | 16 | 1.438 | 1.730 | -0.259 | 0.471 |
| Erzurum | Ridge | C | 16 | 4.118 | 4.887 | 0.337 | -3.221 |
| Erzurum | RandomForest | C | 16 | 1.687 | 2.089 | 0.392 | 0.229 |
| Erzurum | XGBoost | C | 16 | 1.046 | 1.408 | -0.241 | 0.650 |
| Erzurum | Ridge | D | 16 | 2.169 | 3.067 | -0.999 | -0.662 |
| Erzurum | RandomForest | D | 16 | 3.042 | 3.403 | -2.996 | -1.047 |
| Erzurum | XGBoost | D | 16 | 3.034 | 3.260 | -3.034 | -0.879 |
| İstanbul | Ridge | A | 15 | 12.042 | 13.480 | 12.042 | -7.060 |
| İstanbul | RandomForest | A | 15 | 11.499 | 12.679 | 11.499 | -6.130 |
| İstanbul | XGBoost | A | 15 | 11.661 | 12.940 | 11.661 | -6.426 |
| İstanbul | Ridge | B | 15 | 16.898 | 17.889 | 16.898 | -13.195 |
| İstanbul | RandomForest | B | 15 | 16.869 | 17.853 | 16.869 | -13.137 |
| İstanbul | XGBoost | B | 15 | 16.529 | 17.316 | 16.529 | -12.300 |
| İstanbul | Ridge | C | 15 | 12.163 | 13.591 | 6.484 | -7.193 |
| İstanbul | RandomForest | C | 15 | 11.904 | 12.915 | 11.904 | -6.399 |
| İstanbul | XGBoost | C | 15 | 13.506 | 14.436 | 13.506 | -8.243 |
| İstanbul | Ridge | D | 15 | 4.184 | 4.812 | 2.595 | -0.027 |
| İstanbul | RandomForest | D | 15 | 12.362 | 13.502 | 12.362 | -7.086 |
| İstanbul | XGBoost | D | 15 | 9.718 | 11.023 | 9.718 | -4.390 |

Negatif R² hedef varyansı küçükken kare hatanın bu varyansı aşmasından doğar. Her sahne ve model için MSE, hedef varyansı, bias² ve artık varyansı spatial/r2-decomposition.csv içinde. İstanbul D XGBoost'ta pozitif yanlılık +9,72 °C. Yerel ortalama farkları feature-shift.csv, Spearman korelasyonları şehir bazlı correlations.csv ve eğitimden kazanılmış ağaç önemleri importance.csv dosyalarında. İlişkiler nedensellik kanıtı değildir. Geçişe en yakın saatlik ERA5-Land değerleri overpass-hourly.json içinde. Donmuş D modelinin günlük girdisi değişmedi. Yaklaşık 11 km doğal kaynak pikselleri, 300 m hücrelere bağımsız meteorolojik ölçüm sağlamaz.

## Zamansal test ve belirsizlik

Manuel taramada 2021 sonuna kadar 57.454 eğitim hedefi, 2022'de 11.053 doğrulama hedefi kullanıldı. Derinlik 2 XGBoost ve 24 birimli LSTM aile içi doğrulamada düşük RMSE verdi. Dört sonuç selection.csv içinde. Mevsimsel sinüs/kosinüs, gecikme, 8/16/24 dönem ortalamaları ve gözlem sayıları V10 karşılaştırmasında korunuyor. Araştırma sonuçları etkin kayıt defterine yazılmadı.

Dondurulmuş modeller 2022 sonuna kadar eğitildi. 2024–25 mutlak artıklarının sonlu örneklem düzeltmeli %90 kantili il, model ve ufka göre hesaplandı. Testin ilk girdi dönemi 1 Ocak 2026. Eşlenmiş 6.744 hedef anahtarı, 81 il ve dört ufuk kullanıldı. Şehir-mevsim-ufuk satırları n=0 dahil by-city-season-horizon.csv dosyasında. n<20 dilimleri düşük destekli olarak işaretlendi. Aşağıdaki en yüksek RMSE, en az 20 test örneği bulunan il-ufuk çiftleri arasındadır.

| model | n | coverage | highest | days | rmse |
|---|---|---|---|---|---|
| LSTM | 6744 | 0.796 | Ardahan | 24 | 9.815 |
| SeasonalNaive | 6744 | 0.823 | Kilis | 8 | 8.309 |
| XGBoost | 6744 | 0.933 | Ardahan | 24 | 6.933 |

LSTM'nin gerçekleşen kapsamı %90 hedefinin altında. Yerel tahmin kartı örnek sayısı ve gözlenen kapsamı gösterir. Zamansal ve mekânsal bağımlılık nedeniyle %90 bireysel garanti verilemez. Öngörü tarihi kompozit başlangıcı, veri kullanımı için en erken sınır kompozitin bitişi ve sağlayıcı gecikmesidir. Tarihsel indirme zamanlarının tamamı kayıtlı olmadığı için bu testler retrospektiftir. 1.296 kayıtlı tahminin 322'si hedeften önce üretildi. Bunların hiçbiri gerçek Terra hedefiyle eşleşmedi. Gözlemle eşleşen 556 geç üretilmiş tahmin ileri tahmin metriğinden çıkarıldı. Prospektif MAE, RMSE, R² ve bias hesaplanabilir örnek sayısı sıfırdır.

## İşlem motoru

Gerçek piksel CSV'sinde şehir-tarih ortalamaları her iki motorla üç ölçekte üç kez üretildi. Sonuç eşitliği benchmark kodunda kontrol edildi. Yerel makinede tüm boyutlarda pandas daha hızlıydı. Spark'ın çok makineye dağılabilen ve tek makine belleğini aşan işler için avantajı bu deneyde ölçülmedi.

| engine | rows | median_s | peak_MiB |
|---|---|---|---|
| pandas | 266636 | 0.250 | 101.398 |
| pandas | 1333181 | 1.157 | 153.781 |
| pandas | 2666362 | 2.212 | 215.137 |
| spark | 266636 | 1.551 | 589.594 |
| spark | 1333181 | 2.263 | 636.840 |
| spark | 2666362 | 3.743 | 777.098 |

# Model doğrulama — 23 Aralık 2026

Eğitim yapılmadı. Metrikler kayıtlı tahmin ve gözlem satırlarından yeniden hesaplandı. Yanlılık tahmin eksi gözlemdir. Gözlem sütunu kaynak CSV ile birebir aynı.

## Zamansal modeller

Girdi: 81 ilin sekiz günlük MODIS ortalamaları. İl modelleri 2018–2022 ile eğitildi. Ufuklar 8, 16, 24 ve 32 gündür. Kaynak: `results/v11/frozen`.

| Dönem ve örneklem | Model | n | MAE °C | RMSE °C | R² | Yanlılık °C |
|---|---|---:|---:|---:|---:|---:|
| 2024–25, üç model ortak | LSTM | 21.940 | 3,13 | 4,23 | 0,89 | +0,83 |
| | XGBoost | 21.940 | 3,47 | 4,63 | 0,87 | +0,86 |
| | Seasonal Naive | 21.940 | 3,78 | 4,85 | 0,85 | +0,66 |
| 2026, üç model ortak | LSTM | 7.476 | 4,82 | 6,17 | 0,69 | +4,24 |
| | XGBoost | 7.476 | 3,84 | 5,34 | 0,77 | +2,72 |
| | Seasonal Naive | 7.476 | 5,30 | 6,22 | 0,69 | +3,90 |
| 2026, LSTM/XGBoost eşleşmiş | LSTM | 13.300 | 4,12 | 5,36 | 0,78 | +3,30 |
| | XGBoost | 13.300 | 3,77 | 5,11 | 0,80 | +2,76 |

2026 hedefleri 1 Ocak–25 Kasım arasındadır ve geriye dönük testtir.

### Ufka göre 2026 (her satırda n=3.325)

| Ufuk | LSTM RMSE | LSTM R² | XGBoost RMSE | XGBoost R² |
|---|---:|---:|---:|---:|
| 8 gün | 4,25 | 0,86 | 3,91 | 0,88 |
| 16 gün | 5,06 | 0,80 | 4,49 | 0,85 |
| 24 gün | 5,72 | 0,75 | 5,50 | 0,77 |
| 32 gün | 6,23 | 0,70 | 6,24 | 0,70 |

### Mevsime göre 2026

| Mevsim | n | LSTM RMSE | LSTM yanlılık | LSTM R² | XGBoost RMSE | XGBoost yanlılık | XGBoost R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kış (Ocak–Şubat) | 2.404 | 8,31 | +6,86 | −0,40 | 7,89 | +5,36 | −0,27 |
| İlkbahar | 3.484 | 5,54 | +4,54 | 0,23 | 3,53 | +2,02 | 0,69 |
| Yaz | 3.880 | 3,07 | +1,26 | 0,51 | 2,96 | +1,21 | 0,54 |
| Sonbahar | 3.532 | 4,55 | +1,90 | 0,68 | 5,84 | +3,42 | 0,47 |

İki model de 2026 kışını belirgin biçimde sıcak tahmin ediyor. Nedeni kanıtlanmadı.

### Seasonal Naive ve 39/20/19 örneği

Referans, 46 dönem önceki gerçek ölçümdür. 2026'da referansı olmayan 5.824 hedefin 5.796'sında o dönem arşivde hiç yok, 28'inde ölçüm kalite maskesiyle boş. Eşleştirme hatası bulunmadı.

17 Kasım 2026'ya kadar 39 ortak, 20 üç modelli ve 19 referanssız örnek veren iki il var: Eskişehir ve İstanbul. Her birinde 18 hedefin referans dönemi 2025 arşivinde (4 Temmuz–17 Kasım) yok, bir referans da maskeli. Ölçüm uydurulmadı.

### Üç veri modu

| Mod | Değişkenler | Eğitim |
|---|---|---|
| Geçmiş LST, 2003 sonrası (`uni`) | LST | 2003–2021 |
| Geçmiş LST, ortak 2018 sonrası (`common`) | LST | 2018–2022 |
| LST ve çevresel veriler (`multi`) | LST, NDVI, NDBI, rakım, eğim, hava sıcaklığı, çiy noktası | 2018–2022 |

Girdi penceresi tahmin başlangıcında biter, hedef döneminin çevresel ölçümü modele girmez (`scripts/forecast.py`, `samples`). `test_future_label_cannot_change_origin_features` gelecekteki hedef değerinin girdiyi değiştirmediğini sınar. Adil karşılaştırma `common` ile `multi` arasındadır. `uni` farklı eğitim dönemi kullanır.

8 günlük ufukta 2024–25 RMSE (°C):

| İl (n) | Model | common | multi |
|---|---|---:|---:|
| Antalya (91) | LSTM | 3,61 | 3,81 |
| | XGBoost | 3,75 | 3,36 |
| Erzurum (67) | LSTM | 4,27 | 4,38 |
| | XGBoost | 3,27 | 3,69 |
| İstanbul (46) | LSTM | 2,98 | 3,45 |
| | XGBoost | 3,05 | 3,43 |

Çevresel veriler bu altı karşılaştırmanın yalnızca birinde hatayı azalttı.

### n=46 ve n=65

n=46, İstanbul tek piksel serisinin 8–24 günlük testleridir. n=65, bazı illerin il ortalaması testleridir. Farklı ölçümler oldukları için sayılar aynı olmak zorunda değil. Hariç tutulan tarihler aşağıdaki 5 Aralık bölümünde listeli.

## Mekânsal modeller

Eğitim 2018–2023, test 2024–2025. Test ili eğitimde yok. Sahneler yalnızca haziran, temmuz ve ağustos aylarından.

| Grup | Değişkenler |
|---|---|
| A | NDVI, NDBI |
| B | A, rakım, eğim |
| C | B, Dynamic World'ün dokuz arazi örtüsü olasılığı |
| D | C, ERA5-Land hava sıcaklığı ve çiy noktası |

### 0,64 ve −0,10 R² değerleri

İkisi de İstanbul XGBoost sonucudur. Kaynak `results/spatial-ab-final-2026-12-05`, veri `data/summer.csv`.

| Grup | n | MAE | RMSE | R² | Yanlılık |
|---|---:|---:|---:|---:|---:|
| A | 1.430 | 2,34 | 2,94 | 0,64 | −0,30 |
| B | 1.430 | 4,35 | 5,12 | −0,10 | +4,14 |

Eğitim verisinde (Antalya ve Erzurum) ortanca rakım 1.669 m, İstanbul test hücrelerinde 95 m. Eğitim hücrelerinin yalnızca %19'u 300 m'nin altında. Rakım eklenince yanlılık +4,14 °C'ye çıkıyor. En olası açıklama, iki ilden öğrenilen rakım ilişkisinin İstanbul'a taşınmamasıdır. Bu bir nedensellik kanıtı değildir. Negatif R², modelin test ortalamasını sabit tahmin etmekten daha çok hata yaptığını gösterir.

### 49 sahneli A/B/C/D, XGBoost

Dört grup aynı hücrelerde karşılaştırıldı. Kaynak `results/spatial-experiments/gee49-abcd-20261205-v1`.

| İl (n) | Grup | MAE | RMSE | R² | Yanlılık |
|---|---|---:|---:|---:|---:|
| Antalya (491) | A | 5,93 | 6,58 | −1,33 | −5,04 |
| | B | 5,13 | 5,88 | −0,86 | −3,70 |
| | C | 4,78 | 5,38 | −0,55 | −3,57 |
| | D | 4,26 | 4,87 | −0,28 | −3,85 |
| Erzurum (944) | A | 4,32 | 5,40 | −0,88 | +3,68 |
| | B | 3,45 | 4,43 | −0,26 | +0,93 |
| | C | 3,10 | 4,07 | −0,07 | +0,65 |
| | D | 2,95 | 3,90 | 0,02 | −0,72 |
| İstanbul (1.413) | A | 2,31 | 2,79 | 0,67 | +0,61 |
| | B | 6,03 | 6,72 | −0,90 | +6,02 |
| | C | 3,21 | 4,23 | 0,25 | +2,40 |
| | D | 3,02 | 3,89 | 0,36 | +2,36 |

2024–2025 test dönemi daha önce incelendi, bu yüzden sonuçlar keşifseldir. 2026'nın üç yeni sahnesinde (n=13, 16, 15) çoğu model negatif R² verdi. Ayrıntı [V11 bilimsel sonuçlarında](../V11_BILIMSEL_SONUCLAR.md).

## Model dosyaları

Taranan `.joblib` dosyalarının 159'u ve 42 XGBoost JSON modeli açıldı. 12 eski XGBoost dosyası bu Windows bilgisayarında açılmıyor, temiz Linux ortamında açılıyor (24 Aralık). Nedeni kesinleşmedi. Dosyalar [arşiv listesinde](ARSIV_XGBOOST_MODELLERI.json) duruyor. Yukarıdaki mekânsal sonuçlar bu dosyalara dayanmıyor.

---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Model Doğrulama — 5 Aralık 2026

## Kapsam

Bu denetimde mevcut ağırlıklarla tahmin ve tekrar değerlendirme yapıldı; **model eğitimi, hiperparametre araması veya bağımsız test sonucuna göre model seçimi yapılmadı**. Rapor, eski kayıtları güncel tekrar üretimden ayırır. MODIS hedef tarihleri kompozit başlangıç tarihidir; 8/16/24/32 günlük ufuklar 1–4 adet MODIS dönemi anlamına gelir.

## Zamansal modeller

Kullanılan giriş: 81 il için 8 günlük MOD11A2 dönemleri. Kayıtlı province modellerinin eğitim veri bitiş yılı 2022’dir. Değerlendirme kodu LSTM ve XGBoost modellerini yükledi, aynı girişte iki tahmin çalıştırıp sonuçların tolerans içinde aynı olduğunu doğruladı. Seasonal Naive, önceki 46 MODIS döneminin eşdeğer yıllık yuvasını kullanır.

Komutlar:

    python scripts/evaluate_temporal.py --data data/province-modis.csv --out <yeni-çalışma-dizini> --start 2024-01-01
    python scripts/evaluate_temporal.py --data results/audit-2026-11-29/incoming/province-modis-2026-11-17.csv --out <yeni-çalışma-dizini>

İlk değerlendirme 2024-01-01’den 2025-12-27’ye, ikinci değerlendirme 2026-01-01’den 2026-11-17’ye kadar gerçek gözlemleri kullanır. Her tabloda n, model başına gözlem-hedef kaydı sayısıdır. Pooled RMSE tüm hata karelerini birlikte toplar; “81 il × 4 ufuk RMSE ortalaması” her il-ufuk hücresine eşit ağırlık verir. Bunlar farklı istatistiklerdir.

### 2024–2025 yeniden değerlendirmesi

| Örneklem | Model | n | MAE °C | Pooled RMSE °C | R² | Yanlılık °C | Hedef dönemi |
|---|---:|---:|---:|---:|---:|---:|---|
| Üç model ortak | LSTM | 21.940 | 3,1269 | 4,2301 | 0,8895 | +0,8285 | 09.01.2024–27.12.2025 |
| Üç model ortak | Seasonal Naive | 21.940 | 3,7827 | 4,8517 | 0,8547 | +0,6584 | aynı |
| Üç model ortak | XGBoost | 21.940 | 3,4655 | 4,6274 | 0,8678 | +0,8582 | aynı |
| LSTM/XGBoost eşleşmiş | LSTM | 22.919 | 3,1551 | 4,2507 | 0,8876 | +0,7512 | 01.01.2024–27.12.2025 |
| LSTM/XGBoost eşleşmiş | XGBoost | 22.919 | 3,4726 | 4,6313 | 0,8666 | +0,8002 | aynı |
| Naive referansı olmayan | LSTM | 979 | 3,7883 | 4,6877 | 0,5173 | −0,9797 | aynı aralık |
| Naive referansı olmayan | XGBoost | 979 | 3,6303 | 4,7169 | 0,5113 | −0,5017 | aynı aralık |

Üç-model ortak örnekleminde LSTM daha düşük RMSE verdi. Naive referansı olmayan 979 kaydı ayrı bir alt örneklemdir; bu satırlar üç modelin ortak başarı karşılaştırmasına dahil edilmedi.

### 2026 gözlem değerlendirmesi

| Örneklem | Model | n | MAE °C | Pooled RMSE °C | R² | Yanlılık °C | Hedef dönemi |
|---|---:|---:|---:|---:|---:|---:|---|
| Üç model ortak | LSTM | 7.156 | 4,9152 | 6,2646 | 0,6858 | +4,3495 | 01.01–26.06.2026 |
| Üç model ortak | Seasonal Naive | 7.156 | 5,2128 | 6,1386 | 0,6983 | +3,7490 | aynı |
| Üç model ortak | XGBoost | 7.156 | 3,7963 | 5,2995 | 0,7751 | +2,6380 | aynı |
| LSTM/XGBoost eşleşmiş | LSTM | 12.980 | 4,1568 | 5,4004 | 0,7715 | +3,3387 | 01.01–17.11.2026 |
| LSTM/XGBoost eşleşmiş | XGBoost | 12.980 | 3,7481 | 5,0869 | 0,7973 | +2,7141 | aynı |
| Naive referansı olmayan | LSTM | 5.824 | 3,2250 | 4,0961 | 0,7965 | +2,0968 | 09.01–17.11.2026 |
| Naive referansı olmayan | XGBoost | 5.824 | 3,6889 | 4,8129 | 0,7191 | +2,8077 | aynı |

Bu değerlendirme 5 Aralık itibarıyla ileriye dönük tahmin değildir; hedef gözlemler zaten gerçekleşmiş ve veri envanterinde 17 Kasım’a kadar bulunmaktadır. Ana iki-model eşleşmesinde XGBoost’un hatası daha düşüktür. Naive’siz alt grupta LSTM’nin daha düşük hatası tüm yıla veya tüm değerlere genellenemez.

### Seasonal Naive referanslarının eksikliği

Önceki 2025 il arşivinde 18 dönem (4 Temmuz–17 Kasım aralığı) yoktur. Seasonal Naive 46 dönem önceki değeri gerektirdiği için bu hedeflerde referans üretemez. Önceki ortak maske bu koşulu LSTM ve XGBoost’a da uygulayarak değerlendirmeyi gereksiz yere 26 Haziran’da kesiyordu. Güncel kohort üreticisi üç-model ortak, LSTM/XGBoost eşleşmiş ve Naive’siz grupları ayırıyor. 2026 tekrarında bu ayrım doğrulandı: üç-model örneklemi 26 Haziran’da biterken iki-model eşleşmesi 17 Kasım’a ulaştı. Bu davranışı, eksik referansın gerçek model hedeflerini düşürmemesi testleri kapsıyor.

### n=46 ve n=65 örneklem farkı

Bu sayılar results/backtest-*.csv ve results/temporal-*.json içindeki önceki test tablolarına aittir. Bu denetimde örnek maskeleri scripts/forecast.py ve mevcut veriyle yeniden hesaplandı; model yeniden eğitilmedi. Farklı veri kapsamı ve ufuk başına örnek elemesini temsil eder; metrik hesaplama hatası değildir. Güncel 2024–2025 donmuş model tekrarındaki 21.940 ortak gözlem ayrı, daha geniş toplu örneklemdir.

**n=46 — İstanbul nokta serisi:** results/temporal-uni.json, temporal-common.json ve temporal-multi.json içinde İstanbul h=1,2,3 için LSTM, Seasonal Naive ve XGBoost’un her birinde n=46’dır. Hedefler her üç grupta 09.01.2024–19.12.2025 arasında, her yılda 23’er örnektir. h=4’te ortak n=44’tür; 2025 örnekleri 30.09.2025’te biter. data/modis.csv’de bu aralıkta 63 geçerli İstanbul nokta gözlemi vardır. h=1’de örnek üretiminden sonra 61 hedef kalır; 15 hedefin 46-dönem Seasonal Naive referansı eksiktir, iki hedefte giriş kökeni öncesindeki son dört dönemde geçerli LST yoktur; ortak örneklem 46 olur. h=2/3’te sırasıyla 62/62 örnek, 16/16 eksik referans ve 1/1 son-dört-girdi boşluğu vardır; h=4’te 60 örnekten 16 referans ve 3 girdi boşluğu çıkar, n=44 kalır. h=1 eksik referans örnekleri: 02.02.2024, 26.02.2024, 13.03.2024, 21.03.2024, 06.04.2024, 14.04.2024, 22.04.2024, 16.05.2024, 01.06.2024, 05.09.2024, 02.12.2024, 18.12.2024, 17.01.2025, 01.05.2025 ve 16.10.2025. h=2–4’te aynı sete 25.11.2025 eklenir. h=1’de son-dört-girdi yüzünden dışlanan hedeflerden ikisi 14.03.2025 ve 25.11.2025’tir; h=2’de 14.03.2025, h=3’te 30.03.2025, h=4’te 30.03.2025, 07.04.2025 ve 19.12.2025’tir.

**n=65 — il-ortalaması province serisi:** results/temporal-province.json içinde aşağıdaki 25 il-ufuk kombinasyonunda LSTM, Seasonal Naive ve XGBoost’un her birinde n=65 kaydedilmiştir. “Referans yok” sütunu 46 dönem önceki Seasonal Naive değerinin boş olduğu; “girdi yok” sütunu son dört dönemde geçerli LST desteği bulunmayan origin sayısıdır. Tarih aralığı hedeflerin ilk ve son günüdür.

| İl / ufuk | Hedef aralığı | Referans yok | Girdi yok |
|---|---|---:|---:|
| Amasya h=3 | 09.01.2024–19.12.2025 | 4 | 3 |
| Bartın h=4 | 09.01.2024–27.12.2025 | 5 | 4 |
| Bingöl h=3 | 09.01.2024–27.12.2025 | 4 | 3 |
| Bursa h=4 | 09.01.2024–27.12.2025 | 5 | 4 |
| Düzce h=4 | 09.01.2024–27.12.2025 | 5 | 4 |
| Edirne h=4 | 17.01.2024–27.12.2025 | 4 | 4 |
| İstanbul h=2 | 09.01.2024–27.12.2025 | 5 | 2 |
| Kırıkkale h=2 | 09.01.2024–11.12.2025 | 3 | 2 |
| Kırklareli h=4 | 09.01.2024–27.12.2025 | 4 | 4 |
| Kırşehir h=4 | 09.01.2024–26.06.2025 | 2 | 4 |
| Kocaeli h=2 | 09.01.2024–19.12.2025 | 6 | 2 |
| Kütahya h=4 | 09.01.2024–27.12.2025 | 4 | 4 |
| Malatya h=4 | 09.01.2024–27.12.2025 | 4 | 4 |
| Muş h=4 | 09.01.2024–27.12.2025 | 3 | 4 |
| Ordu h=1 | 09.01.2024–19.12.2025 | 6 | 1 |
| Rize h=4 | 09.01.2024–27.12.2025 | 3 | 4 |
| Sakarya h=3 | 09.01.2024–27.12.2025 | 4 | 3 |
| Sivas h=4 | 09.01.2024–26.06.2025 | 4 | 4 |
| Tekirdağ h=3 | 09.01.2024–27.12.2025 | 5 | 3 |
| Tokat h=4 | 09.01.2024–27.12.2025 | 4 | 4 |
| Trabzon h=3 | 09.01.2024–27.12.2025 | 4 | 3 |
| Tunceli h=4 | 09.01.2024–27.12.2025 | 3 | 4 |
| Yozgat h=2 | 09.01.2024–11.12.2025 | 3 | 2 |
| Zonguldak h=3 | 09.01.2024–27.12.2025 | 5 | 3 |
| Zonguldak h=4 | 09.01.2024–27.12.2025 | 5 | 3 |

İstanbul province h=2 örneğinde 72 geçerli hedefin 5’inde referans yok, 2’sinde yakın tarihli giriş yoktur. Referansı eksik hedefler 01.01.2024, 02.02.2024, 26.02.2024, 02.12.2024 ve 10.02.2025; son-dört-girdi boşluğu hedefleri 25.11.2025 ve 03.12.2025’tir. Diğer n=65 gruplarında son-dört-girdi boşlukları çoğunlukla 25.11, 03.12, 11.12 ve 19.12.2025 hedefleri çevresindedir. Tam örneklem seçimi scripts/forecast.py içindeki tarihsel maske ve 46-dönem referans kuralıyla açıklanır.

Nokta modları ve il ortalaması aynı ölçüm sorusu/kapsamı değildir. Nokta serisinde geçerli gözlem sayısı daha az; il ortalamasında alan içi geçerli pikseller toplulaştırılır. Bu yüzden n=46 ve n=65 tek bir aynı deney içinde çelişen iki sayı olarak yorumlanmamalıdır.

### Kış hatası

2026 Erzurum h=4, Ocak–Şubat diliminde 8 eşleşmiş hedef bulundu:

| Model | n | RMSE °C | Yanlılık °C |
|---|---:|---:|---:|
| LSTM | 8 | 13,7519 | +12,8985 |
| XGBoost | 8 | 13,3815 | +11,8073 |

İki model de soğuk dönemde belirgin biçimde fazla tahmin ediyor. Kök neden bu denetimde nedensel olarak sınanmadı; mevsim/iklim temsili, gözlem eksikliği ve bölgesel genelleme olası araştırma başlıklarıdır. Yeni eğitim yapılmadı.

## Mekânsal modeller

Çok yıllı deneyin kayıtlı bölünmesi eğitimde 2018–2023, testte 2024–2025; test ili de eğitim illerinden ayrı tutulmuş. A: NDVI/NDBI, B: bunlara ek rakım/eğim. Kaydedilmiş skorlar ve split manifestleri mevcut.

Güncel Windows ortamında scripts/audit_existing.py tekrarında ilk XGBoost artefaktı Antalya-A-XGBoost.joblib yüklenirken durdu. Dört mekânsal XGBoost joblib anlık görüntüsünün tümü aynı XGBoosterUnserializeFromBuffer / input stream corrupted hatası verdi. Dosyaların SHA-256 değerleri eski results/audit-2026-11-29/datasets/spatial-verified.csv tablosundaki değerlerle eşleşiyor. Bu, dosyanın denetimden sonra değişmediğini gösterir; modelin yeniden yüklenebildiğini kanıtlamaz.

Eski tabloda Antalya B XGBoost için n=971, RMSE=8,04295 °C, R²=−0,04357; eğitim ortalaması referansı RMSE=8,99685 °C olarak kayıtlıdır. Negatif R², test verisinin kendi ortalamasını sabit tahmin eden ölçüte göre kare hata toplamının daha yüksek olduğunu söyler. Eğitim ortalamasını kullanan referans başka olduğundan, negatif R² ile bu referansı geçmek aynı anda mümkündür. Bölgesel/özellik dağılımı kayması olası etkendir; eldeki kanıt tek bir nedensel açıklamayı doğrulamıyor.

XGBoost belgeleri JSON/UBJSON model dosyaları için geriye uyumluluk garantisi verir; pickle/joblib bellek anlık görüntülerinin biçimi sürümler arasında kararlı değildir. Bu belgelenmiş taşınabilirlik riskiyle mevcut hata uyumludur, ancak artefaktların üretildiği kesin sürüm/platform kaydı bulunmadığından kök neden kesinleştirilemedi: [XGBoost Model IO ve uyumluluk](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html).

Eski mekânsal metrikler **tarihsel kayıttır**, bu Windows tekrarında onaylanmış yeni sonuçlar değildir. Eksik kaynak ortamı veya yetkili yeniden eğitim kararı olmadan modeller yeniden üretilmedi. İleride onaylı model işlemi yapılırsa XGBoost’u JSON/UBJSON biçiminde saklayıp aynı test tablosuyla tahmini tekrar doğrulamak gerekir.

## Sonuç ve sınırlamalar

- **DOĞRULANDI:** Zamansal LSTM/XGBoost modelleri yükleniyor; 2024–2025 ile 2026 gözlem hedefleri tekrar tahmin edildi; 8–32 günlük ufuk hizalaması ve iki ardışık tahmin tutarlılığı kontrol edildi.
- **DOĞRULANDI:** Eksik Seasonal Naive referansı gerçek ölçüm eksikliğinden kaynaklanıyor; kohort ayırımı model örneklerini koruyor.
- **BAŞARISIZ:** Dört mekânsal XGBoost joblib artefaktı mevcut ortamda açılamadı; bu nedenle mekânsal yeniden üretim başarısız.
- **KISMEN DOĞRULANDI:** 2024–2025 ilk ayırımı eğitim yılı 2022’den sonradır; ancak aynı test kümesi önceki model geliştirme/denetiminde kullanıldığı için yeni ve kör bir doğrulama seti değildir. 2025 arşiv eksikleri örneklemi azaltır.

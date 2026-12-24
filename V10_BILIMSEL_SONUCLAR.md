# V10 bilimsel sonuçlar

## Zamansal tahminler

20 yapılandırma aynı 6.891 il, başlangıç, hedef ve ufuk anahtarında karşılaştırıldı. Eğitim hedefleri en geç 2022, kalibrasyon 2023, retrospektif değerlendirme 2026. Aktif modeller donduruldu. Ridge, ağaç ve LSTM adayları elle eğitildi. 8/16/24 dönemlik pencereler, mevsimsel özellikler, gecikmeler ve eksik değer göstergeleri araştırıldı. Eşit ağırlıklı CatBoost ve LSTM birleşiminin ağırlığı önceden sabitlendi. Sonuçlara göre aktif model seçilmedi.

| model | n | mae | rmse | bias | r2 |
|---|---|---|---|---|---|
| CatBoost | 6891 | 3.628 | 4.693 | 0.802 | 0.826 |
| CatBoost+LSTM | 6891 | 3.451 | 4.429 | 0.762 | 0.845 |
| HistGB-16 | 6891 | 3.192 | 4.042 | 1.800 | 0.871 |
| HistGB-24 | 6891 | 3.096 | 4.013 | 1.685 | 0.873 |
| HistGB-8 | 6891 | 3.221 | 4.027 | 2.143 | 0.872 |
| LSTM | 6891 | 4.708 | 6.046 | 4.099 | 0.711 |
| LSTM-12 | 6891 | 3.772 | 4.599 | 2.476 | 0.833 |
| LSTM-24x12 | 6891 | 3.604 | 4.498 | 0.723 | 0.840 |
| LightGBM | 6891 | 3.432 | 4.374 | 1.210 | 0.849 |
| Ridge-16 | 6891 | 3.209 | 4.046 | 1.760 | 0.871 |
| Ridge-24 | 6891 | 3.200 | 4.118 | 1.452 | 0.866 |
| Ridge-8 | 6891 | 3.331 | 4.189 | 2.086 | 0.861 |
| SeasonalNaive | 6891 | 5.272 | 6.185 | 4.064 | 0.698 |
| XGB-depth2-16 | 6891 | 3.301 | 4.125 | 1.829 | 0.866 |
| XGB-depth2-24 | 6891 | 3.398 | 4.291 | 1.923 | 0.855 |
| XGB-depth2-8 | 6891 | 3.324 | 4.123 | 2.170 | 0.866 |
| XGB-depth4-16 | 6891 | 3.240 | 4.238 | 1.325 | 0.858 |
| XGB-depth4-24 | 6891 | 3.199 | 4.230 | 1.523 | 0.859 |
| XGB-depth4-8 | 6891 | 3.208 | 4.047 | 1.925 | 0.871 |
| XGBoost | 6891 | 3.717 | 5.159 | 2.623 | 0.790 |

Şehir, mevsim ve ufuk kırılımları alternatives/scores.csv içinde. Hataların işareti tahmin eksi gözlemdir. temporal/intervals.csv ve alternatives/intervals.csv 2023 kalibrasyon artıklarından hesaplanan nominal %90 aralıkların gerçek 2026 kapsamını verir. Ardışık tarihler ve iller bağımlıdır. [Zamansal ayrım](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) · [Zaman serilerinde konformal aralıklar](https://proceedings.mlr.press/v162/zaffran22a.html)

## Mekânsal deneyler

Önceki 49 saha-tarih, 19.600 hücre, 9.690 ortak satır ve 2.848 dış test anahtarı korunuyor. 2024–2025 test sonuçları önceden incelenmiştir. V10'da farklı iki 2026 sahnesi Landsat ve Sentinel-2 ile eşlendi. 20×20 grid içinden önceden belirlenmiş 16 hücreye SRTM, Dynamic World ve günlük ERA5-Land eklendi. Antalya Elmalı'da 12 hücre ortak geçerli. Erzurum'da optik ve termal kalite filtrelerinden sonra ortak gözlem sıfır. Bu sahne için hata metriği hesaplanamadı.

| model | group | n | mae | rmse | bias | r2 |
|---|---|---|---|---|---|---|
| Ridge | A | 12 | 6.555 | 6.970 | 6.555 | -13.923 |
| RandomForest | A | 12 | 5.681 | 6.063 | 5.681 | -10.294 |
| LinearRegression | A | 12 | 6.567 | 6.987 | 6.567 | -13.999 |
| XGBoost | A | 12 | 5.561 | 6.079 | 5.561 | -10.352 |
| Ridge | B | 12 | 6.669 | 7.049 | 6.669 | -14.263 |
| RandomForest | B | 12 | 7.032 | 7.570 | 7.032 | -16.606 |
| LinearRegression | B | 12 | 6.706 | 7.086 | 6.706 | -14.423 |
| XGBoost | B | 12 | 6.584 | 7.124 | 6.584 | -14.591 |
| Ridge | C | 12 | 6.326 | 6.946 | 6.326 | -13.821 |
| RandomForest | C | 12 | 6.804 | 7.365 | 6.283 | -15.662 |
| LinearRegression | C | 12 | 6.252 | 6.927 | 6.237 | -13.740 |
| XGBoost | C | 12 | 7.325 | 7.891 | 7.013 | -18.129 |
| Ridge | D | 12 | 1.794 | 2.265 | -1.175 | -0.576 |
| RandomForest | D | 12 | 3.767 | 4.297 | 3.410 | -4.671 |
| LinearRegression | D | 12 | 2.053 | 2.516 | -1.594 | -0.944 |
| XGBoost | D | 12 | 2.105 | 2.485 | 1.906 | -0.897 |

Elmalı'da D grubunun XGBoost hatası A, B ve C'den küçük. Yine de bu sahnede hedeflerin ortalamasını kullanan referansın altında kaldığı için R² negatiftir. Yakın 12 hücre 12 bağımsız hava durumu örneği oluşturmaz. Dört il-dışı model ailesinin dosya özetleri independent/all-frozen-scores.csv içindedir. V9’un grup bazlı doğrulama, dağılım farkı ve yalnız eğitim verisinde değişken önemi sonuçları results/v9-20261213 altında korunur. Antalya kıyı maskeleri ve İstanbul'da dışlanan sıcak hücreler C/D genellemesini kısıtlar.

Antalya'da geçiş 08.40 UTC. Örnek kaynak pikselinde en yakın saatlik hava sıcaklığı 18,67 °C, günlük ortalama 14,50 °C. Erzurum'da 07.50 UTC geçişinde en yakın saat 08.00 UTC. Yaklaşık 11,1 km kaynak pikselleri için saatlik karşılaştırma bağımsız bir tanıdır. Dondurulmuş D modelinin günlük girdisi korunmuştur.

## Spark ve pandas

Gerçek MODIS piksel CSV'sinde şehir-tarih ortalamaları üç ölçekte, her motorda üç kez çalıştırıldı. Tablodaki süre ortancası ilk ve iki sıcak çalışmayı, bellek değeri ölçülen süreç ağacının tepesini içerir. Tek makine ve iki Spark iş parçacığında pandas daha düşük gecikme ve bellekle çalıştı. Dağıtık makineler için başabaş noktasını bu deney belirlemez.

| engine | rows | median_s | peak_MiB | median_cpu_s |
|---|---|---|---|---|
| pandas | 266636 | 0.128 | 100.066 | 0.125 |
| pandas | 1333181 | 0.519 | 151.504 | 0.531 |
| pandas | 2666362 | 0.994 | 251.832 | 1.000 |
| spark | 266636 | 0.324 | 680.047 | 0.828 |
| spark | 1333181 | 0.842 | 685.320 | 1.938 |
| spark | 2666362 | 1.302 | 817.945 | 3.062 |

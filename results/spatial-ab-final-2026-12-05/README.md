# A/B 2024–2025 LOCO yeniden değerlendirmesi

Bu arşiv mevcut `data/summer.csv` gerçek pilot gözlemlerini kullanır. İstanbul, Antalya ve Erzurum sırasıyla dışarıda bırakılmış; 2018–2023 diğer iller eğitim, 2024–2025 dışarıda tutulan il bağımsız testtir. Hiperparametre seçimi yalnızca eğitim illerinin saha bloklarında yapılmıştır. Bu test dönemi önceki analizlerde görüldüğünden çalışma keşifsel yeniden analizdir; yeni doğrulama seti değildir.

`scores.csv` MAE/RMSE/R²/bias değerlerini il, grup ve model bazında içerir. `spatial-confidence.csv` A→B farkı için aynı test hücrelerinde tam saha bloklarını yeniden örnekler. Her ilde yalnızca 3 saha bloğu olduğundan aralıklar keşifsel ve sınırlı kümeli olarak işaretlenmiştir. `experiment.json` kaynak veri, kod ve model SHA-256 sürümlerini kaydeder. `test.csv.gz`, `split-manifest.csv.gz`, `validation.csv`, kapsam ve aralık dosyaları yeniden inceleme içindir.

Bu arşivin B grubu AWS Terrain Tiles / Skadi HGT birleşik DEM'den gelen eski `height`/`slope` sütunlarını kullanır. GEE SRTM ile yeniden eşleştirilmiş A/B/C/D karşılaştırması ayrı deney arşivi olmalıdır.

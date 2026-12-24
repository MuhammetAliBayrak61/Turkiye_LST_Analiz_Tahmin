# Modeller ve eğitim

Dondurulmuş il modellerinin sürüm önekleri LSTM için a2b118b700d6 ve XGBoost için 3dbea3c085c5. Tam kimlikler results/v10/snapshot.json içindeki release.platform.model_versions alanındadır. Model, ön işleme bileşenleri ve eğitim yılı models altında kayıtlıdır. Yeni dönem geldiğinde Airflow SHA-256 denetimiyle mevcut dosyaları açar. Geçerli gözlem bulunmayan il ile henüz değerlendirilmemiş ileri tahmin ayrı saklanır.

Python 3.12 ortamında bağımlılıklar için requirements.txt, yalnız araştırma deneyleri için requirements-v10-manual.txt kullanın. Windows PowerShell'de proje kökünde çalıştırılan örnekler aşağıdadır. Çıktı klasörü için kullanılmamış bir ad seçin.

```powershell
$env:KERAS_BACKEND='jax'
python scripts/update_forecasts.py --mode province --data results/v10/province-source.csv --output yeni-il-tahminleri.csv
python scripts/forecast.py --mode province --data results/v10/province-source.csv --windows 8 16 24 --train-end 2022 --val-end 2023 --test-end 2026 --out manuel-egitim-01
```

İkinci komut elle başlatılan eğitimdir. Airflow'un DAG'ında bu komut yoktur. V10 manuel araştırma kodu scripts/v10_temporal.py ve scripts/v10_alternatives.py içindedir. Bunlar sonuç dizini mevcutsa durur. Deneyi yeniden üretmek için ayrı çalışma kopyası ve yeni araştırma çıktı yolu kullanın.

İl-dönem ve tek piksel tahminleri zamansal modellerden gelir. A/B/C/D modelleri aynı tarihteki Landsat LST'yi optik, topoğrafik, arazi örtüsü ve meteoroloji değişkenlerinden kestirir. Araştırma adayları otomatik model seçimine veya yayına bağlı değildir.

## V11 manuel araştırma

Python 3.12 ortamında proje kökünden python scripts/v11_select.py yalnızca 2022 sonuna kadarki verilerde hiperparametreleri karşılaştırır. Araştırma sonuçları results/v11/selection.csv içindedir. Dondurulmuş modellerin 2024 başlangıçlı çıktısını üretmek için scripts/evaluate_temporal.py --data results/v10/province-source.csv --mode province --start 2024-01-01 --out ile yeni bir çıktı dizini belirtin. Merkezi deney ve hazırlık kuralları results/v11/protocol.json içindedir.

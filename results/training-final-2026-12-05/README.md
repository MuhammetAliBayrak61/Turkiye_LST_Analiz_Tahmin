# 2025 bağımsız testli eğitim artefaktları

Dört deney modu için LSTM ve XGBoost ağırlıkları, önişleme dosyaları, doğrulama seçim kayıtları, test tahminleri ve cohort bazlı metrikler içerir. Bu arşiv 2026-12-05 çalışmasında `work/training-2026-12-05-final-scope` altında üretildi.

Eğitim/test ayırımı her deneyin `experiment.json` dosyasındadır. 2024–2025 hedefleri bağımsız testtir; pencere seçimi yalnızca eğitim/doğrulama bölümünde yapılmıştır. `future-*.csv` dosyaları son dönem olan 2025 sonundan başlayan tarihsel arşiv tahminleridir; bugünün ileriye dönük tahmini değildir.

Her asıl eğitim dosyasının SHA-256 değeri `SHA256SUMS.txt` içindedir; manifest ayrıca kaynak ve kopya dosyaların bire bir hash eşleşmesini doğrular.

# V11.6 · 21 Aralık 2026

Yerel staging uygulaması http://127.0.0.1:5281/ üzerinden çalışır. Kurulumdan sonra deploy/start-v11-staging.ps1 ile başlatılır. Docker ve Airflow açık olmalıdır.

airflow/daily_inference_dag.py yalnızca V11 staging ayarıyla beş dakikada bir çalışır. scripts/daily_inference.py Türkiye günü, kaynak SHA-256 özeti ve iki model sürümü değişmediyse çıkarımı atlar. Kalıcı durum biriminde daily-history ile daily.json saklanır. Eğitim veya üretime geçiş yapmaz. API /api/daily-forecasts yanıtını aktif yayının veri ve model sürümleriyle sınırlar. React her dakika kontrol eder. Çevrimdışı Atlas yalnızca arşivdeki dönemleri gösterebilir.

21 Aralık gerçek çalıştırmasında 324 il-hedef satırının 316'sında iki modelin de sonucu alındı. Saat 08.00 ve 08.05 UTC zamanlı Airflow çalışmaları başarılı. Tekrar denemesi aynı kayıtları korudu. scripts/check_daily_inference.py ile 22 Aralık simülasyonunda 23 Ocak hedefi 17–24 Ocak dönemine eşlendi. 27 Aralık simülasyonunda son girdinin üzerinden dört dönem geçtiği için yeni tahmin üretilmedi. Tarayıcı testi canlı ve çevrimdışı görünümde 22 Aralık hedeflerini doğruladı. Simülasyon sonuçları yayınlanmadı.

Son kaynak dönemi 25 Kasım. Üç eksik dönem için modelin eğitimdeki eksiklik işareti ve son değer kuralı geçerlidir. Sonuçlar deneysel ve düşük güvenlidir. Dört adımı aşan hedefler için değer üretilmez. Eski dönemler gösterildiğinde hesaplama tarihi korunur.

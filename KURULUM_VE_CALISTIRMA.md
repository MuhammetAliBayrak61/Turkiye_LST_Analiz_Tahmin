# Türkiye LST V11 kurulumu

ZIP'i yazılabilir bir klasöre çıkarın. Çevrimdışı Atlas için kökteki **Atlas_Guncel_V11.html** dosyasına çift tıklayın. Harita katmanı menüsünde gerçek MODIS gözlemi ile model tahmini arasında geçiş yapabilirsiniz. Son gözlem dönemi 25 Kasım 2026'dır.

## Yerel web uygulaması

Windows'ta Docker Desktop'ı Linux konteynerleriyle başlatın. Proje kökünde PowerShell üzerinden çalıştırın.

```powershell
.\deploy\start-v11-staging.ps1
```

Çalıştırma ilkesi dosyanın başlatılmasını engellerse kurumunuzun onaylı PowerShell yöntemini kullanın. İlk kurulumda imaj ve paket indirmek için internet gerekir. Web uygulaması [yerel Atlas](http://127.0.0.1:5281/) ve zamanlayıcı [yerel Airflow](http://127.0.0.1:8089/) adresindedir. Windows güvenlik duvarında dış erişim kuralı açmak gerekmez.

Yeni kurulumda özel dosyalar varsayılan olarak kullanıcı profilindeki LocalAppData/TurkiyeLST/v11-staging altında oluşturulur. Başlatıcı mevcut staging volume'u bulursa mevcut sırları kullanır. Bunlar otomatik bulunamazsa LST_V7_STAGING_DB_PASSWORD_FILE ve LST_V8_STAGING_API_PASSWORD_FILE değişkenlerine mevcut dosyaların yollarını verin. Parolaları komut satırına yazmayın. Airflow yerel yönetici parolasını etkileşimli ayarlamak için çalışan konteynerde şu komutu kullanabilirsiniz.

```powershell
docker exec -it turkiye-lst-v11-staging-airflow-1 python /project/support/airflow/reset_local_airflow_admin_password.py
docker restart turkiye-lst-v11-staging-airflow-1
```

PostGIS verileri ve Airflow geçmişi Docker volume'larında tutulur. Başlatıcı boş veritabanına V11 kopyasını yükler. Dolu veritabanı için geçmişi koruyan yayıncı yalnızca doğrulanmış Airflow adaylarını kabul eder. Günlük 06.00 UTC zamanlaması yerel staging içindir. Yerel bağlantı ve gözlemleri kontrol etmek için tarayıcıdan /health, /api/atlas ve /api/iller/Antalya uçlarını açın.

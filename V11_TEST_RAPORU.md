# V11 test raporu

| İşlem | Sonuç ve kanıt |
|---|---|
| Python | 102 geçti, 1 atlandı. results/v11/python-final.xml |
| .NET | 8 geçti. results/v11/v11.trx |
| React | TypeScript ve tek dosya Vite derlemesi. Canlı ve çevrimdışı tarayıcı sonuçları results/v11/browser.json |
| Temiz PostGIS | V11 Compose projesinde yeni volume oluşturuldu, seed ile 81 il yüklendi ve salt okunur API başlatıldı. |
| Airflow | Günlük zamanlama ve manuel runs.txt. 17 Kasım imlecinden gerçek Terra verisiyle beş aşamanın makbuzları airflow-*.json. Güncel imleçte dört görev atlandı, noop.txt. |
| Aktivasyon, geri dönüş | Gerçek aday üzerinde API denetimine bağlantı kesintisi enjekte edildi. Önceki aktif işaretçi korundu. Aynı aday yinelenince kayıt sayısı değişmedi. Manuel yeniden etkinleştirmede beş veri ucu doğrulandı. publication.json |
| Hata koşulları | Eksik karo aday oluşturmadı. Bozuk snapshot reddedildi. Katalog bağlantısı hatası algılandı. QA maskeleri gerçek görüntülerden hesaplandı. tests/test_v11.py |
| Yeniden başlatma | Docker Desktop motoru yeniden başlatıldı. PostgreSQL ve Airflow geçmişi korundu, scheduler heartbeat ve metaveritabanı sağlıklı döndü. after-restart.txt ve restart-airflow.json |
| Güvenlik | Python doğrudan sabitlenmiş araştırma bağımlılıkları, NuGet geçişli paketler ve npm kilit dosyası tarandı. Sonuçlar python-audit.json, dotnet-audit.txt ve npm-audit.json içinde. Bu kontroller tüm konteyner işletim sistemi paketlerini kapsamaz. |
| Paket | Masaüstündeki PAKET_KONTROL.json ZIP SHA-256, HTML SHA-256 ve çıkarılan kopyadaki doğrulama sonuçlarını içerir. ZIP içindeki eş adlı manifest paket içeriğini doğrular. |

Aqua için ilk yıllık Earth Engine isteği eşzamanlı toplulaştırma sınırına takıldı. Her noktayı seri okuyan sorgu aynı kalite koşullarıyla tamamlandı. Yerel yayın denetiminde Windows'a Linux sembolik bağlarını taşıma girişimi başarısız oldu. Denetim yalnızca gerekli dört girdi dosyasını taşıyarak çalıştırıldı. İkinci fiziksel Windows bilgisayarında test yapılmadı.

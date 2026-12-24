# V10 test raporu

| Test | Gözlenen sonuç | Kanıt |
|---|---|---|
| Python proje testleri | 98 geçti, 1 atlandı | results/v10/python-final.xml |
| ASP.NET Core | 8 geçti | results/v10/final.trx |
| React, TypeScript ve Chromium | Derleme başarılı. Canlı API ve ağ kapalı yerel HTML dahil 15 test geçti | results/v10/browser.json |
| Airflow, gerçek ürün | 17 Kasım başlangıcından 25 Kasım'a kadar detect, download, quality, evaluate, prepare tamamlandı. Veri özeti arşivlenen adayla aynı | results/v10/airflow-*.json |
| Airflow, yeni dönem yok | Algılama başarılı, sonraki dört görev skipped | results/v10/airflow-noop.txt |
| Yerel aktivasyon ve geri dönüş | Eski sürüme ve tekrar V10'a geçişte beş veri ucu çalıştı | results/v10/rollback.json |
| PostGIS ve API yeniden başlatma | V10 yayın kimliği korundu | results/v10/restart-health.json |
| Veri yedeği | Önceki staging pg_dump SHA-256 4a7ff39e9a7cae48c3a141d7008b2f1973cb7bb0bd300a2fe3596e4a8c632f1f. Ayrı test veritabanına geri yüklendi ve 81 il okundu | Orijinal döküm proje dışındaki v10-before-20261216 klasöründe |
| Salt okunur API | Üç tablo okunabilir. INSERT, UPDATE, DELETE, CREATE, CREATE TEMP, TRUNCATE, ALTER, SET ROLE ve DROP için 42501 | results/v10/reader.json |
| Bağımlılık denetimi | npm, .NET ve requirements.txt içindeki doğrudan Python bağımlılıklarında denetleyicilerin bildirdiği bilinen açık yok | results/v10/npm-audit.json, dotnet-audit.txt, python-audit.json |

İlk izole tekrarda çalışma sürerken proje kodu değişti. Girdi bütünlüğü kontrolü hazırlığı durdurdu. Sabit girdilerle yeni kimlik altında beş aşama geçti. İlk tarayıcı doğrulamasında iki erişilebilirlik seçicisi belirsizdi. Seçiciler düzeltildi ve tüm testler yeniden çalıştırıldı. Pytest'i yedek klasörlere de uygulayan ilk komut iki eski test kopyasını toplayamadı. Projenin tests dizininde alınan sonuç yukarıdadır.

Sürüm arşivinin CRC, SHA-256 ve ayrı dizinden açılış doğrulamasının kaydı teslim klasöründe PAKET_KONTROL.json olarak yer alır. Bu dış kayıt ZIP'in kendi dosya özetini içerir.

İlk temiz kurulumda ikinci özel dosya oluşturulurken Windows mevcut güvenli klasörün ACL kaydını tekrar yazmayı reddetti. Başlatıcı artık mevcut korumalı ACL ve tam erişim kurallarını denetliyor. İkinci sır yönetici yükseltmesi olmadan oluşturuldu. Temiz veritabanına seed, okuyucu hesabı ve API açılışı ikinci Compose projesinde doğrulandı.

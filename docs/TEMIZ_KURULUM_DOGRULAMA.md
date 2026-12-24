# Türkiye LST — Temiz Kurulum Doğrulaması

**Tarih:** 6 Aralık 2026  
**Durum:** Kısmi; temiz kopyada kod testleri geçti, fakat Docker/WSL/Airflow nedeniyle tüm canlı servis kurulumu tamamlanmadı.

## Kopya ve veri koruma
Temiz kopya work/clean-install-20261206/project altında. İlk kopya 699 dosya/272.59 MiB idi ve SHA-256 kıyaslamasında fark yoktu; sonra eklenen betikler/UI düzeltmesi iki kopyaya eşitlendi. 49 sahne, 19.600 hücre, MODIS/model arşivi ve önceki sonuçlar korunup silinmedi/üstüne yazılmadı. Rapor güncellemesinden önce docs yedeklendi: work/project-file-backups/final-docs-refresh-20261206/.

## Ortam ve sonuç

| Bileşen | Sürüm/sonuç |
|---|---|
| Python | 3.12.7; venv/dependencies kuruldu, environment check geçti; 70 test, 69 passed, 1 platform skip |
| Ruff | E9/F63/F7/F82 geçti |
| Node/npm | 24.15.0/11.12.1; npm ci, audit 0 açık, TypeScript ve Vite build geçti |
| .NET | SDK 10.0.404; restore/build, test 8/8 |
| Python audit | pip 26.2 sonrası main ve Airflow venv'de bilinen açık yok |
| Spark | PySpark/Spark 4.0.1; 19.600 gerçek satır ve 24 aggregate, Pandas farkı en çok 5,33e−14 |
| Chromium | Playwright 141.0.7390.37; offline candidate snapshot smoke geçti |
| Airflow | 3.4.0 kuruldu, Windows CLI POSIX fcntl import'unda durdu |
| Docker | CLI mevcut; Linux engine pipe permission denied |
| WSL | Wsl/E_ACCESSDENIED |

Offline browser smoke'da 81 il, A/B/C/D paneli, iki hücre haritası, 390 px viewport/scrollWidth, 0 dış istek ve 0 page error vardı. Bu canlı API testi değildir. .NET restore'da NU1900 DNS advisory uyarısı görüldü; ayrı paket denetimi açık bulmadı.

## Engeller
setup.ps1 her iki kopyada parser'dan geçti. Yerel policy RemoteSigned, dosya NotSigned ve Zone.Identifier mevcut olduğundan betik çalıştırılmadı; policy veya işaret değiştirilmedi. Paket ortamı eşdeğer görünür komutlarla kuruldu.

Docker Desktop Linux engine named pipe permission denied; WSL E_ACCESSDENIED. Son kontrolde PostgreSQL/API/Airflow portları 5432/5274/8081 dinlemiyordu. UAC/ACL aşılmadı, Docker güncellenmedi. Airflow Windows CLI fcntl modülü yüzünden çalışmadı. Bu nedenle temiz kopyada Compose, PostGIS migration, API, scheduler ve live browser E2E baştan sona doğrulanmadı. Önceki ayrı izole koşunun başarılı servis testleri temiz kurulum sayılmaz.

Earth Engine SDK kurulu; yeni venv authorization istiyor. Önceden monitoring.read için restricted_client gözlemi vardı; bu turda OAuth tekrar edilmedi. Yeni GEE işi ve EECU tüketimi 0.

## Karar ve devam adımları
25. senaryo kısmi kalır. Temiz Python/.NET/Node/browser-offline/Spark doğrulamaları başarılıdır; başka geliştiricide tam servisli kurulum kanıtlanmamıştır.
1. Kullanıcı/BT Docker Desktop Linux engine ve WSL erişimini normal yoldan düzeltmeli.
2. Sonra clean kopyada Compose health, migrations, PostGIS, API, Airflow ve canlı Playwright E2E tekrar çalıştırılmalı.
3. Airflow Linux/WSL/container'da yeniden kurulmalı ve test DB bağlantısı doğrulanmalı.
4. OAuth istemci sahibi kapsamı düzeltirse yalnız küçük GEE bağlantı/metrik testi yapılmalı; büyük iş için ayrı kota onayı gerekir.
5. Özgün TÜBİTAK planı ve yeni, daha önce görülmemiş test dönemi/şehir verisi sağlanmalı.

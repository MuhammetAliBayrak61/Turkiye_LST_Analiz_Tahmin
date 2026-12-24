# Güvenlik denetimi — 23 Aralık 2026

| Kontrol | Sonuç |
|---|---|
| Python (`pip-audit -r requirements.txt`) | Bilinen açık yok |
| Airflow ortamı (`pip-audit`, 24 Aralık, GitHub) | 3.4.0'da bir orta düzey açık bulundu, 3.4.1'e geçince bilinen açık kalmadı |
| npm (`npm audit`) | 0 açık |
| NuGet (`dotnet list api package --vulnerable --include-transitive`) | Bilinen açık yok |
| Sabit parola, anahtar ve özel anahtar örüntüsü | Eşleşme yok |
| SQL sorguları (`api/Program.cs`) | Kullanıcı girdileri parametreyle geçiyor |
| Hata yanıtları | Veritabanı ayrıntısı içermiyor. Kesintide 503 dönüyor, canlı denendi |
| API veritabanı hesabı (V11 staging) | Salt okunur, silme isteği canlı veritabanında reddedildi |
| CORS | İzin tanımlı değil, tarayıcıda yalnızca aynı kaynak |
| Başlıklar ve hız sınırı | CSP, `nosniff` ve adres başına dakikada 180 istek |
| Açık portlar | Compose dosyalarındaki portlar 127.0.0.1'e bağlı. Yalnızca kullanılmayan internet örneği (`deploy/compose.internet.example.yaml`) dışa port açar |

## Kalan riskler

| Öncelik | Risk | Öneri |
|---|---|---|
| P2 | Kökteki `compose.yaml`, API'yi veritabanı sahibi hesapla çalıştırıyor. V11 staging'de salt okunur hesap var | Gösterim ve kurulum için `deploy/start-v11-staging.ps1` kullan |
| P2 | Staging yayıncısı kurulum hesabını kullanıyor | İnternete açmadan önce ayrı, kısıtlı hesap |
| P2 | Konteyner işletim sistemi paketleri taranmadı | Docker açıkken imaj taraması |
| P3 | `.joblib` dosyaları yalnızca güvenilen kaynaktan açılmalı | SHA-256 denetimi değişikliği yakalar, zararlı dosyayı güvenli yapmaz |

Sızma testi yapılmadı. Git geçmişi bu klasörde olmadığı için taranmadı.

---

> **Aşağısı 5 Aralık 2026 kaydıdır.** Yukarıdaki bölümle çeliştiği yerde yukarıdaki geçerlidir.

# Güvenlik Denetimi — 5 Aralık 2026

## Kapsam ve sonuçlar

| Bileşen | Denetim | Sonuç |
|---|---|---|
| Python proje ortamı | pip-audit ile geçici denetim venv’indeki kurulu paketlerin tümü | pip 24.2 sürümünde başlangıçta 6 bilinen uyarı bulundu. Denetim venv’inde pip 26.3’e yükseltildi; sonra 76 paket için sıfır bilinen açık raporlandı. Proje requirements dosyaları değiştirilmedi. |
| Airflow | airflow/constraints-tested.txt içindeki sabitlenmiş paket sürümleri pip-audit ile | 132 paket; sıfır bilinen açık. Paketler kurulmadı; tarama --no-deps ile sabitlenmiş envantere uygulandı. |
| JavaScript | web/package-lock.json, npm audit --json | Sıfır açık. |
| .NET API | dotnet list api/Lst.Api.csproj package --vulnerable --include-transitive | NuGet kaynaklarında savunmasız paket yok. |
| .NET test projesi | dotnet list api.Tests/Lst.Api.Tests.csproj package --vulnerable --include-transitive | NuGet kaynaklarında savunmasız paket yok. |
| Kaynak içi gizli bilgi örüntüleri | Anahtar/token/özel anahtar ve sabit parola örüntüleri için dosya-adı bazlı tarama | Taranan kaynak/config dosyalarında eşleşme yok; .env dosyası bulunmadı. Tarama hassas değerleri yazdırmadı. |
| Git geçmişi | Eski denetim kanıtı | Eski raporda 382 Git blob’u, bulgusuz olarak kaydedilmiş. Bugünkü klasörde Git metadata’sı yok; geçmiş taraması bu kopyada tekrarlanamadı. |
| Python lint | CI ile aynı kritik Ruff kuralları | E9,F63,F7,F82 seçimi geçti. Varsayılan geniş Ruff kuralları ayrıca çalıştırılınca E701/E702 tek-satır biçim uyarıları dahil 494 bulgu verdi; mevcut CI bu stil kurallarını seçmiyor. |

## pip bulgusu ve sınırlı düzeltme

requirements.txt, pip sürümünü uygulama bağımlılığı olarak sabitlemiyor. Projenin kendi .venv klasörü bozuk olduğundan denetim için ayrı bir çalışma venv’i kuruldu; o ortam Anaconda tabanından pip 24.2 ile başlamıştı. Tam ortam taraması 76 kurulu pakette 6 advisory’yi yalnızca pip paketinde buldu.

Yalıtılmış çalışma venv’inde pip 26.3’e yükseltme yapıldı ve tam tarama tekrarlandı. Sonuç: 76 paket, 0 savunmasız paket. Bu işlem proje koduna, requirements dosyalarına veya kullanıcının diğer ortamlarına uygulanmadı. Güncel pip sürüm kayıtları düzeltmelerin ilgili 26.1–26.3 serisinde yayımlandığını gösteriyor: [pip sürüm notları](https://pip.pypa.io/en/stable/news/).

## Kod ve çalışma güvenliği

- API sözleşme testleri geçersiz koordinatları veritabanına bağlanmadan reddediyor; erişilemeyen DB için kontrollü 503 yanıtı ve liveness için DB’den bağımsız 200 yanıtı test edildi.
- Önceki mimari denetimi API sorgularının parametreli olduğunu ve geniş CORS izni kullanılmadığını bildiriyor. Bu oturumda canlı PostGIS üzerinde güvenlik testi yapılmadı.
- Kullanıcı veritabanı/volume’una bağlanılmadı, migration uygulanmadı, veri silinmedi ve gerçek parolalar okunup rapora yazılmadı.
- Docker motoru bulunmadığından proje veya Airflow imajı derlenmedi; imaj taraması ve Compose çalışma zamanı güvenlik doğrulaması yapılamadı.
- GEE anahtarı/proje kimliği kullanılmadı; hiçbiri uydurulmadı.
- GitHub Actions dosyası incelendi, fakat uzak CI tetiklenmedi. GitHub’a push yapılmadı.

## Kalan risk ve eylem

**P1 — Mekânsal model taşınabilirliği:** Dört XGBoost joblib bellek anlık görüntüsü Windows üzerinde yüklenemiyor. Yalnızca hash kontrolü model işlevselliğini doğrulamaz. XGBoost resmi belgeleri JSON/UBJSON model biçimlerine geriye uyumluluk verirken pickle/joblib bellek görüntülerinin sürümler arasında kararlı olmadığını belirtir: [XGBoost Model IO](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html). Kaynak çalışma ortamı ve üretildiği sürüm kaydı bulunmalı; sonraki onaylı model işleminde kalıcı biçime geçilmelidir.

**P2 — Çalışma ortamı:** Projedeki .venv bozuk ve eski klasör yoluna işaret ediyor. Bu denetimde kullanılan geçici venv başarıyla test edildi; proje .venv’i korunarak bırakıldı.

**P2 — Çalışma zamanı:** Docker Linux motoru yok ve gerçek PostGIS veritabanı erişimi/kimlik bilgileri sağlanmadı. Güvenlik veya entegrasyon tamamlandı iddiası bu nedenle verilemez.

**P3 — Stil:** İsteğe bağlı geniş Ruff biçim taraması mevcut tek satırlı kod stiline takılıyor. CI’da seçili kritik lint kuralları geçiyor; kod yeniden biçimlendirilmedi çünkü doğrulanmış işlevsel arıza yok ve yaygın biçim değişikliği inceleme kapsamını gereksiz büyütürdü.

## Sınırlar

Bu bulgular bilinen açık veritabanlarına karşı paket sürümü taraması ve sınırlı kaynak örüntüsü aramasıdır; dinamik sızma testi, tedarik zinciri imza doğrulaması, tam Git geçmişi taraması veya üretim altyapısı denetimi değildir.

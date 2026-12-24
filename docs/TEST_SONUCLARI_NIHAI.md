> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Nihai Test Sonuçları — 5 Aralık 2026

Bu belge ikinci geliştirme aşamasındaki son kod değişiklikleri ve araştırma artefaktları içindir. Raporlar arasında sayılar çelişirse bu tarihli sonuçlar, önceki ilk denetim sonuçlarının yerine geçer.

## Otomatik testler

| Alan | Komut / kontrol | Sonuç | Açıklama |
|---|---|---|---|
| Python | python -B -m unittest discover -s tests -p "test_*.py" -v | 50 test: 49 başarılı, 1 atlandı, 0 başarısız | Atlanan test Airflow adayının Linux/WSL çalışma zamanı istemesinden kaynaklanıyor |
| .NET | dotnet test C:\Users\bayra\Desktop\Bitirme_Projesi_Denetim_2026_11_30\api.Tests\Lst.Api.Tests.csproj --artifacts-path C:\Users\bayra\Documents\Codex\2026-12-05\files-pasted-by-the-user-g\work\dotnet-artifacts-final --verbosity minimal | 6 başarılı, 0 başarısız, 0 atlanan | NU1900 uyarısı: nuget.org güvenlik feed’ine erişim yok; test başarısını değiştirmedi, advisory taraması güncel feed ile doğrulanmış sayılmaz |
| TypeScript | npx tsc --noEmit | Başarılı | TS tip kontrolü |
| Frontend | npm run build | Başarılı | Vite 6.4.6 production build |
| Headless UI kabulü | node work/test_csv_download.cjs | Başarılı | Yerel offline HTML, kurulu Chrome ile açıldı. Adana seçimi; CSV adı, UTF-8 BOM, il gözlemi, valid_pixels alanı ve veri satırları doğrulandı. Antalya’da A/B mevcut ve C/D sonuçlarının eksik olduğu status tablosu kontrol edildi |
| Docker Compose | LST_DB_PASSWORD=local-validation-placeholder docker compose -f compose.yaml config --quiet | Başarılı | Yalnızca statik YAML/config kontrolü; gerçek parola kullanılmadı ve servis başlatılmadı |
| Ruff kritik doğruluk seçimi | python -m ruff check --no-cache --select E9,F63,F7,F811,F821,F822 ... | Başarılı | Geniş varsayılan stil seçimi ayrıca 74 E701/E702 kompakt biçim uyarısı verdi |

## Model ve veri doğrulama

- Temporal LSTM/XGBoost modelleri dört modda yeniden üretildi. Test hedefi seçimi doğrulama bölümünde yapıldı. Model replay’inin en büyük farkı 2.98e-6 °C oldu.
- Model metrik tablolarında MAE, RMSE, R², bias ve n bulunuyor. Paired ve Seasonal Naive common-three örneklemleri ayrı tutuluyor.
- Spatial A/B’de 2024–2025 holdout sonuçları üç pilot şehir için üretildi; test şehir/yıl örneklemleri model seçimi için kullanılmadı. Site-block bootstrap kodu sabit seed ile tekrarlanabilir test edildi; yalnızca üç bağımsız site kümesi olduğu için aralıklar sınırlı.
- GEE test harness’i (work/ee_auth_and_collection_check.py) Google OAuth callback ve turkiye-lst-bitirme projesiyle initialize aşamasında bekliyor. Earth Engine bağlantısı, altı koleksiyon ve C/D gerçek verisi bu rapor tarihi itibarıyla doğrulanmış değil.
- Veri sızıntısı testleri zaman sıralı split, validation-only seçim ve uzamsal grup ayrımı için geçti. Ancak 2024–2025 dönemi önceki geliştirme/analizlerde görüldüğünden tamamen yeni kör test olarak sunulmuyor.

## Çalıştırılamayan entegrasyon kontrolleri

| Kontrol | Durum | Engel |
|---|---|---|
| Canlı ASP.NET → PostGIS | Çalıştırılamadı | Ayrı istemciden loopback API portuna bağlantı bu ortamda başarısız oldu; çalışan test DB yok |
| PostgreSQL/PostGIS migration/spatial query | Çalıştırılamadı | Canlı PostGIS servisi yok |
| Docker build/up/healthcheck | Çalıştırılamadı | Docker Desktop Linux engine’e bağlantı yok |
| Airflow scheduler/worker | Çalıştırılamadı | Ubuntu/WSL runtime yok; platform testi atlandı |
| GEE API/koleksiyon kontrolü | Bekliyor | Kullanıcının yerel OAuth giriş dönüşü gerekli |
| GEE tam 49-sahne C/D üretimi | Başlatılmadı | Önce auth ve küçük smoke; sonra kota/hacim tahmini ve kullanıcı onayı gerekli |

## Ek notlar

- pytest paketi bu çalışma ortamında yoktu; proje Python suite’i unittest ile yürütüldü.
- Web Playwright runner’ın proje içi test-results klasörüne yazdığı ayrı deneme Windows EPERM hatasıyla durdu; bu sonuç başarılı test sayısına dahil edilmedi. Yeni CSV/status davranışı ayrı node/test betiğiyle doğrudan headless Chrome’da doğrulandı.
- docker compose config geçmesi servislerin çalıştığını kanıtlamaz.
- Bu tabloda farklı test türleri ayrı sayılmıştır; toplamı tek bir end-to-end başarı oranı gibi sunmayın. 25 kabul senaryosunun tek tek sonucu FINAL_GEREKSINIM_MATRISI.md içindedir.

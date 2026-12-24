> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Türkiye LST Bitirme Projesi — Güncel Gereksinim Matrisi

**Güncelleme:** 13 Aralık 2026  
**İncelenen kopya:** `work/project-working-copy-20261205`  
**Kapsam kaynağı:** Kullanıcının bu oturumda verdiği görev ve 25 kabul senaryosu. Özgün TÜBİTAK araştırma/geliştirme planı proje kopyasında bulunamadı; plan görülmeden resmi kapsamın bütünü için oran verilemez.

## Durum sayımı

- **Kabul senaryoları:** 24 tamamlandı, 1 kısmen tamamlandı, 0 doğrulanamadı (**24/25 = %96** yalnızca bu kullanıcı tanımlı senaryo kümesidir).
- **A–K üst kapsamı:** 4 tamamlandı, 7 kısmi. Tamamlananlar B, D, G, H; kısmi A, C, E, F, I, J, K.
- **Özgün TÜBİTAK planı:** bulunamadı; resmi gereksinimlerle madde madde izlenebilirlik ve gerçek plan tamamlanma yüzdesi **belirlenemiyor**.

## v8 staging doğrulaması — 13 Aralık 2026

25 kabul senaryosunun önceki 24/25 durumu değişmedi. v8 elle çalıştırma tamamlandı, aday PostGIS’e yüklendi, gerçek API ve React üzerinden kontrol edildi, test sonrası staging işaretçisi önceki sürüme döndü. Salt-okunur API rolü ve yerel yedek geri yükleme provası eklendi. Günlük 06:00 UTC çizelgesi yalnız izole staging’de açık; 12 Aralık ilk planlı koşusu başarıyla yeni dönem kontrolünü yaptı ve veri yok dalında dört aşağı-akış görevini beklenen biçimde atladı. Sonraki planlı koşu 13 Aralık 06:00 UTC’dir. Bu güncelleme 2025’teki 18 eksik dönemin yalnızca kullanıcı tarafından onaylanan tek canary’sini içerir. Üretim, kamuya açık yayın, OAuth kapsam yükseltmesi veya GitHub push gerçekleşmedi.

| Aşama | v8 kanıtı | Tamamlanmamış bölüm |
|---|---|---|
| 1–3 Veri denetimi/kaynak/kota | 25 Kasım 2026 gerçek MODIS adayı 80/81 geçerli il; 4 Temmuz 2025 GEE canary 81/81; Monitoring 403 ve EECU ölçülememe kaydı | 2025’in kalan 17 dönemi; Monitoring OAuth kapsamı |
| 4 Zamansal modeller | 13.300 ortak hedefte donmuş LSTM/XGBoost; 2026 aday değerlendirmesi; doğrulama katı Ridge ablation; 322 geleceğe dönük mühürlü tahmin | Mühürlü hedeflerin henüz gözlemi yok; model otomatik değişimi yok |
| 5–6 Mekânsal deney/veri kalitesi | 49 sahne/9.690 satır korunuyor; 2.848 benzersiz held-out anahtar; kaynak kapsamı ve İstanbul sıcak hücre dışlanması ölçüldü | Yeni bağımsız Landsat sahnesi yok |
| 7 Airflow | 5 görevli manuel 25 Kasım güncellemesi başarılı; 12 Aralık planlı no-new-data koşusu; yalnız staging’de 06:00 UTC çizelgesi | 13 Aralık 06:00 UTC koşusu ve sonraki periyodik gözlem bekleniyor |
| 8–10 UI/API/PostGIS | Canlı veri kontratları; staging aktivasyon, bozuk aday ve duplicate reddi; rollback; Playwright 13/13 | Üretim PostgreSQL etkinleştirilmedi |
| 11–12 Güvenlik/kurulum | API salt-okunur üç tablo yetkisi; ACL reddi; v8 staging başlatma betiği | Bağımsız temiz makinede kurulum yok |
| 13 Yedekleme | SHA doğrulamalı dump; izole 41 tablo PostGIS restore; yerel AES-256-GCM round trip | Harici alıcı anahtarı, off-site saklama ve ölçülmüş RPO/RTO yok |
| 14 Testler | Python 93 passed/1 platform skip; .NET 8/8; Playwright 13/13 | 2026 Aralık geleceğe dönük bilimsel skorlar hedef gözlemi bekliyor |
| 15 Akademik doküman | [v8 çalışma raporu](V8_OPERASYON_2026_12_13.md) ve doğrulanabilir kaynakça | Özgün TÜBİTAK planı checkout’ta bulunamadı |

Software test adedi akademik kapsam tamamlama yüzdesi değildir. Üretim/kamuya açık platform durumu ve 25 kabul senaryosu ayrı izlenir.

Adaylar test amacıyla hazırlanmış; üretime aktive edilmemiş ve GitHub'a gönderilmemiştir.

## A–K üst kapsam izi

| ID | Gereksinim | Durum ve kanıt | Kalan zorunlu iş |
|---|---|---|---|
| A | MODIS/Landsat/Sentinel-2/SRTM/Dynamic World/ERA5-Land; kalite, eşleştirme, sürümleme, yeniden üretilebilirlik | **Kısmen.** 49 gerçek sahne/19.600 hücre ve 9.690 A/B/C/D ortak kayıt hash doğrulamalı; MODIS 81 il ve kalite adayı mevcut. | OAuth/Monitoring istemci engeli nedeniyle yeni GEE bağlantısı ve EECU ölçümü yok; kaynakların güncel EE erişimi yeniden doğrulanmalı. |
| B | 81 il haritası, MODIS geçmişi, dönem/kalite/piksel incelemesi | **Tamamlandı.** Gerçek MODIS arşivi 81 il için API ve UI canlı akışında; Antalya filtre/piksel kalite akışı browser testinde geçti. | Resmi plan ek ölçütleri varsa planla karşılaştırılmalı. |
| C | Mean/Linear/Ridge/RF/XGBoost/LSTM/Seasonal Naive, 8/16/24/32 gün; split, sürüm ve metrik | **Kısmen.** Beş mekânsal algoritma, temporal LSTM/XGBoost/Seasonal Naive ve test metrikleri mevcut; 2026 frozen retrospective değerlendirmesi yapıldı. | Önceden görülmemiş kör dönem ve gerçek operasyonel ileri tahmin doğrulaması gerekir; aday yayınlanmadı. |
| D | İstanbul/Antalya/Erzurum 300 m gerçek hücreler; A/B/C/D | **Tamamlandı.** 9.690 ortak örnek; mevcut metrikler; 48 estimator için 408 özellik önem satırı; 3 şehirde 400'er hücreli harita; coğrafi split sızıntısı 0. | 2024–25 daha önce incelendiğinden yeni kör test E kapsamında açık; importance nedensel değildir. |
| E | Kör zamansal/şehir dışı test, hata, bias, belirsizlik | **Kısmen.** MAE/RMSE/R²/bias ve blok/kapsam özetleri mevcut. | Bağımsız şehir-yıl ve daha fazla bağımsız blokla önceden kilitlenmiş doğrulama gerekir. |
| F | Airflow DAG, scheduler/worker, retry, DB akışı | **Kısmen.** Scheduler run 5/5 başarı, no-change ve retry sonrası failure yolları test edildi; DAG paused bırakıldı. | Üretim dışı güvenli veritabanı yayın/migration entegrasyonu tamam değil; son tekrar Docker pipe erişiminde engellendi. |
| G | Gerçek veride Spark/Pandas doğruluk ve kaynak karşılaştırması | **Tamamlandı.** PySpark/Spark 4.0.1; 19.600 satır, 24 aggregate, max fark 5,33e−14 ve tolerans 1e−9; süre/RSS kaydı var. | Küçük aggregate benchmarkı üretim ölçeği iddiası taşımaz. |
| H | PostgreSQL/PostGIS şema, migration, indeks, spatial sorgu | **Tamamlandı.** İzole canlı test DB'si: PG 17.5/PostGIS 3.5.2, 81 il, 19.600 hücre, GiST indeksleri ve `ST_Covers` testi. | Üretim DB yayını/işletim prosedürü kapsam dışında bırakıldı. |
| I | ASP.NET API endpoint, doğrulama, hata ve güvenlik | **Kısmen.** Canlı API+PostGIS testinde 13 kontrat kontrolü; .NET 8/8; test adayı 81 il/648 forecast kaydı. | Bütün endpoint/authorization/security senaryolarını kapsayan kalıcı CI ve tehdit incelemesi gerekir. |
| J | React/TS harita, geçmiş, tahmin, A/B/C/D, CSV, mobil, erişilebilirlik | **Kısmen.** Önceki live Playwright 10/10; son clean koşuda candidate snapshot offline 390 px smoke geçti ve taşma düzeltildi. | Son live API E2E tekrarlanmadı; tam erişilebilirlik kapsamı sürmeli. |
| K | Docker Compose, health checks, CI, servis bütünlüğü | **Kısmen.** İzole Compose servisleri test sırasında başladı ve health check geçti; statik config ve yerel testler geçti. | Son Docker erişimi `npipe` permission denied; uzak GitHub Actions çalıştırılmadı. Servis yeniden erişilebilirken test tekrar edilmeli. |

## 25 kabul senaryosu

| No | Ölçüt | Durum | Kanıt / kalan iş |
|---:|---|---|---|
| 1 | Türkiye haritası açılır | **Tamamlandı** | Canlı API adayı ve gerçek 49 sahne harita E2E testi; `work/playwright-report-final2-20261206.json`. |
| 2 | 81 ilden biri seçilir | **Tamamlandı** | 81 il kayıtlı canlı API/UI akışı ve il seçici browser testi. |
| 3 | Gerçek API'den MODIS geçmişi yüklenir | **Tamamlandı** | 81 il MODIS adayı; API sözleşme paketi ve canlı UI testi. |
| 4 | Yıl/dönem filtresi doğru çalışır | **Tamamlandı** | Antalya 2018 filtresi live E2E; 46 MODIS dönemi kalite sayımı. |
| 5 | Tek piksel geçmişi incelenir | **Tamamlandı** | Antalya 2024, 46 dönemlik seri gerçek API payload'ından browser E2E. |
| 6 | 8/16/24/32 günlük tahmin ufukları seçilir | **Tamamlandı** | LSTM/XGBoost için 8 ufuk-harita kombinasyonu ve hedef tarih seçimi E2E'de doğrulandı. |
| 7 | LSTM ve XGBoost sonuçları gösterilir | **Tamamlandı** | Canlı API ortak 32 gün skorları; model/data sürüm alanları ve model sürüm hash'leri. |
| 8 | Seasonal Naive adil ortak örneklemde karşılaştırılır | **Tamamlandı** | `common_three` cohort'u LSTM/Naive/XGBoost için aynı 7.156 2026 hedefinde; paired cohort ayrıca ayrılmıştır. |
| 9 | Arşiv ve gelecek tahmini ayrılır | **Tamamlandı** | UI arşiv toggle testi; 2026-12-11 hedefi gelecekte olduğu için aday/gerçek ileri performans değil olarak işaretli. |
| 10 | Üç şehirde gerçek Landsat gözlemi incelenir | **Tamamlandı** | İstanbul, Antalya, Erzurum için canlı full-grid A/B/C/D harita akışı. |
| 11 | 300 m hücreler doğru gösterilir | **Tamamlandı** | Kaynak grid/row-col üzerinden 19.600 hücre; maskeli hücreler eksik olarak işaretli, sahte değer yok. İstanbul eski tek-sahne row/col sınırlaması yeni grid katmanıyla karıştırılmıyor. |
| 12 | Mekânsal tahmin gerçek ölçümle karşılaştırılır | **Tamamlandı** | Üç şehirde 2024–25 gerçek hedef ve aynı ortak anahtarlı A/B/C/D test skorları. Sonuç keşifseldir, kör test değildir. |
| 13 | A/B/C/D durumu doğru gösterilir | **Tamamlandı** | Canlı UI gerçek grup ve sonuç satırlarını gösteriyor; eksik gruplarda sonuç uydurulmuyor. |
| 14 | Metrik deney/veri/model sürümüne bağlanır | **Tamamlandı** | Tam-grid aday manifest/snapshot hash'i, cohort/sample hash'i, model sürümleri ve CSV provenance. |
| 15 | Python hattı çalışır | **Tamamlandı** | Son tekrar `python -m unittest discover -s tests -v`: 70; 69 geçti, bir Linux/WSL özel testi platform nedeniyle atlandı. |
| 16 | Airflow görevleri çalışır | **Tamamlandı** | `manual__candidate_test_2026_12_06`: 5/5; no-change skip ve retry/failure kanıtları `work/airflow-live-evidence-20261206/`. |
| 17 | Spark gerçek veride Pandas ile kıyaslanır | **Tamamlandı** | PySpark 4.0.1; 19.600 satır, 24 aggregate; max fark 5,33e−14 / 1e−9 tolerans. results/verification/pyspark4-clean-20261206/comparison.json. |
| 18 | Backend API doğru cevap verir | **Tamamlandı** | Gerçek API+DB üzerinde 13 kontrat kontrolü; .NET testleri son tekrarda 8/8. |
| 19 | PostGIS sorguları çalışır | **Tamamlandı** | PG 17.5/PostGIS 3.5.2, GiST indeksleri ve Ankara `ST_Covers` testi izole test DB'sinde. |
| 20 | React kritik akışları çalışır | **Tamamlandı** | Önceki live API E2E ve Playwright 10/10; mobil, yıl, piksel, arşiv, harita, CSV ve keyboard akışları. Son tekrar binary eksikliğinden engellendi; önceki başarılı kanıt korunuyor. |
| 21 | Docker servisleri başlatılır | **Tamamlandı** | Bu oturumdaki önceki isolated Compose çalışma testinde API/PostGIS/Airflow health check geçti. Son tekrar denemesinde Docker engine pipe izni yoktu. |
| 22 | Otomatik test ve production build geçer | **Tamamlandı** | Son tekrar Python 70 (1 skip), .NET 8/8, `tsc --noEmit`, Vite production build; Playwright önceki koşuda 10/10. |
| 23 | Önceki özelliklerde regresyon yoktur | **Tamamlandı** | Python/.NET/production build, canlı API/UI kabulü önceki başarılı koşuda; veri/model hash kontrolleri. |
| 24 | Eksik veride sahte bilimsel sonuç gösterilmez | **Tamamlandı** | Ortak 9.690 tam-vaka cohort'u; Dynamic World/ERA5 maskeleri doldurulmadı, A/B/C coverage korundu ve seçilim raporlandı. |
| 25 | Başka geliştirici için temiz kurulum doğrulanır | **Kısmen** | Reproducible talimat ve testler var; temiz başka kullanıcı ortamında GEE, Docker, Airflow ve CI baştan sona kurulup doğrulanmadı. |

## Veri/bilimsel sınırlar ve dış engeller

- Ortak örnek: 9.690/19.600; İstanbul'da en sıcak %10 hedef hücrelerinin %17,32'si ABCD ortak örnekleminde yok. Metrikler bütün şehir hedeflerine genellenemez.
- 2024–25 spatial test daha önce incelendiği için yeni kör doğrulama değildir. 2026 temporal sonuçları dondurulmuş model retrospective/out-of-time testidir; 2026-12-11 henüz gerçekleşmemiş bir aday hedeftir.
- Mevcut Google OAuth istemcisi `monitoring.read` kapsamını kayıtlı bulmadı (`403 restricted_client`); kullanıcı onayı ekranı açılmadı. Yeni GEE sorgusu/EECU ölçümü yok; önceki pilot EECU bilinmiyor.
- Son test anında Docker Desktop Linux engine pipe `permission denied`; API `:5274` ve Airflow `:8081` yerel portları yanıt vermedi. Önceki başarılı canlı testler tarihli artefaktlarla korunmuştur.
- Playwright son tekrarında `chromium_headless_shell-1194` yoktu. Browser indirilmedi; önceki Playwright 10/10 JSON korunuyor.
- Özgün TÜBİTAK planı bulunamadı. Bu yüzden resmi kapsamın tamamlanma yüzdesi hesaplanamaz.

## v7 staging yeniden doğrulama eki — 11 Aralık 2026

Tanımlı 25 senaryodaki sayım 24 tamamlandı, #25 kısmi olarak kalır; yeni staging kanıtı hiçbir senaryoyu üretime hazır/eksiksiz duruma taşımadığı için toplam yeniden sınıflandırılmadı. A–K tablosundaki kısmi statüler korunur.

| Gereksinim alanı | Yeni kanıt | Güncel sınır |
|---|---|---|
| A — veri kaynakları/sürümleme | `MODIS/061/MOD11A2` tek dönem/81 il canary; 27.786 satır, 27.248 geçerli LST, 538 eksik; aday sürüm ve SHA kayıtlı | Son kaynak tarihi 2026-01-09; EECU okunamadı; yeni dönem henüz güncel değil |
| F — Airflow | `v7-staging-statusfix2-20261211` DAG 5/5 görev başarılı; hatalı yayın-adayı görevi tek başına yeniden denendi | `LST_AIRFLOW_SCHEDULE` boş, periyodik çalıştırma yok; yeni sürüm aktif değil |
| H/I — PostGIS/API | İzole DB test kopyasında beş gerçek endpoint önce/sırasında/rollback sonrasında başarılı; invalid/duplicate aday reddi ve önceki pointer rollback'i geçti | Yeni MODIS adayı 648/648 eski ve doğrulanmamış tahmin nedeniyle API'ye aktarılmadı |
| J — React/Playwright | `tsc` ve Vite build geçti; Playwright 10 geçti, 2 ayrı provenance/status testi atlandı | Atlanan iki senaryo tamamlandı sayılmaz |
| K — servis/yedek | Docker'da API ve Airflow health 200; custom-format staging dump SHA-256 ile eşleşti, `pg_restore --list` 36 öğe okudu ve ağsız template0 hedefinde tam restore 41 tabloyla geçti | Kamu öncesi şifreli dış-yedek ve periyodik restore provası gerekir |
| Python/API kalite | Python 89 geçti, 1 platform skip; .NET 8/8 | Yeni kör bilimsel test, yeni C/D eğitimi ve üretim güvenlik incelemesi yok |

Kanıtlar `work/airflow-live-evidence-20261211/` altında, hash listesi `SHA256SUMS.txt` dosyasındadır. A/B/C/D bilimsel sonuçları değişmedi; resmi TÜBİTAK planı bulunmadığı için resmi kapsam yüzdesi yine hesaplanamaz. Ayrıntılar `FINAL_BITIRME_PROJESI_RAPORU.md` bölüm 12'dedir.

## v7 mekânsal API/UI entegrasyonu — 11 Aralık 2026, güncel ek

Bu ek, önceki v7 ekindeki 10/2 gated Playwright sonucunu ve eski staging release pointer'ını günceller. Genel 25-senaryo sayısı değişmedi: 24 tamamlandı, #25 temiz başka kullanıcı ortamında kurulum olduğu için kısmi; resmi TÜBİTAK planı hâlâ bulunamadı.

| Alan/senaryo | Yeni test kanıtı | Sınır ve durum |
|---|---|---|
| F / Airflow | Yerel `admin` parola reseti sonrası yalnız Airflow yeniden başlatıldı; metadatabase, scheduler, triggerer ve DAG processor sağlıklı. Önceden tamamlanan manuel DAG run'ı 5/5 `success`. | Zamanlama boş/manual-only; yeni DAG veya GEE işi başlatılmadı. |
| H/I / PostGIS ve API | Önceki release ile additive spatial release staging DB'de aktive edildi; beş API yolu önce/sırasında/rollback sonrası başarılı. Hatalı 81-il snapshot ve yinelenen release reddedildi; rollback ve staging'e tekrar alma geçti. | Yalnız `lst_v7_staging`; üretim DB'ye dokunulmadı. MODIS temporal adayı aktif değil. |
| D / mekânsal veri | API üç pilot ilde 6.400/6.400/6.800 hücre ve il başına 20 grup-model skor satırı döndürüyor; ortak cohort 9.690 satır, 49 sahne/19.600 hücre. | 9.690 tek ortak cohort toplamıdır, il başına değildir. Önceden hesaplanmış 2024–25 sonuçları yeni kör test değildir. |
| J / React | Staging API'ye karşı Playwright 12/12 geçti; 49-sahne A/B/C/D paneli, ortak örneklem/provenance ve aday/aktif durum görünümü dahil. | Canlı API/UI entegrasyonu doğrulandı; yeni metrik veya model eğitimi yapılmadı. |
| Python/.NET/build | Python 87 unittest geçti + iki pytest biçimli test doğrudan geçti, 1 Linux testi atlandı; .NET 8/8; TypeScript ve Vite build başarılı. | Docker research Python'da `pytest` paketi yoktu; aynı iki fonksiyon ayrı çalıştırıldı, paket yüklenmedi. |
| A / MODIS | Mevcut tek-dönem, 81-il `MODIS/061/MOD11A2` adayı korunuyor. | Adayın 648 tahmini eski/doğrulanmamış; aday aktif edilmedi. EECU bilinmiyor; yeni GEE işlemi yok. |

Staging spatial snapshot `v7-staging-spatial-ui-merge-20261211-01`, SHA-256 `f3acc756e5f3f599925eaae1085bc36aaa3d27a706ee9b1422c3518510db7679`; aktivasyon/rollback kanıtı `work/airflow-live-evidence-20261211/staging-spatial-ui-activation.json`. Eski release DB'de korundu. Yeni additive snapshot mevcut tahmin/skor/tarihçe alanlarına dokunmadan yalnız `spatial_cell_map`, `spatialExperiments` ve `experimentCells` ekledi. İlk manifestteki “il başına 9.690” etiketine dair açıklama `spatial-ui-manifest-correction.json` içindedir; bilimsel yorum ortak 9.690 kayıtlı cohort'tur.

Yukarıdaki v7 paragrafı 11 Aralık tarihli durumu gösterir; v8 durumunda günlük 06:00 UTC zamanlaması yalnız staging için açılmış ve 12 Aralık planlı no-new-data koşusu başarıyla doğrulanmıştır. Üretim aktivasyonu, kamu HTTPS yayını, yeni büyük GEE işi, yeni kör bilimsel test ve resmi TÜBİTAK kapsam eşlemesi hâlâ yapılmamıştır. EECU ölçümü yoktur. GitHub push yapılmadı.

Detaylı metrikler, hash'ler, son tekrar sonuçları ve kalan adımlar `FINAL_BITIRME_PROJESI_RAPORU.md` içindedir.

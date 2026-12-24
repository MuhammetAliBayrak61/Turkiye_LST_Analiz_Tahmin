> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Geliştirme İlerleme Durumu — 5 Aralık 2026

## Kapsam ve koruma

Çalışma, kullanıcı tarafından paylaşılan kapsam metinlerine göre sürdürülüyor. Proje kökü doğrulandı; başlangıç anlık kopyası ve dosya hash kontrolleri çalışma kaydında mevcut. Proje klasöründe Git metadata’sı yok; Git durumu/commit bilgisi doğrulanamıyor. Kullanıcı talimatına uygun olarak GitHub’a push yapılmadı. Kaynak MODIS/Landsat CSV’leri veya eski modeller silinmedi.

## Tamamlanan işler

- Zamansal deneyler 2003–2021 / 2022–2023 / 2024–2025 ile; common ve multi deneyleri 2018–2022 / 2023 / 2024–2025 ayrımıyla yeniden eğitildi/değerlendirildi. Model/data ağırlık SHA’ları, eğitim ayarları ve runtime paket sürümleri kaydedildi.
- LSTM/XGBoost paired hedef maskesi Seasonal Naive referansını zorunlu tutmuyor. Üç model ortak kohortu ayrı tutuluyor; gerçek hedefler imputasyonla doldurulmuyor.
- Gerçek MODIS bağımsız test metrikleri MAE, RMSE, R², bias ve n ile kaydedildi; test verisi model seçimi için kullanılmadı.
- Üç pilot şehirde gerçek mevcut hücre verisiyle A/B karşılaştırması yeniden üretildi; test şehir/zaman ayrımı, veri kapsamı, bias ve site-block bootstrap kayıtları eklendi.
- GEE zenginleştirme hattı SRTM rakım/eğimini, 9 Dynamic World sınıfını ve ERA hava/çiğ noktası alanlarını zorunlu kılıyor. Gerçek SRTM eklenince A/B ortak örneklem üzerinde yeniden kurulabilecek.
- İl ekranına CSV dışa aktarma ve A/B/C/D deney durumu eklendi. Ölçülmemiş C/D sonucu boş ve açıkça beklemede gösteriliyor.
- Proje kod/test düzeltmeleri: scripts/forecast.py, scripts/enrich_summer.py, scripts/spatial_research.py, tests/test_research.py, tests/test_validation.py, tests/test_audit.py, web/src/main.tsx, web/src/Province.tsx, web/tests/atlas.spec.ts, web/playwright.config.ts.
- Raporlar, gereksinim matrisi ve doğrulanmış model/spatial çıktı arşivleri outputs klasöründe hazırlandı. İstenen dört güncel rapor ve eğitim manifesti proje docs/results dizinine kopyalandı; beş kaynağın da SHA-256 eşleşmesi doğrulandı. Önceki ilk-aşama raporlarına güncel belge yönlendirmesi eklendi.

## Kabul ve test durumu

- Python unittest: 50 çalıştırıldı; 49 geçti, 1 Linux/WSL çalışma zamanı testi platform nedeniyle atlandı.
- .NET: 6 geçti, 0 başarısız.
- Frontend: TypeScript kontrolü ve Vite production build geçti.
- Headless Chrome: offline üretim uygulamasında il CSV indirmesi (Adana, UTF-8 BOM ve beklenen sütunlar) ve A/B/C/D durum gösterimi doğrulandı.
- Kritik Ruff doğruluk kuralları geçti. Geniş varsayılan stil kontrolünde 74 E701/E702 biçim uyarısı var.
- Docker Compose statik config kontrolü geçti; Docker Linux engine bulunamadığı için servisler başlatılmadı.
- Ayrıntı: outputs/TEST_SONUCLARI.md ve outputs/FINAL_GEREKSINIM_MATRISI.md.

## Güncel bilimsel kanıt

- Yeniden eğitilmiş temporal modellerin dört veri modunda 2024–2025 bağımsız zamansal holdout ölçümleri mevcut; model replay farkı en çok 2.98e-6 °C.
- MODIS 2018–2025 arşivi 27.624 il-dönem satırı ve 342 benzersiz dönem içeriyor; 2022, 2023 ve 2025 dönem boşlukları var.
- 2026 veri adayı 81 × 41 = 3.321 il-dönem satırı, 3.245 geçerli LST içeriyor; il başına gözlem sayısı aynı değil.
- Spatial A/B verisi 19.600 satır, 49 sahne grubu ve üç şehir; A/B tam özellik kapsamı 13.370 kayıt. Legacy B’de height/slope AWS Terrain Tiles/Skadi kaynağından geliyor. SRTM üzerinde adil A/B/C/D kıyası henüz yok.
- Tam sonuç ve sınırlamalar outputs/PROJE_100_TAMAMLANMA_RAPORU.md içindedir.

## Devam eden ve engelli işler

1. Kullanıcının verdiği Earth Engine Cloud Project ID: turkiye-lst-bitirme. Google OAuth tarayıcı onayı bekleniyor; credential dosyası yalnızca çalışma klasöründe geçici tutuluyor ve rapora konmuyor.
2. OAuth sonrasında önce düşük maliyetli API ve koleksiyon bandı erişim kontrolü; ardından bir sahne/400 hücrelik düşük maliyetli smoke çalıştırılacak. Sonuç ve sorgu maliyeti incelenmeden 49 sahne/19.600 hücrelik tam export başlamayacak. Bu büyük iş için kullanıcı onayı alınacak.
3. C/D gerçek çıktısı yok. Üretim ve kabul tamamlanana kadar iki grup da beklemede.
4. Canlı API/PostGIS ve Docker entegrasyonu: Docker Desktop Linux engine ve ayrı test DB bekliyor. Kullanıcı veritabanına işlem yapılmadı.
5. Airflow runtime: Ubuntu/WSL gerekiyor; Spark benchmarkı bu turda tekrar koşmadı.
6. 2023 İstanbul 389/400 ham hücre CSV’si bu proje kopyasında yok; tarihsel sayı tekrar sayılmadı.
7. Proje kopyasında .git yok ve eski proje .venv’i bozuk. Çalışan audit/training ortamı ayrı çalışma dizininde kaldı.

## Sonraki somut işlemler

1. Kullanıcı OAuth dönüşünü aldıktan sonra session callback’i kontrol et; EE initialize, API smoke ve altı koleksiyonun band adlarını doğrula.
2. Tek sahnelik smoke çıktılarını incele, manifest/hash ve EECU tahminini raporla.
3. 49 sahnelik gerçek C/D export için maliyet/kota ve veri hacmi tahmini çıkar; kullanıcıdan bu işlem için onay iste.
4. Onayla alınmış veri üzerinde SRTM eşlenik A/B/C/D modellerini çalıştır; veri/model sürümü, test sızıntısı ve blok bootstrap’i kaydet.
5. Gerçek C/D kanıtı oluştuğunda rapor/matris ilerleme sayısını ve A/B/C/D satırlarını güncelle; ilgili testleri tekrar et.
6. Ayrı test DB ve çalışan Docker/Linux ortamında API/PostGIS/Airflow kabul akışlarını tamamla.

**Güncel tamamlanma hesabı:** 25 kabul senaryosunun 7’si tamamen kanıtlandı, 15’i kısmi, 3’ü çalışma zamanı/yetki nedeniyle doğrulanamadı. Kanıta dayalı kabul oranı %28’dir; proje %100 tamamlanmış değildir.

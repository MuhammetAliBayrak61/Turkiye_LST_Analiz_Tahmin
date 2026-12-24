> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Türkiye LST — Son Geliştirme Durumu

**Güncelleme:** 6 Aralık 2026

- 25 kullanıcı kabul senaryosu: 24 tamamlandı, #25 temiz kurulum kısmi.
- A–K: B, D, G, H tamamlandı; A, C, E, F, I, J, K kısmi.
- Özgün TÜBİTAK planı bulunmadığından resmi kapsam oranı hesaplanamıyor.
- 49 gerçek Landsat sahnesi/19.600 hücre, 9.690 ABCD örneklemi, MODIS arşivi, modeller ve önceki sonuçlar korundu.

Bu çalışmadaki yeni geliştirmeler: gerçek PySpark 4.0.1 benchmark betiği ve çıktısı; 48 modelden 408 satırlık betimleyici feature importance; üç şehirde 400'er hücrelik test haritası; mobil A/B/C/D tablo taşma düzeltmesi; setup.ps1 Python 3.12 keşfi ve pip 26.2.

Temiz tekrar: Python 70 test (69 geçti/1 platform skip), .NET 8/8, Ruff, TypeScript/Vite geçti; npm audit 0 açık, güncel pip-audit bilinen açık bulmadı. PySpark max fark 5,33e−14. Offline Playwright smoke geçti, canlı API suite son tekrar çalışmadı. Docker pipe permission denied, WSL E_ACCESSDENIED, Airflow Windows CLI fcntl engeli. GEE OAuth/EECU tekrarlanmadı; yeni EECU 0.

Kalan işler: TÜBİTAK planını getir; OAuth client kapsamını düzelt; Docker/WSL erişimini sağla; clean Compose/PostGIS/API/Airflow ve live browser testlerini tekrarla; yeni ve görülmemiş şehir-yıl verisiyle kilitli kör doğrulama yap. Veri silme, üretime yayın, ücretli servis veya GitHub push yapılmadı.

Ayrıntı dosyaları: FINAL_BITIRME_PROJESI_RAPORU.md, FINAL_GEREKSINIM_MATRISI.md, SON_TEST_KANITLARI.md, TEMIZ_KURULUM_DOGRULAMA.md.

## 11 Aralık 2026 — v7 staging devamı

- Airflow yerel yönetici parolası gizli terminal girişiyle güncellendi; değer rapora/loglara alınmadı. `yayin_adayi` hatası giderildi ve manuel DAG run 5/5 tamamlandı.
- Bir gerçek MODIS/061/MOD11A2 dönemi (2026-01-09), 81 il sınırıyla aday olarak işlendi. 27.786 arşiv satırının 27.248'i LST geçerli, 538'i eksik/QA maskeli. Aday hazırlanmış durumda, aktif değil.
- Adayın 648 tahmin satırının tamamı eski ve `unverified_forecast`; yayın kapısı geçmedi. Önceki aktif release pointer rollback testi sonrası korundu.
- İzole PostGIS/API geçiş testinde beş gerçek API yolu, invalid/duplicate ret ve rollback geçti. API/Airflow health 200.
- Python 89/89 (1 platform skip), .NET 8/8, React production build geçti; Playwright 10 geçti/2 gated senaryo atlandı.
- Staging backup komutu düzeltildi; 1.575.851 bayt dump ve SHA-256 sidecar/`pg_restore --list` doğrulandı. Init tamamlandıktan sonra ağsız, geçici PostGIS 17/template0 hedefine tam restore geçti: 41 tablo, 21.834.899 bayt, PostGIS 3.5.2; kaynak staging DB değişmedi, test konteyneri kaldırıldı.
- Günlük zamanlama boş/manual-only kaldı. Üretim aktivasyonu, kamuya açık yayın, GitHub push, yeni büyük GEE işlemi ve yeni C/D deneyi yapılmadı. EECU ölçülmedi.

Güncel kanıt ve rapor: `FINAL_BITIRME_PROJESI_RAPORU.md` §12, `FINAL_GEREKSINIM_MATRISI.md` v7 eki ve `work/airflow-live-evidence-20261211/`.

## 11 Aralık 2026 — mekânsal sonuçlar staging arayüzüne bağlandı

- Önceki 49-sahne A/B/C/D sonuçları kayıp değil; v6'da yeniden çalıştırılmadı. Mevcut kaynak deney paketi hash doğrulandı ve yeni model eğitilmedi.
- `v7-staging-spatial-ui-merge-20261211-01` additive snapshot'ı yalnız yerel staging'de aktif. Önceki release korundu; aktivasyon, invalid/duplicate reddi, rollback ve staging'e dönüş test edildi.
- Canlı API/React 49-sahne panelini gösteriyor; Playwright 12/12 geçti. API üç ilde 6.400 Antalya, 6.400 Erzurum, 6.800 İstanbul hücre kaydı ve 20 skor satırı/il sunuyor.
- 9.690 satır tüm üç-il deneyinin tek ortak cohort'udur; il başına sayı değildir. 2.848 benzersiz held-out anahtarla ayrı tutuldu. Önceden kullanılan 2024–25 test dönemi yeni kör test sayılmaz.
- Airflow `admin` parolası gizli girişle yenilendi; Airflow yeniden başlatıldı ve sağlık kontrolleri geçti. Önceki manuel güncelleme DAG'i 5/5 başarılı; zamanlama hâlâ manuel.
- Nihai test tekrarı: Python 87 unittest + 2 pytest biçimli fonksiyon geçti, 1 platform testi atlandı; .NET 8/8; React build başarılı.
- MODIS adayı hâlâ hazırlanmış ve aktif değil; tahminleri eski/doğrulanmamış. Yeni GEE işi yapılmadı, EECU ölçülmedi; üretim, HTTPS yayını ve GitHub push yapılmadı.
- İlk additive manifestte 9.690'ın il başına olduğu izlenimi veren bir alan etiketi fark edildi; orijinal manifest korundu ve düzeltilmiş anlam hash'li açıklama dosyasına kaydedildi.

Güncel raporlar: `FINAL_BITIRME_PROJESI_RAPORU.md` §13 ve `FINAL_GEREKSINIM_MATRISI.md` son eki. Test, aktivasyon ve provenance kanıtları `work/airflow-live-evidence-20261211/` içindedir.

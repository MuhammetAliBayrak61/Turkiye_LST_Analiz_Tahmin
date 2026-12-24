# Türkiye Yüzey Sıcaklığı Atlası — V11.6

81 ilde MODIS il ortalamalarıyla dönem tahmini. Antalya, Erzurum ve İstanbul'da Landsat ile 300 m mekânsal model karşılaştırması. **Gösterilen değer yüzey sıcaklığıdır (LST), hava sıcaklığı değildir.**

## Hızlı başlangıç

- **Kurulumsuz:** [`Atlas_Guncel_V11.html`](Atlas_Guncel_V11.html) dosyasını tarayıcıda aç. Diğer Atlas dosyaları arşivdir.
- **Canlı uygulama:** Docker Desktop açıkken PowerShell'de `./deploy/start-v11-staging.ps1` çalıştır. Atlas `http://127.0.0.1:5281/`, Airflow `http://127.0.0.1:8089/` adresinde açılır. Ayrıntı: [kurulum](KURULUM_VE_CALISTIRMA.md).
- **Python ortamı ve testler:** Python 3.12 ile `./setup.ps1`.

## Durum (23 Aralık 2026)

| Konu | Durum |
|---|---|
| Veri | 31.026 il-dönem, son MODIS dönemi 25 Kasım 2026. Terra yeni veri toplamıyor |
| Dönem tahmini | LSTM, XGBoost ve Seasonal Naive, 8–32 gün |
| Mekânsal deney | A/B/C/D grupları 49 gerçek sahneyle tamamlandı |
| Günlük tahmin | 27 Aralık 2026'dan itibaren yeni değer üretmez. 21 Aralık hesabı çevrimdışı Atlas'ta "Son hesaplamayı aç" düğmesinde |
| Yayın | Yalnızca yerel. İnternete açılmadı |

Başlıca sınırlar: kışın 5–7 °C fazla tahmin, bazı illerde negatif mekânsal R², gerçekleşmiş ölçümle doğrulanmış ileri tahminin olmaması.

## Belgeler

| Belge | İçerik |
|---|---|
| [Nihai rapor](docs/NIHAI_PROJE_RAPORU.md) | 25 sorunun yanıtı ve kalan işler |
| [Sunum metni](docs/SUNUM.md) | 10 slayt ve konuşmacı notları |
| [Model doğrulama](docs/MODEL_DOGRULAMA.md) | Bütün model sonuçları |
| [Veri kalitesi](docs/VERI_KALITESI.md) | MODIS, Landsat ve çevresel veriler |
| [Test sonuçları](docs/TEST_SONUCLARI.md) | Komutlar ve sonuçlar |
| [Güvenlik](docs/GUVENLIK_DENETIMI.md) | Taramalar ve kalan riskler |
| [İlk denetim](docs/PROJE_ILK_DENETIM.md), [düzeltme günlüğü](docs/DUZELTME_GUNLUGU.md) | Başlangıç durumu ve değişiklikler |
| [V11 bilimsel sonuçları](V11_BILIMSEL_SONUCLAR.md), [günlük tahmin](V11_6_OTOMATIK_TAHMIN.md) | Sürüm ayrıntıları |
| [Veri sözlüğü](docs/VERI_SOZLUGU.md), [mimari](docs/MIMARI_VE_KAYNAKLAR.md) | Alanlar, lisanslar ve kaynakça |

Önceki raporlar kendi tarihlerine aittir. Eski README `docs/archive/README_2026-12-13.md` dosyasında.

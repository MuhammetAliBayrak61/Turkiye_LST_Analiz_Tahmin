# Sunum metni ve konuşmacı notları

10 slaytın metnidir, PowerPoint dosyası değildir. Durum: V11.6, 23 Aralık 2026. Sayıların kaynağı [model doğrulama](MODEL_DOGRULAMA.md) ve [veri kalitesi](VERI_KALITESI.md) raporlarıdır.

## Slayt 1 · Türkiye Yüzey Sıcaklığı Atlası

- 81 ilde sekiz günlük dönem tahmini
- Üç pilot ilde 300 m mekânsal model karşılaştırması
- MODIS, Landsat, Sentinel-2, SRTM, Dynamic World, ERA5-Land

Konuşmacı notu: Yüzey sıcaklığı hava sıcaklığı değildir. Bunu ilk cümlede söyle.

## Slayt 2 · Veri

- 31.026 il-dönem, 30.423 geçerli ölçüm, 2018–25 Kasım 2026
- 2025'te 46 dönemin 18'i arşivde yok
- Landsat: 49 yaz sahnesi, 19.600 hücre

Konuşmacı notu: Eksik ölçümler doldurulmadı. NASA'ya göre Terra 1 Aralık 2026'da veri toplamayı bıraktı, bu yüzden yeni dönem beklemiyoruz.

## Slayt 3 · Yöntem

- Zamansal: LSTM, XGBoost, karşılaştırma için Seasonal Naive
- Eğitim 2018–2022, test 2024–2026
- Mekânsal: test ili ve test yılları eğitimde yok

Konuşmacı notu: Model seçimi doğrulama verisiyle yapıldı, test sonucuna göre seçilmedi.

## Slayt 4 · Dönem tahmini sonuçları

| RMSE (°C) | LSTM | XGBoost | Seasonal Naive |
|---|---:|---:|---:|
| 2024–25 (n=21.940) | 4,23 | 4,63 | 4,85 |
| 2026 (n=7.476) | 6,17 | 5,34 | 6,22 |

Konuşmacı notu: 2024–25'te LSTM, 2026'da XGBoost daha iyi. Tek bir "en iyi model" yok. 2026 sonuçları geriye dönük testtir.

## Slayt 5 · Kış hatası

- 2026 kışında ortalama fazla tahmin: LSTM 6,9 °C, XGBoost 5,4 °C
- Kış R²: LSTM −0,40, XGBoost −0,27
- Yaz RMSE yaklaşık 3 °C

Konuşmacı notu: Bu zayıflığı jüri sormadan söyle. Nedeni henüz kanıtlanmadı.

## Slayt 6 · Mekânsal deney (XGBoost, R²)

| İl | A | B | C | D |
|---|---:|---:|---:|---:|
| Antalya | −1,33 | −0,86 | −0,55 | −0,28 |
| Erzurum | −0,88 | −0,26 | −0,07 | 0,02 |
| İstanbul | 0,67 | −0,90 | 0,25 | 0,36 |

Konuşmacı notu: A bitki ve yapılaşma indisleri, B rakım ve eğim, C arazi örtüsü, D meteoroloji ekler. Antalya ve Erzurum'da değişken ekledikçe sonuç iyileşti, İstanbul'da en iyi sonuç A'da kaldı.

## Slayt 7 · R² neden negatif?

- Negatif R²: test ortalamasını sabit tahmin etmek modelden iyi
- İstanbul'da ortanca rakım 95 m, eğitim illerinde 1.669 m
- Rakım eklenince İstanbul'da fazla tahmin 4,1 °C'ye çıktı (önceki A/B deneyi, n=1.430)

Konuşmacı notu: En olası açıklama, rakım ilişkisinin başka ile taşınmaması. "Kanıtladık" deme.

## Slayt 8 · Yazılım

- ASP.NET Core API, React arayüzü, PostGIS, Airflow, Docker
- 109 Python, 10 .NET ve 17 tarayıcı testi, hepsi geçti
- Spark ve Pandas aynı sonucu verdi. 2.666.362 pikselde Pandas 2,9 sn, Spark 4,7 sn

Konuşmacı notu: Bu makinede Pandas daha hızlı. Spark'ın birden çok makinedeki avantajı ölçülmedi. Canlı servisler 23 Aralık'ta test edildi.

## Slayt 9 · Canlı gösterim

1. `Atlas_Guncel_V11.html` dosyasını aç
2. İl seç, MODIS geçmişini ve harita katmanını göster
3. "Son hesaplamayı aç" düğmesine bas ve 21 Aralık hesabını göster
4. İstanbul'da A/B/C/D tablosunu göster

Konuşmacı notu: "Bu, 21 Aralık'ta yapılan son hesaplamadır" de. 27 Aralık'tan sonra canlı uygulama yeni tahmin üretmez ve bu düğmeyi göstermeyebilir, bu yüzden çevrimdışı dosyayı kullan.

## Slayt 10 · Sınırlar ve sonraki adım

- Gerçekleşmiş ölçümle doğrulanmış ileri tahmin yok
- 300 m sonuçlar yalnızca üç pilot ildeki seçilmiş alanlar için
- Terra'nın yerine Aqua veya VIIRS için ayrı kalibrasyon gerekiyor
- İkinci bir bilgisayarda kurulum denenmedi

Konuşmacı notu: Tamamlanmayan adımları tamamlanmış gibi sunma.

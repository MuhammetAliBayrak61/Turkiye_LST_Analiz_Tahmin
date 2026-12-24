# V9 gereksinim ve kanıt matrisi

| Gereksinim | Durum | Kanıt / kapsam sınırı |
|---|---|---|
| Önceki A/B/C/D verisini, 49 sahneyi, 19.600 hücreyi, 9.690 ortak cohort'u ve 48 model dosyasını koru | Tamamlandı | Dondurulmuş paket SHA'ları değişmedi; eski model dizininde 48 artefakt; cohort 9.690 benzersiz satır |
| A/B/C/D özellik ve model akışını denetle | Tamamlandı | `scripts/spatial_research.py`, dondurulmuş skorlar, paket manifesti ve 2024–25 split kaydı incelendi |
| C olasılık ve baskın sınıf gösterimini karşılaştır | Tamamlandı | Dokuz hücre-ortalama olasılığı ile argmax one-hot + max olasılık + entropi; `candidate-scores.csv` |
| Dynamic World dokuz sınıf semantiği ve hücre değerlerini raporla | Tamamlandı | 14.371 geçerli satır; olasılık toplamı ~1; değerler arazi alan oranı veya doğrulanmış etiket değildir |
| C'ye mevsim döngüsü özelliği ekleyip ablasyon yap | Tamamlandı | DOY sin/cos; iç CV + retrospektif test puanları kaydedildi |
| D için RH/VPD türevlerini karşılaştır | Tamamlandı | Mevcut daily-aggregate hava/çiğ noktası girdilerinden türetildi; bağımsız ölçüm sayılmıyor |
| ERA5 native çözünürlüğünü ve hücre eşleşmesini koru | Tamamlandı | ~11.1 km kaynak, 26 native `era5_cell_id`; downscaling veya 300 m iddiası yok |
| Saatlik overpass, radyasyon, toprak nemi, rüzgâr, yağışı sınamak | Bekliyor | Mevcut V9 CSV'de bu bant/zaman yok; yeni veri hazırlama ve onay gerekiyor |
| Antalya/Erzurum/İstanbul domain shift'i ve SRTM etkisini değerlendir | Tamamlandı | `domain-shift.csv`; Antalya hedef LST +1.52 SD, Erzurum dew 44.7% train range dışı, İstanbul yükseklik 100% train range dışı |
| Spatial CV ve test ayrımını koru | Tamamlandı, sınırlı | Inner GroupKFold bağlı saha/native ERA hücresi bloklarında; dış split city + 2024–25; test önceden görülmüş, kör değil |
| Yeni model/özellik puanlarını A/B/C/D ile kıyasla | Tamamlandı, retrospektif | 42 aday model; test n toplamı 2.848 anahtar; yeni bağımsız doğrulama değildir |
| C/D adayı aktif modele al | Yapılmadı | Tutarsız/şehir bağımlı sonuçlar ve yeni kör test yokluğu nedeniyle model aktivasyonu kapalı |
| Yeni eğitim şehirleri/dönemleri ekle | Bekliyor | GEE sorgusu, yeni veri indirme veya büyük iş başlatılmadı |
| V9 C/D araştırma sonuçlarını offline Atlas'ta ayrı göster | Tamamlandı | V9 paneli aktif/araştırma ayrımını gösterir; 2024–25 retrospektif uyarısı bulunur |
| Tek HTML'e gömülen offline Atlas oluştur | Tamamlandı | 81 il, 25.11.2026 MODIS aday snapshot, geçmiş/tahmin, mevsimler ve A/B/C/D + V9 paneli; TypeScript ve Vite build başarılı |
| HTML'yi tarayıcıda offline çalıştır | Tamamlandı | Windows Chrome 158 `file://` + ağ/DNS kısıtıyla React içeriğini açtı; 81 il, A/B/C/D, V9, MODIS, tek piksel, tahmin, dört mevsim ve model karşılaştırması doğrulandı; kanıt `deliveries/v9-20261213/offline-browser-smoke.json` |
| Güncel canlı staging verisi ve başlatma adreslerini belirt | Tamamlandı | Staging 5277/8087 ayakta; aktif API son tarihi 27.12.2025, yeni 25.11.2026 snapshot adaydır |
| ZIP'i gizli bilgiler olmadan hazırla ve bütünlüğünü doğrula | Tamamlandı | `Turkiye-LST-v9-Projesi.zip`: 1.097 dosya; ZIP CRC ve aktarım SHA doğrulandı; gizli anahtar/secret, `.env`, Docker secret ve cache dizinleri yok; SHA final yanıtta verilir |

Detaylı bilimsel sonuçlar ve kalan iş protokolü [V9 raporundadır](V9_SPATIAL_C_D_2026_12_13.md).

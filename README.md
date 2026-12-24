<div align="center">

# 🛰️ Türkiye Yüzey Sıcaklığı Atlası

**Uydu verileriyle 81 ilin arazi yüzey sıcaklığı analizi ve 8–32 günlük tahmini**

[![Testler](https://github.com/MuhammetAliBayrak61/Turkiye_LST_Analiz_Tahmin/actions/workflows/test.yml/badge.svg)](https://github.com/MuhammetAliBayrak61/Turkiye_LST_Analiz_Tahmin/actions/workflows/test.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![.NET](https://img.shields.io/badge/ASP.NET_Core-10-512BD4?logo=dotnet&logoColor=white)
![React](https://img.shields.io/badge/React-19-087EA4?logo=react&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostGIS-3.5-336791?logo=postgresql&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-3.4-017CEE?logo=apacheairflow&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

<img src="docs/images/harita.png" alt="81 il için LSTM yüzey sıcaklığı tahmin haritası" width="760">

*24 Aralık 2026'da hesaplanan, 1–8 Ocak 2027 dönemine ait deneysel LSTM tahmini*

</div>

## Proje hakkında

Bu bitirme projesi, MODIS ve Landsat uydu verileriyle Türkiye'nin **arazi yüzey sıcaklığını (LST)** inceler, tahmin eder ve web haritasında gösterir. Yüzey sıcaklığı, hava durumunda verilen hava sıcaklığından farklıdır.

- **81 il için dönem tahmini:** LSTM ve XGBoost, 8, 16, 24 ve 32 gün sonrası için çalışır. Seasonal Naive karşılaştırma modelidir.
- **300 m mekânsal deney:** Antalya, Erzurum ve İstanbul'daki pilot alanlarda dört değişken grubu karşılaştırılır.
- **Web uygulaması:** Harita, il geçmişi, tahminler, model hataları ve CSV indirme.
- **Otomatik günlük hesaplama:** Airflow, girdi veya tarih değişince tahminleri yeniler.
- **Kurulumsuz sürüm:** Bütün atlas tek bir HTML dosyasında da açılır.

## Hızlı başlangıç

### Kurulum yapmadan

[`Atlas_Guncel_V11.html`](Atlas_Guncel_V11.html) dosyasını indir ve tarayıcıda aç.

### Canlı uygulama

Windows ve Docker Desktop gerekir. İlk kurulum internetten paket indirir.

```powershell
git clone https://github.com/MuhammetAliBayrak61/Turkiye_LST_Analiz_Tahmin.git
cd Turkiye_LST_Analiz_Tahmin
.\deploy\start-v11-staging.ps1
```

| Servis | Adres |
|---|---|
| Atlas | `http://127.0.0.1:5281/` |
| Airflow | `http://127.0.0.1:8089/` |

Ayrıntılar [kurulum belgesinde](KURULUM_VE_CALISTIRMA.md).

### Python ortamı ve testler

Python 3.12 ile:

```powershell
.\setup.ps1
```

## Sonuçlar

### Dönem tahmini

Modeller 2018–2022 verisiyle eğitildi. Tablodaki satırlarda üç model aynı hedeflerle karşılaştırılır. Düşük RMSE daha iyidir.

| Test dönemi | Hedef sayısı | LSTM | XGBoost | Seasonal Naive |
|---|---:|---:|---:|---:|
| 2024–2025, RMSE | 21.940 | **4,23 °C** | 4,63 °C | 4,85 °C |
| 2024–2025, R² | 21.940 | **0,89** | 0,87 | 0,85 |
| 2026, RMSE | 7.476 | 6,17 °C | **5,34 °C** | 6,22 °C |
| 2026, R² | 7.476 | 0,69 | **0,77** | 0,69 |

2024–2025'te LSTM, 2026'da XGBoost daha iyi sonuç verdi. 2026 sonuçları geriye dönük testtir.

<div align="center">
<img src="docs/images/il-tahmini.png" alt="Antalya için dört hedef döneminin tahmin kartları" width="760">
</div>

### 300 m mekânsal deney

Test edilen il ve 2024–2025 yılları eğitimde kullanılmadı. Tabloda XGBoost için R² değerleri var. Negatif R², modelin test ortalamasını sabit tahmin etmekten daha kötü olduğunu gösterir.

| Değişkenler | Antalya | Erzurum | İstanbul |
|---|---:|---:|---:|
| **A:** NDVI, NDBI | −1,33 | −0,88 | **0,67** |
| **B:** A + rakım, eğim | −0,86 | −0,26 | −0,90 |
| **C:** B + arazi örtüsü | −0,55 | −0,07 | 0,25 |
| **D:** C + hava sıcaklığı, çiy noktası | **−0,28** | **0,02** | 0,36 |

<div align="center">
<img src="docs/images/mekansal-deney.png" alt="Antalya'da Landsat gözlemi, model tahmini ve aradaki fark" width="760">
</div>

Bütün sonuçlar [model doğrulama raporunda](docs/MODEL_DOGRULAMA.md).

## Nasıl çalışıyor?

```mermaid
flowchart LR
    M["MODIS<br>81 il, 8 günlük"] --> Q["Kalite denetimi"]
    Q --> T["LSTM ve XGBoost"]
    L["Landsat, Sentinel-2, SRTM,<br>Dynamic World, ERA5-Land"] --> S["300 m mekânsal modeller"]
    T --> P[("PostGIS")]
    S --> P
    P --> A["ASP.NET Core API"]
    A --> W["React atlası"]
    F["Airflow"] -. "zamanlar" .-> T
```

| Klasör | İçerik |
|---|---|
| [`scripts/`](scripts) | Veri işleme, modeller, tahmin ve yayınlama |
| [`api/`](api), [`api.Tests/`](api.Tests) | ASP.NET Core API ve testleri |
| [`web/`](web) | React arayüzü ve tarayıcı testleri |
| [`airflow/`](airflow) | Zamanlanmış iş akışları |
| [`deploy/`](deploy), [`sql/`](sql) | Docker Compose, başlatma betikleri ve veritabanı şeması |
| [`data/`](data), [`models/`](models), [`results/`](results) | Veriler, eğitilmiş modeller ve deney kayıtları |
| [`docs/`](docs) | Raporlar |

## Veri

| Kaynak | Kullanım |
|---|---|
| MODIS Terra MOD11A2 | 81 ilin sekiz günlük yüzey sıcaklığı: 31.026 il-dönem, 30.423 geçerli ölçüm, 2018 – 25 Kasım 2026 |
| Landsat | 49 yaz sahnesi, 19.600 hücre |
| Sentinel-2 | Bitki ve yapılaşma indisleri (NDVI, NDBI) |
| SRTM | Rakım ve eğim |
| Dynamic World | Arazi örtüsü |
| ERA5-Land | Hava sıcaklığı ve çiy noktası |

Eksik ölçümler arşivde boş bırakılır. Modeller en fazla üç dönem boyunca son değeri, eksik olduğunu belirterek kullanır. Ayrıntılar [veri kalitesi raporunda](docs/VERI_KALITESI.md).

## Bilinen sınırlar

- **Kış hatası:** 2026 kışında LSTM ortalama 6,9 °C, XGBoost 5,4 °C fazla tahmin etti.
- **Yeni veri yok:** Terra 1 Aralık 2026'da veri toplamayı bıraktı. Günlük hesaplama 27 Aralık 2026'dan itibaren yeni tahmin üretmez. Son hesaplama HTML dosyasında açılabilir.
- **İleri tahminler doğrulanmadı:** Hedef tarihinden önce üretilen hiçbir tahmin henüz gerçek ölçümle karşılaştırılamadı.
- **2025 boşluğu:** 4 Temmuz – 17 Kasım 2025 arasındaki 18 dönem arşivde yok.
- **300 m sonuçlar yereldir:** Yalnızca üç ildeki seçilmiş alanlar ve yaz sahneleri için geçerlidir.

## Belgeler

| Belge | İçerik |
|---|---|
| [Nihai rapor](docs/NIHAI_PROJE_RAPORU.md) | Projenin genel değerlendirmesi ve kalan işler |
| [Model doğrulama](docs/MODEL_DOGRULAMA.md) | Bütün model sonuçları |
| [Veri kalitesi](docs/VERI_KALITESI.md), [veri sözlüğü](docs/VERI_SOZLUGU.md) | Veri kapsamı ve alanlar |
| [Mimari ve kaynaklar](docs/MIMARI_VE_KAYNAKLAR.md) | Tasarım, lisanslar ve kaynakça |
| [Test sonuçları](docs/TEST_SONUCLARI.md), [güvenlik](docs/GUVENLIK_DENETIMI.md) | Denetimler ve kalan riskler |
| [Sunum metni](docs/SUNUM.md) | 10 slayt ve konuşmacı notları |
| [Günlük tahmin](V11_6_OTOMATIK_TAHMIN.md) | Otomatik hesaplamanın kuralları |

Önceki sürümlerin raporları `docs/archive` klasöründe ve kendi tarihlerine aittir.

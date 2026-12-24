"""Render scientific summary and capture lineage of the executed V11 studies."""
import json
from pathlib import Path
import pandas as pd
from registry import sha256

def table(d,cols):
    lines=["| "+" | ".join(cols)+" |","|"+"---|"*len(cols)]
    for row in d[cols].itertuples(index=False,name=None):
        lines.append("| "+" | ".join(f"{x:.3f}" if isinstance(x,float) else str(x) for x in row)+" |")
    return "\n".join(lines)

def main():
    root=Path('results/v11')
    s=pd.read_csv(root/'spatial/all-frozen-scores.csv')
    q=pd.read_csv(root/'by-city-season-horizon.csv')
    pooled=[]
    for model,g in q[q.season.eq("Tümü")].groupby("model"):
        worst=g[g.n>=20].nlargest(1,'rmse').iloc[0]
        pooled.append(dict(model=model,n=g.n.sum(),coverage=g.covered.sum()/g.n.sum(),highest=worst.city,days=8*worst.h,rmse=worst.rmse))
    bench=pd.read_csv(root/'benchmark/measurements.csv').groupby(['engine','rows']).agg(median_s=('seconds','median'),peak_MiB=('peak_process_tree_bytes',lambda x:x.max()/2**20)).reset_index()
    report="""# V11 bilimsel sonuçları · 17 Aralık 2026

## Uydu kaynağının sürekliliği

Terra MODIS 1 Aralık 2026 yaklaşık 15.50 UTC'de güvenli moda geçti. NASA CMR'deki son Türkiye kompoziti 25 Kasım başlangıçlı, nominal bitişi 2 Aralık. Bir granülün katalog güncellemesi 7 Aralık 14.40 UTC. Güncelleme zamanı ilk erişilebilirlik zamanını kesinleştirmez. Altı Türkiye karosu STAC'ta mevcut. Earth Engine'de en son MOD11A2 başlangıcı da 25 Kasım. Son dönemde bir ilin maskeli olması, sonraki kompozitin katalogda bulunmamasından ayrı bir durum. [NASA MODIS son durum](https://mcst.gsfc.nasa.gov/news/terra-modis-end-science)

Aqua MYD11A2 aynı nominal sekiz günlük düzeni kullanıyor. CMR ve Earth Engine'de 3 Aralık dönemi var. Ürünlerin yerel geçiş saatleri ve açık gökyüzü örneklemleri farklı. İlk dört tarih ve üç pilot noktanın hiçbirinde iki sensör aynı anda en sıkı kalite ölçütünü geçmedi. Açıklayıcı genişletmede 2025 yılının 46 dönemine aynı kural uygulandı. Antalya'da eşleşen altı nokta-dönem vardı. Aqua eksi Terra ortalama farkı ilkbaharda +4,77 °C (n=3), sonbaharda +6,02 °C (n=1), kışın +7,54 °C (n=2). Erzurum ve İstanbul'da geçerli çift yoktu. Bunlar il ortalaması değildir. Araştırılan bir başka kaynak Suomi NPP VIIRS VNP21A2 gündüz/gece 1 km sekiz günlük LST ürünüdür. Algoritması, gözlem saati ve QA alanları ayrı doğrulama ister. Hiçbir alternatif sensör etkinleştirilmedi. [Aqua ürün tanımı](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MYD11A2) · [NASA VIIRS ürün kataloğu](https://www.earthdata.nasa.gov/data/catalog/lpcloud-vnp21a2-002)

## Bağımsız mekânsal test

Eski 49 sahnenin veri ve model kayıtları korundu. Yeni üç Landsat kimliğinin eğitim arşivinde bulunmadığı kontrol edildi. Şehir başına 16 hücre önceden belirlendi. Antalya'da 3, Erzurum'da 0, İstanbul'da 1 hücre termal kalite eşiğini geçemedi. Bu alt örneklemde optik eşikten elenen hücre yoktu. Tüm 400 hücrelik gridlerin ayrı sayımları spatial/qa-loss.csv içinde. Bulut, gölge, doygunluk ve dolgu için birleşik kalite denetiminin her kaybını yalnız buluta bağlamak mümkün değil.

V10 Erzurum ekim sahnesindeki termal ve optik kayıp, temmuz sahnesinde tekrarlanmadı. V10 Antalya n=12 ve V11 Antalya n=13 iki ayrı sahne ve mevsim örneğidir. Bir sahnedeki komşu hücreler bağımsız iklim tekrarları oluşturmaz. Tüm aileler aynı tam-vaka hücrelerinde karşılaştırıldı.

"""+table(s[s.model.isin(["RandomForest","XGBoost","Ridge"])],["city","model","group","n","mae","rmse","bias","r2"])+"""

Negatif R² hedef varyansı küçükken kare hatanın bu varyansı aşmasından doğar. Her sahne ve model için MSE, hedef varyansı, bias² ve artık varyansı spatial/r2-decomposition.csv içinde. İstanbul D XGBoost'ta pozitif yanlılık +9,72 °C. Yerel ortalama farkları feature-shift.csv, Spearman korelasyonları şehir bazlı correlations.csv ve eğitimden kazanılmış ağaç önemleri importance.csv dosyalarında. İlişkiler nedensellik kanıtı değildir. Geçişe en yakın saatlik ERA5-Land değerleri overpass-hourly.json içinde. Donmuş D modelinin günlük girdisi değişmedi. Yaklaşık 11 km doğal kaynak pikselleri, 300 m hücrelere bağımsız meteorolojik ölçüm sağlamaz.

## Zamansal test ve belirsizlik

Manuel taramada 2021 sonuna kadar 57.454 eğitim hedefi, 2022'de 11.053 doğrulama hedefi kullanıldı. Derinlik 2 XGBoost ve 24 birimli LSTM aile içi doğrulamada düşük RMSE verdi. Dört sonuç selection.csv içinde. Mevsimsel sinüs/kosinüs, gecikme, 8/16/24 dönem ortalamaları ve gözlem sayıları V10 karşılaştırmasında korunuyor. Araştırma sonuçları etkin kayıt defterine yazılmadı.

Dondurulmuş modeller 2022 sonuna kadar eğitildi. 2024–25 mutlak artıklarının sonlu örneklem düzeltmeli %90 kantili il, model ve ufka göre hesaplandı. Testin ilk girdi dönemi 1 Ocak 2026. Eşlenmiş 6.744 hedef anahtarı, 81 il ve dört ufuk kullanıldı. Şehir-mevsim-ufuk satırları n=0 dahil by-city-season-horizon.csv dosyasında. n<20 dilimleri düşük destekli olarak işaretlendi. Aşağıdaki en yüksek RMSE, en az 20 test örneği bulunan il-ufuk çiftleri arasındadır.

"""+table(pd.DataFrame(pooled),["model","n","coverage","highest","days","rmse"])+"""

LSTM'nin gerçekleşen kapsamı %90 hedefinin altında. Yerel tahmin kartı örnek sayısı ve gözlenen kapsamı gösterir. Zamansal ve mekânsal bağımlılık nedeniyle %90 bireysel garanti verilemez. Öngörü tarihi kompozit başlangıcı, veri kullanımı için en erken sınır kompozitin bitişi ve sağlayıcı gecikmesidir. Tarihsel indirme zamanlarının tamamı kayıtlı olmadığı için bu testler retrospektiftir. 1.296 kayıtlı tahminin 322'si hedeften önce üretildi. Bunların hiçbiri gerçek Terra hedefiyle eşleşmedi. Gözlemle eşleşen 556 geç üretilmiş tahmin ileri tahmin metriğinden çıkarıldı. Prospektif MAE, RMSE, R² ve bias hesaplanabilir örnek sayısı sıfırdır.

## İşlem motoru

Gerçek piksel CSV'sinde şehir-tarih ortalamaları her iki motorla üç ölçekte üç kez üretildi. Sonuç eşitliği benchmark kodunda kontrol edildi. Yerel makinede tüm boyutlarda pandas daha hızlıydı. Spark'ın çok makineye dağılabilen ve tek makine belleğini aşan işler için avantajı bu deneyde ölçülmedi.

"""+table(bench,["engine","rows","median_s","peak_MiB"])+"\n"
    Path("V11_BILIMSEL_SONUCLAR.md").write_text(report,encoding="utf8")
    files=[*Path("scripts").glob("v11*.py"),*root.rglob("*.csv"),*root.rglob("*.json"),*Path("models").glob("*"),Path("results/v10/province-source.csv"),Path("results/v10/snapshot.json"),Path("requirements.txt"),Path("requirements-v10-manual.txt"),Path("scripts/benchmark_repeated.py"),Path("scripts/evaluate_temporal.py"),Path("scripts/spatial_data.py"),Path("scripts/enrich_summer.py")]
    (root/"lineage.json").write_text(json.dumps({p.as_posix():sha256(p) for p in files if p.is_file() and p.name!="lineage.json"},ensure_ascii=False,indent=2),encoding="utf8")
if __name__=="__main__":
    main()

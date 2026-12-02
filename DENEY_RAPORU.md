# Deney raporu — 30 Kasım 2026

Güncel bilimsel bulgular, örneklem ayrımları, başarısız sonuçlar ve kabul sınırları [denetim raporunda](docs/AUDIT_2026_11_30.md). Önceki rapor [arşivde](docs/archive/DENEY_RAPORU_2026_11_24.md) değişmeden saklanır. Eski tabloların dönemlerini güncel sonuçlarla karıştırma.

- [2026 kapsamı ve RMSE](results/audit-2026-11-29/figures/temporal-cohorts.pdf)
- [Soğuk illerde kış yanlılığı](results/audit-2026-11-29/figures/winter-bias.pdf)
- [Mekânsal B ve basit referans](results/audit-2026-11-29/figures/spatial-baselines.pdf)
- Ham değerlendirme: `results/audit-2026-11-29/temporal-2026-11-17/`.
- Donmuş A/B modellerinin doğrulanması: `results/audit-2026-11-29/spatial/` ve `datasets/`.

Bu tur model eğitilmedi. GEE C/D sonucu yok. Daha düşük RMSE olan XGBoost açıkça raporlanır; LSTM'nin kış yanlılığı düzelmiş sayılmaz. Kaynak ve yöntem: [mimari/kaynaklar](docs/MIMARI_VE_KAYNAKLAR.md), [veri sözlüğü](docs/VERI_SOZLUGU.md).

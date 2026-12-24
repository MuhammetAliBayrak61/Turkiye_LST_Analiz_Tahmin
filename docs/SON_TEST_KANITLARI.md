> **Tarihsel belge.** Güncel durum için [nihai rapora](NIHAI_PROJE_RAPORU.md) bakın (23 Aralık 2026). C/D deneyleri tamamlandı.

# Türkiye LST — Son Test Kanıtları

**Tarih:** 6 Aralık 2026. Son temiz tekrar ve önceki canlı koşular ayrıdır.

## Temiz kopya son tekrarları

| Test | Sonuç | Kanıt |
|---|---|---|
| Python unittest discovery | 70; 69 geçti, 1 Linux/WSL testi Windows'ta atlandı | results/verification/clean-install-20261206/clean-python-tests-final2.log; SHA-256 DFEAA333B34521EBF1D7A12CF5DE4A215EE9F5090C3B989247CE7A0D240C320A |
| Environment check | Geçti | python-envcheck-final.log; SHA-256 0CBEF2978F709F2D027C49D1C8B0CDFBAECC5ABD9F61067D42A5FAC7C78821D2 |
| Ruff E9/F63/F7/F82 | Geçti | ruff-final2.log; SHA-256 A4443AFDCFB6D7363ADB285762515CCF7CF50473B1A05C20C1A50F6BED4D26B0 |
| .NET tests | 8/8 | dotnet-tests-final2.log; SHA-256 30F984FC7E2B44F5C6932792E155E22B7FACAB23AE17DD816066738A235FCEF2 |
| npm ci + tsc/Vite | Production build geçti | npm-build-final2.log; SHA-256 7B80BEF52BDE03C41853DF2D18303052C51313861DF6438808F5C6EE2CA36D79 |
| npm audit | 0 açık | npm-audit-final.log; SHA-256 4B02D4A3C23D969C46BD2041360F80BFCB1FE760D9DB864009ACDD710F9DE601 |
| pip-audit | pip 26.2 sonrası main ve Airflow venv'de bilinen açık yok | pip-audit-full-env-final.json; airflow-pip-audit-final2.json |
| .NET paket denetimi | Mevcut NuGet kaynaklarında bilinen açık paket yok | dotnet-vulnerable-final.log; SHA-256 B4A17399A92582DB3EB7A63B0B6B61F3724B9E70AF1FB734A6D2B8709EAA3EB4 |
| Offline Playwright smoke | Chromium 141; 81 il, A/B/C/D, 2 harita; 390/390 px, 0 dış istek, 0 page error | playwright-offline-smoke.json; SHA-256 2B8CE4A0FF55292307FDB9668C48C4C9797A7B014AA260B134473E90C8C1E18C |
| setup.ps1 parser | Source ve clean betikleri parse edildi; çalıştırma policy nedeniyle yapılmadı | setup-parser-final.log; SHA-256 D03A6D9FE1FFAC825C09705C22D6053CB722A3EC5FC889BA4ED2EB98C38E952A |
| Docker/WSL/portlar | Docker pipe permission denied; WSL E_ACCESSDENIED; 5432/5274/8081 dinlemiyor | environment-blockers-final.log; SHA-256 38B276D485443C2EDE8B6DACC671ED504990E6AD757311F3E65E63866C349D31 |
| Earth Engine | Temiz venv authorization istiyor; yeni sorgu/EECU yok | gee-auth-check-clean.log |

NU1900 advisory feed DNS uyarısı restore sırasında çıktı; ayrı .NET vulnerability check mevcut kaynaklarda açık bulmadı. Python skip Linux/WSL'e özgü koşuldur. Execution policy veya Zone.Identifier değiştirilmedi.

## Gerçek veri kıyasları

| Deney | Sonuç ve artefakt |
|---|---|
| PySpark 4.0.1 / Pandas | 19.600 satır, 24 aggregate; max fark 5,3290705182007514e−14 (tol. 1e−9); Pandas 0,2364/0,1875/0,1836 s; Spark start 11,3403 s, actions 6,9223/1,0832/0,7364 s; peak RSS 819.838.976 B. results/verification/pyspark4-clean-20261206/comparison.json SHA-256 4D8D41149394536F8397560B40713DE81AE795481364799BDBA4FD3706BA5C89. Veri SHA cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d. |
| Feature importance | 48 kayıtlı model, 408 betimleyici satır; bağımsız test satırı okunmadı, model seçimi/eğitimi yok. CSV SHA da938f10871ec77fcb186de0d5a45cfc81e0722105f46074544d3d914fc7af04. |
| Şehir haritaları | Antalya/Erzurum/İstanbul, 400'er gerçek test hücresi; enterpolasyon yok. PNG SHA f51adc324de9c1ba5bbc8d484f71213c2f4d57b309fa28cea40782f478759d5d. |
| Split audit | Üç held-out şehirde eğitim sızıntısı 0; train 2018–23/test 2024–25; test dönemi daha önce analiz edildi. Split SHA 3b6470a620235bc725e7af99292bd663664b3e5ac8573506bddc7ab59acb854f. |

## Önceki live izole testler — son clean retry değildir

- Compose/PostgreSQL 17.5/PostGIS 3.5.2/API: migration, spatial/GiST/ST_Covers, 81 il/19.600 hücre, API 13 contract check geçti.
- Airflow scheduler candidate 5/5; no-change skip ve retry/failure geçti. Kanıt: work/airflow-live-evidence-20261206/; DAG paused, yayın yok.
- Live API/browser Playwright 10/10. Kanıt: work/playwright-report-final2-20261206.json.
- Son clean koşuda Docker erişilemediği için canlı servis testleri tekrarlanamadı.

Log hash envanteri results/verification/clean-install-20261206/evidence-sha256-final2.csv içindedir.

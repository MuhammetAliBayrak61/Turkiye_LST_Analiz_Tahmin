"""Snapshot ve API için bölgesel gözlemler, uygun tahminler ve güncel deneyler."""
import json
from pathlib import Path
import pandas as pd
def rows(df):return json.loads(df.to_json(orient="records",double_precision=15,force_ascii=False))
def add(regions,latest_dir=Path("results"),province_data=Path("data/province-modis.csv"),evaluation=None):
    for mode in ["uni","multi","common","province"]:
        path=Path(latest_dir)/f"latest-{mode}.csv"
        if not path.exists():continue
        for city,g in pd.read_csv(path).groupby("city"):
            reg=regions.setdefault(city,{})
            reg.setdefault("runs",[]).extend(rows(g.assign(mode=mode)))
    path=Path(province_data)
    if path.exists():
        for city,g in pd.read_csv(path).sort_values("date").groupby("city"):
            reg=regions.setdefault(city,{})
            reg["provinceHistory"]=rows(g[["date","lst","valid_fraction","valid_pixels","total_pixels","complete_tiles"]])
    path=Path("results/temporal-province.json")
    if path.exists():
        for row in json.loads(path.read_text(encoding="utf8")):
            regions.setdefault(row["city"],{}).setdefault("provinceScores",[]).append(row)
    for path in [Path("results/summer-trial/scores.csv"),Path("results/revision/spatial-blocked/scores.csv"),Path("results/gee-trial/scores.csv")]:
        if path.exists():
            for city,g in pd.read_csv(path).groupby("city"):
                regions.setdefault(city,{})["summerScores"]=rows(g)
    if evaluation is not None:
        from registry import sha256,verify
        evaluation=Path(evaluation)
        experiment=json.loads((evaluation/'experiment.json').read_text())
        if experiment['data_sha256']!=sha256(province_data):raise ValueError('Evaluation and snapshot observation versions differ')
        for model in experiment['models']:
            if model['model_version']!=verify('province',model['model'])['version']:raise ValueError('Evaluation model version differs')
        scores=pd.read_csv(evaluation/'error-slices.csv')
        scores=scores[scores.dimension.isin(['city|h|model','city|season|h|model'])]
        for city,g in scores.groupby('city'):
            regions.setdefault(city,{})['recentEvaluation']=dict(scores=rows(g),
                data_version=experiment['data_sha256'],created_at=experiment['created_at'],
                last_observed=experiment['last_observed'],cohorts=experiment['cohorts'],
                models=experiment['models'],report_sha256=sha256(evaluation/'error-slices.csv'))

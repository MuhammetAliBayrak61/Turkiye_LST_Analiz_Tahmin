"""Snapshot ve API için bölgesel gözlemler, uygun tahminler ve güncel deneyler."""
import json
from pathlib import Path
import pandas as pd
def rows(df):return json.loads(df.to_json(orient="records",double_precision=15,force_ascii=False))

def temporal_scores_with_bias(mode,results_root=Path("results")):
    """Attach signed bias from the exact frozen-model test rows behind each score."""
    results_root=Path(results_root)
    scores=json.loads((results_root/f"temporal-{mode}.json").read_text(encoding="utf8"))
    predictions=pd.read_csv(results_root/f"backtest-{mode}.csv")
    required={"city","h","model","actual","prediction"}
    if not required.issubset(predictions.columns):
        raise ValueError(f"{mode}: backtest bias alanları eksik")
    grouped=predictions.groupby(["city","h","model"],sort=False)
    biases={}
    for key,frame in grouped:
        if not (frame["actual"].notna() & frame["prediction"].notna()).all():
            raise ValueError(f"{mode}: test tahminlerinde eksik gerçek değer")
        biases[key]=(len(frame),float((frame["prediction"]-frame["actual"]).mean()))
    if len(scores)!=len(biases):
        raise ValueError(f"{mode}: skor ve test tahmin grupları farklı")
    for score in scores:
        key=(score["city"],score["h"],score["model"])
        sample=biases.get(key)
        if sample is None or sample[0]!=score["n"]:
            raise ValueError(f"{mode}: {key} için skor ve test örnek sayıları farklı")
        score["bias"]=sample[1]
    return scores

def add_spatial_experiment(regions,results_root=Path("results")):
    from spatial_release import load_current_spatial_experiment
    spatial=load_current_spatial_experiment(results_root)
    if spatial is None:return {}
    for city,experiment in spatial.items():
        regions.setdefault(city,{})["spatialExperiments"]=[experiment]
    return spatial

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
        for row in temporal_scores_with_bias("province",Path("results")):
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
    add_spatial_experiment(regions,Path("results"))

"""Verify existing scientific artifacts without fitting any model or replacing data."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from registry import sha256, verify
from provenance import atomic_json, now, new_directory
from data_quality import report
from spatial_train import metrics
from research_diagnostics import spatial


def audit(out, candidate):
    with new_directory(out) as out:
        atomic_json(out/'temporal-models.json',{f'{mode}-{model}':verify(mode,model) for mode in ['uni','common','multi','province'] for model in ['LSTM','XGBoost']})
        catalog=[]
        for path,mode in [('data/modis.csv','uni'),('data/modis-multi.csv','multi'),('data/province-modis.csv','province'),(str(candidate),'province')]:
            r=report(path,mode);atomic_json(out/(Path(path).stem+'-quality.json'),r)
            catalog.append({k:v for k,v in r.items() if k!='calendar_coverage'})
        base=Path('results/revision/spatial-blocked')
        exp=json.loads((base/'experiment.json').read_text())
        source=pd.read_csv('data/summer.csv').dropna(subset=['lst',*exp['groups']['B']])
        source['year']=pd.to_datetime(source.date).dt.year
        source.groupby(['city','year','site']).agg(rows=('lst','size'),dates=('date','nunique')).to_csv(out/'spatial-coverage.csv')
        stored=pd.read_csv(base/'test.csv.gz');verified=[]
        for (city,group,model),g in stored.groupby(['city','group','model']):
            train=source[(source.city!=city)&(source.year<=2023)]
            test=source[(source.city==city)&source.year.between(2024,2025)]
            joined=g.merge(test,on=['city','date','lat','lon'],validate='one_to_one',suffixes=('','_source'))
            assert len(g)==len(test)==len(joined)
            artifact=base/f'{city}-{group}-{model}.joblib'
            pred=np.full(len(joined),train.lst.mean()) if model=='Mean' else joblib.load(artifact).predict(joined[exp['groups'][group]])
            np.testing.assert_allclose(pred,joined.pred,rtol=1e-5,atol=1e-5)
            verified.append(dict(city=city,group=group,model=model,**metrics(joined.lst,pred),bias=float((pred-joined.lst).mean()),model_sha256=sha256(artifact) if artifact.exists() else None))
        pd.DataFrame(verified).to_csv(out/'spatial-verified.csv',index=False)
        split=pd.read_csv(base/'split-manifest.csv.gz')
        for _,g in split.groupby('held_out_city'):
            train=g[g.split=='train'];test=g[g.split=='test']
            assert set(train.city).isdisjoint(test.city) and train.date.max()<test.date.min()
            for _,part in g[g.split.isin(['inner_train','validation'])].groupby('fold'):
                assert set(part[part.split=='inner_train'].block).isdisjoint(part[part.split=='validation'].block)
        spatial('data/summer.csv',base/'test.csv.gz',out)
        benchmark=Path('results/revision/benchmark-real')
        for fraction in ['0.1','0.5','1.0']:
            for repeat in range(3):
                pd.testing.assert_frame_equal(pd.read_csv(benchmark/f'{fraction}-pandas.json.{repeat}.csv'),pd.read_csv(benchmark/f'{fraction}-spark.json.{repeat}.csv'),check_exact=False,atol=1e-9,rtol=1e-9)
        atomic_json(out/'manifest.json',dict(time=now(),data=catalog,spatial_experiments=len(verified),split_checks='city/year holdout and inner site groups disjoint',
            benchmark_output_pairs_verified=9,benchmark_timing_rerun=False,training_performed=False,
            files={str(p):sha256(p) for p in [*Path('data').glob('*'),*base.glob('*.joblib'),benchmark/'source.json',benchmark/'environment.json'] if p.is_file()},
            limitations=['Historical raw satellite bytes are not all preserved; existing processed-file hashes are not proof of raw provenance.',
                        'Blocked results are retrospective analysis of the same test period, not a fresh confirmation set.',
                        'Historical benchmark omitted exact Java/Spark and physical RAM/CPU information; do not infer them from this machine.']))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);a=p.parse_args();audit(a.out,a.candidate)

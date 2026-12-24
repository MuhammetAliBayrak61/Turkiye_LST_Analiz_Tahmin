"""Explain scene-level squared errors using the same complete cases as prediction."""
from pathlib import Path
import pandas as pd
import numpy as np
from joblib import load
from spatial_research import feature_groups
from registry import sha256

def main():
    out=Path("results/v11/spatial")
    base=Path("results/spatial-experiments/gee49-abcd-20261205-v1")
    archive=pd.read_csv(base/"cohort-ABCD.csv")
    rows=[];coverage=[];features=[]
    for path in sorted(out.glob("*-matched.csv")):
        df=pd.read_csv(path);city=df.city.iloc[0]
        groups=feature_groups(df.columns,require_all=True)
        full=df.dropna(subset=["lst",*groups["D"]])
        train=archive[(archive.city!=city)&(archive.year<=2023)]
        if set(df.landsat_scene)&set(archive.landsat_scene):raise ValueError("Repeated Landsat scene")
        for name,series in [("selected",df),("full_grid",pd.read_csv(next(out.glob(city+"-[0-9]*.csv"))))]:
            coverage.append(dict(city=city,sample=name,n=len(series),thermal_failed=(series.thermal_fraction<.7).sum(),optical_failed=(series.optical_fraction<.7).sum(),joint_failed=series[["ndvi","ndbi","lst"]].isna().any(axis=1).sum()))
        full[groups["D"]].corr(method="spearman").to_csv(out/f"{city}-correlations.csv")
        for field in groups["D"]:
            scale=train[field].std()
            features.append(dict(city=city,feature=field,train_mean=train[field].mean(),test_mean=full[field].mean(),standardized_shift=(full[field].mean()-train[field].mean())/scale if scale else None))
        for group,cols in groups.items():
            model=load(base/"models"/f"{city}-{group}-RandomForest.joblib")
            pd.DataFrame({"feature":cols,"impurity_importance":model.feature_importances_}).to_csv(out/f"{city}-{group}-importance.csv",index=False)
        for _,s in pd.read_csv(out/"all-frozen-scores.csv").query("city==@city").iterrows():
            var=full.lst.var(ddof=0);mse=s.rmse**2
            assert np.isclose(s.r2,1-mse/var)
            rows.append(dict(city=city,model=s.model,group=s.group,n=len(full),target_variance=var,mse=mse,bias_squared=s.bias**2,residual_variance=mse-s.bias**2,r2=s.r2))
    pd.DataFrame(rows).to_csv(out/"r2-decomposition.csv",index=False)
    pd.DataFrame(features).to_csv(out/"feature-shift.csv",index=False)
    pd.DataFrame(coverage).to_csv(out/"qa-loss.csv",index=False)
if __name__=="__main__":
    main()

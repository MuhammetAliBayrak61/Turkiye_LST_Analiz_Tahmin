"""Reconcile individual snapshot histories against archived source on the native calendar."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

def main():
    root=Path("results/v10")
    s=json.loads((root/"snapshot.json").read_text(encoding="utf8"))
    df=pd.read_csv(root/"province-source.csv",parse_dates=["date"])
    grid=pd.DatetimeIndex([pd.Timestamp(y,1,1)+pd.Timedelta(days=d) for y in range(df.date.min().year,df.date.max().year+1) for d in range(0,361,8)])
    grid=grid[(grid>=df.date.min())&(grid<=df.date.max())]
    rows=[]
    for city,g in df.groupby("city"):
        original=g.set_index("date").sort_index()
        snap=pd.DataFrame(s["regions"][city]["provinceHistory"]).set_index("date")
        snap.index=pd.to_datetime(snap.index)
        assert snap.index.is_unique and snap.index.equals(original.index) and np.allclose(snap.lst,original.lst,equal_nan=True)
        rows.append(dict(city=city,periods=len(grid),records=len(g),valid=g.lst.notna().sum(),masked=g.lst.isna().sum(),absent=len(grid.difference(g.date)),missing_dates="|".join(grid.difference(g.date).strftime("%Y-%m-%d"))))
    pd.DataFrame(rows).to_csv(root/"province-coverage.csv",index=False)
if __name__=="__main__":
    main()

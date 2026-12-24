"""Manual inference on the native MODIS calendar with explicit missing-period masks."""
from pathlib import Path
from datetime import datetime, timezone
import json
import pandas as pd
from predict import forecast
from forecast import calendar
from registry import verify, sha256

def infer(source,issued):
    digest=sha256(source)
    today=pd.Timestamp(issued).tz_convert("Europe/Istanbul").tz_localize(None).normalize()
    grid=calendar(today.year)
    start=grid.searchsorted(today,side="right")-1
    origin=grid[start]
    data=pd.read_csv(source,parse_dates=["date"])
    if data.date.max()>origin:
        raise ValueError("Future observation")
    pred=forecast(source,"province",research_origin=origin)
    versions={m:verify("province",m)["version"] for m in ("XGBoost","LSTM")}
    rows=[]
    for city,group in data.groupby("city"):
        series=group.set_index("date").lst.reindex(grid)
        last=series.last_valid_index()
        recent=int(series.iloc[start-7:start+1].count())
        for days in (8,16,24,32):
            target=today+pd.Timedelta(days=days)
            i=grid.searchsorted(target,side="right")-1
            period=grid[i]
            estimates=pred[(pred.city==city)&(pred.date==period.date())]
            values={r.model:float(r.prediction) for r in estimates.itertuples() if recent>=4 and -50<=r.prediction<=85}
            if values and (len(values)!=2 or i-start>4):
                raise ValueError("Incomplete paired outputs")
            seasonal=series.iloc[i-46]
            rows.append(dict(city=city,target=str(target.date()),period=str(period.date()),end=str((grid[i+1]-pd.Timedelta(days=1)).date()),last=str(last.date()),recent=recent,missing=int(start-grid.get_loc(last)),values=values,seasonal=float(seasonal) if pd.notna(seasonal) else None))
    if len(rows)!=324 or len({(r["city"],r["target"]) for r in rows})!=324 or sha256(source)!=digest:
        raise ValueError("Incomplete or changing source")
    return dict(as_of=str(today.date()),issued=issued.isoformat(),origin=str(origin.date()),source=sha256(source),versions=versions,rows=rows)
def main():
    record=infer(Path("results/v10/province-source.csv"),datetime.now(timezone.utc))
    rows=record["rows"]
    out=Path("web/src/dec21-estimates.json")
    out.write_text(json.dumps(record,ensure_ascii=False,allow_nan=False),encoding="utf8")
    print(record["as_of"],sum(bool(x["values"]) for x in rows))
    for x in rows:
        if x["city"]=="Antalya":print(x)
    print({x["city"] for x in rows if not x["values"]})
if __name__=="__main__":
    main()

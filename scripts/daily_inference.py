"""Daily experimental inference. No training, network requests or release writes."""
import json
import os
from datetime import datetime,timezone,timedelta
from pathlib import Path
from registry import sha256,verify

def run():
    root=Path(os.environ["LST_ROOT"]).resolve()
    os.chdir(root)
    work=Path(os.environ["LST_WORK_ROOT"]).resolve()
    source=root/os.environ["LST_BASELINE"]
    checkpoint=work/"state/last-successful-candidate.json"
    if checkpoint.exists():
        state=json.loads(checkpoint.read_text())
        source=Path(state["data_path"]).resolve()
        if not source.is_relative_to(work) or sha256(source)!=state["data_sha256"]:
            raise ValueError("Invalid candidate")
    now=datetime.now(timezone.utc)
    day=now.astimezone(timezone(timedelta(hours=3))).date().isoformat()
    versions={m:verify("province",m)["version"] for m in ("XGBoost","LSTM")}
    digest=sha256(source)
    folder=Path(os.environ["LST_UPDATE_STATUS_PATH"]).parent
    out=folder/"daily.json"
    archive=folder/"daily-history"
    archive.mkdir(exist_ok=True)
    key=day+"-"+digest+"-"+versions["LSTM"]+"-"+versions["XGBoost"]
    saved=archive/(key+".json")
    if not saved.exists():
        from dec21_estimates import infer
        result=infer(source,now)
        if (result["versions"],result["source"],result["as_of"])!=(versions,digest,day):
            raise ValueError("Changed model, date or data")
        tmp=saved.with_suffix(".part")
        tmp.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False),encoding="utf8")
        tmp.replace(saved)
    data=saved.read_bytes()
    record=json.loads(data)
    if (record["versions"],record["source"],record["as_of"])!=(versions,digest,day) or len(record["rows"])!=324:
        raise ValueError("Invalid daily record")
    if out.exists() and out.read_bytes()==data:
        print("Already current",day)
        return
    tmp=out.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(out)
    print(day,"paired targets",sum(bool(x["values"]) for x in record["rows"]))

if __name__=="__main__":
    run()

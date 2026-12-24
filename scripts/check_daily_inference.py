"""Run only in an isolated clock simulation. Never write simulated rows to the API."""
from datetime import datetime, timezone
from pathlib import Path
from dec21_estimates import infer

def test_calendar():
    for day in (22,27):
        record=infer(Path("results/v10/province-source.csv"),datetime(2026,12,day,8,tzinfo=timezone.utc))
        rows=record["rows"]
        assert len(rows)==324
        if day==22:
            assert sum(bool(x["values"]) for x in rows)==316
            antalya=[x for x in rows if x["city"]=="Antalya"]
            assert [r["target"] for r in antalya]==["2026-12-30","2027-01-07","2027-01-15","2027-01-23"]
            last=antalya[-1]
            assert last["period"]=="2027-01-17" and last["end"]=="2027-01-24"
            assert set(last["values"])=={"XGBoost","LSTM"}
            print("simulation",last)
        else:
            assert not any(x["values"] for x in rows)
            print("stale input blocked")
if __name__=="__main__":
    test_calendar()

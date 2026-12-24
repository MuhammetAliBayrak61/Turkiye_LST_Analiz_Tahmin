from pathlib import Path
import sys
import json
from unittest.mock import patch
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from catalogue_period import prepare, catalogue, TILES
from forecast_ledger import append_realized_outcomes
from v10_staging_release import checked_snapshot

def test_incomplete_native_tile_set_preserves_destination(tmp_path):
    with pytest.raises(ValueError,match="six"):
        prepare(None,tmp_path/"candidate",tmp_path/"cache","2026-11-25",{k:{} for k in sorted(TILES)[:-1]})
    assert not (tmp_path/"candidate").exists()

def test_source_disconnect_propagated():
    with patch("catalogue_period.archive.read",side_effect=ConnectionError("unreachable")):
        with pytest.raises(ConnectionError):
            catalogue("2026-11-25","2026-12-17")

def test_corrupt_snapshot_rejected(tmp_path):
    p=tmp_path/"snapshot.json"
    p.write_text("{}")
    p.with_name("manifest.json").write_text(json.dumps(dict(status="prepared",snapshot_sha256="0"*64)))
    with pytest.raises(ValueError,match="integrity"):
        checked_snapshot(p,tmp_path/"missing")

def test_hindsight_is_excluded_when_a_missing_observation_arrives(tmp_path):
    source=pd.read_csv("results/v10/province-source.csv").dropna(subset=["lst"]).head(2)
    cand=tmp_path/"new.csv";old=tmp_path/"old.csv"
    source.to_csv(cand,index=False)
    source.assign(lst=None).to_csv(old,index=False)
    date=source.iloc[-1].date
    pd.DataFrame([dict(city=source.iloc[-1].city,target_date=date,generated_at_utc=date+"T12:00:00Z")]).to_csv(tmp_path/"forecasts.csv",index=False)
    result=append_realized_outcomes(old,cand,tmp_path)
    assert result["new_observation_rows"]==2 and result["outcomes_added"]==0

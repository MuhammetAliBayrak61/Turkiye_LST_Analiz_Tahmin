"""Attach diagnostic tables only after matching the active scientific package."""
from pathlib import Path
import json
import pandas as pd
from registry import sha256
from dashboard_data import rows

def attach(regions, experiment, results=Path("results")):
    if not experiment:
        return
    root=Path(results)
    package=root/"spatial-experiments"/experiment/"package-manifest.json"
    for directory,filename,checksum,key in (
        (root/"spatial-diagnostics"/(experiment+"-crosscity-20261206"),"heldout-map-cells.csv","cell_table_sha256","heldoutMaps"),
        (root/"spatial-interpretability"/experiment,"feature-importance.csv","feature_importance_sha256","featureImportance")):
        manifest=directory/"manifest.json"
        if not manifest.exists():
            continue
        record=json.loads(manifest.read_text(encoding="utf8"))
        file=directory/filename
        if record["experiment_id"]!=experiment or record["experiment_package_manifest_sha256"]!=sha256(package) or record[checksum]!=sha256(file):
            raise ValueError("Scientific diagnostic table and current experiment disagree")
        frame=pd.read_csv(file)
        if key=="featureImportance":
            frame=frame[frame.model.eq("XGBoost") & frame.group.eq("D")]
        for city,g in frame.groupby("city"):
            regions[city][key]=rows(g)

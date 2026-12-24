"""Create an immutable delivery after checking hashes of its verified data and HTML."""
import argparse
import json
from pathlib import Path
from package_v9_delivery import create, sha256

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    manifest=json.loads((ROOT/"results/v10/delivery.json").read_text(encoding="utf8"))
    for fname,digest in manifest["files"].items():
        if sha256(ROOT/fname)!=digest:
            raise ValueError("Delivery input changed: "+fname)
    print(json.dumps(create(ROOT,args.output),indent=2))
if __name__=="__main__":
    main()

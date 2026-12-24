"""Switch only between existing verified releases in the guarded local acceptance database."""
import argparse
import json
from publish import activate_existing
from staging_acceptance import _connection

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected",required=True)
    p.add_argument("--target",required=True)
    a=p.parse_args()
    print(json.dumps(activate_existing(a.target,a.expected,connection=_connection())))

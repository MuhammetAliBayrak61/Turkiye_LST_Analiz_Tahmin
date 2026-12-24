"""Seal V11 files and verify an extracted archive without exporting secrets."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import zipfile
from package_v9_delivery import create, sha256, excluded, EXCLUDED_DIRS, SENSITIVE_DIRS
import os

REQUIRED=["Atlas_Guncel_V11.html","V11_BILIMSEL_SONUCLAR.md","V11_GELISTIRME_RAPORU.md","V11_TEST_RAPORU.md","KURULUM_VE_CALISTIRMA.md","MODELLER_VE_EGITIM.md","EKSIKLER_VE_SINIRLAMALAR.md"]
# Matches concrete credentials or signing material, never report the matched bytes.
TOKENS=re.compile(rb"(?:ya29\.[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|[?&]sig=[A-Za-z0-9%/+]{20,}|(?m:^[ \t]*-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[ \t]*\r?$))")
def seal(root,output):
    manifest=root/"PAKET_KONTROL.json"
    hashes={}
    for directory,dirs,names in os.walk(root):
        dirs[:]=[d for d in dirs if d.lower() not in EXCLUDED_DIRS|SENSITIVE_DIRS]
        for name in names:
            p=Path(directory)/name
            if p==manifest or excluded(p,root):continue
            content=p.read_bytes()
            if TOKENS.search(content):raise ValueError("Possible credential: "+p.name)
            hashes[p.relative_to(root).as_posix()]=hashlib.sha256(content).hexdigest()
    if not set(REQUIRED)<=hashes.keys():raise ValueError("Missing deliverable")
    record=dict(application="V11",release=json.loads((root/"results/v10/snapshot.json").read_text(encoding="utf8"))["release"]["id"],files=hashes)
    manifest.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding="utf8")
    return create(root,output)

def verify(archive,destination):
    destination.mkdir(exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or any(not (destination/n).resolve().is_relative_to(destination.resolve()) for n in names):
            raise ValueError("Invalid archive paths")
        if z.testzip():raise ValueError("ZIP CRC failed")
        z.extractall(destination)
    m=json.loads((destination/"PAKET_KONTROL.json").read_text(encoding="utf8"))
    if set(names)!=set(m["files"])|{"PAKET_KONTROL.json"}:raise ValueError("Entry mismatch")
    for n,h in m["files"].items():
        if sha256(destination/n)!=h:raise ValueError("Hash mismatch: "+n)
    return dict(application="V11",release_id=m["release"],files=len(names),zip_sha256=sha256(archive),html_sha256=m["files"][REQUIRED[0]],crc="passed",extracted_hashes=len(m["files"]))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["seal","verify"]);p.add_argument("archive",type=Path);p.add_argument("--extract",type=Path)
    a=p.parse_args()
    print(json.dumps(seal(Path.cwd(),a.archive) if a.mode=="seal" else verify(a.archive,a.extract),indent=2))

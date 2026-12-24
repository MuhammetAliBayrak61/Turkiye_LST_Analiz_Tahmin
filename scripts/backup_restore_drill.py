"""Run a local CMS encryption round trip using a disposable test recipient."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from provenance import atomic_json,now
from registry import sha256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("dump","private-directory","openssl","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    with tempfile.TemporaryDirectory(prefix="restore-drill-",dir=a.private_directory) as tmp:
        folder=Path(tmp)
        key,cert,encrypted,restored=(folder/n for n in ("test.key","recipient.pem","test.cms","test.dump"))
        subprocess.run([a.openssl,"req","-x509","-newkey","rsa:3072","-nodes","-keyout",key,"-out",cert,
                        "-days","1","-subj","/CN=IsolatedRestoreDrill"],check=True,stderr=subprocess.DEVNULL)
        subprocess.run(["pwsh","-NoProfile","-File","deploy/protect-backup.ps1","-InputFile",a.dump,
            "-RecipientCertificate",cert,"-OutputFile",encrypted,"-OpenSSL",a.openssl],check=True)
        subprocess.run([a.openssl,"cms","-decrypt","-binary","-inform","DER","-in",encrypted,
                        "-recip",cert,"-inkey",key,"-out",restored],check=True)
        if sha256(restored)!=sha256(a.dump):raise ValueError("Restored hash differs")
        atomic_json(a.out,dict(status="passed",time=now(),scope="local disposable recipient; no offsite copy",
            encryption="CMS AES-256-GCM",dump_sha256=sha256(a.dump),cipher_sha256=sha256(encrypted)))
if __name__=="__main__":main()

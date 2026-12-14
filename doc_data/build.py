"""Build the doc-data release assets (run by .github/workflows/doc_data_release.yml).

- Ridgecrest: SDS day files of CI.JRC2 and CI.TOW2 (BHZ), 2019-06-20 .. 2019-08-10,
  from SCEDC, written by msnoise.demo.data.fetch_ridgecrest; one tar per station.
- MRP: mirrors of the result levels used by the MSNoise notebooks (sha256 checked).
Writes assets/ and assets/SHA256SUMS.
"""
import hashlib
import os
import subprocess
import urllib.request

from msnoise.demo.data import fetch_ridgecrest

OUT = "assets"
SDS = os.path.abspath("sds")
START, END = "2019-06-20", "2019-08-10"
MRP = "ftp://ftp-as.oma.be/dist/astro/Lecocq.T/MRP"
LEVELS = {  # paper: [(level, sha256)]
    "2014_Lecocq_MSNoiseUndervolc": [
        ("dvv", "bcb4b08d34179137d44bdd8a9ec65924246d6a5b33c32740bf7c7e745ba62995")],
    "2016_DePlaen_PitonDeLaFournaise": [
        ("dvv", "8db8a3c357e0d08b7996f435ea9aeb28422962c2deb222517546faca70faa8b8"),
        ("stack", "94cd58f79afcc8339058e4790db8e88ff0313291b0cf02b9e0dbe984b0de4e5b")],
    "2016_Taira_Lassen": [
        ("dvv", "b98b53d75d7d1c14ba15653c009c78cf7c5a127986ffae95fd0b221a5fa58025")],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


os.makedirs(OUT, exist_ok=True)
fetch_ridgecrest(START, END, sds=SDS)
for sta in ("JRC2", "TOW2"):
    tar = f"{OUT}/ridgecrest_CI.{sta}_BHZ_2019.tar"
    subprocess.run(["tar", "--sort=name", "--mtime=@0", "--owner=0", "--group=0",
                    "--numeric-owner", "-C", SDS, "-cf", tar, f"2019/CI/{sta}"], check=True)
for paper, levels in LEVELS.items():
    for level, sha in levels:
        dest = f"{OUT}/mrp__{paper}__level_{level}_{sha[:12]}.tar.zst"
        urllib.request.urlretrieve(f"{MRP}/{paper}/level_{level}.tar.zst", dest)
        if sha256(dest) != sha:
            raise SystemExit(f"{dest}: sha256 mismatch")
with open(f"{OUT}/SHA256SUMS", "w") as f:
    for fn in sorted(os.listdir(OUT)):
        if fn != "SHA256SUMS":
            f.write(f"{sha256(os.path.join(OUT, fn))}  {fn}\n")
print(open(f"{OUT}/SHA256SUMS").read())

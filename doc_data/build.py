"""Build the doc-data release assets (run by .github/workflows/doc_data_release.yml).

- Ridgecrest: SDS day files of CI.JRC2 and CI.TOW2 (BHZ), 2019-06-20 .. 2019-08-10,
  from SCEDC, written by msnoise.demo.data.fetch_ridgecrest; one tar per station.
- MRP: mirrors of the result levels used by the MSNoise notebooks; URLs and
  sha256 from each paper's bundle_pointer.yaml (MSNoise Reproducible Papers).
Writes assets/ and assets/SHA256SUMS. Verbose: every step is logged.
"""
import hashlib
import logging
import os
import subprocess
import sys
import time
import urllib.request

logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("doc_data")

OUT = "assets"
SDS = os.path.abspath("sds")
START, END = "2019-06-20", "2019-08-10"
STATIONS = ("JRC2", "TOW2")
LEVELS = {  # paper: levels used by the notebooks
    "2014_Lecocq_MSNoiseUndervolc": ["dvv"],
    "2016_DePlaen_PitonDeLaFournaise": ["dvv", "stack"],
    "2016_Taira_Lassen": ["dvv"],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def mb(path):
    return os.path.getsize(path) / 1e6


def ridgecrest():
    import inspect
    import pandas as pd
    from msnoise.demo.data import fetch_ridgecrest
    # always from the data centre (newer MSNoise: source="fdsn" skips the doc data)
    kw = {"source": "fdsn"} if "source" in inspect.signature(fetch_ridgecrest).parameters else {}
    days = pd.date_range(START, END)
    log.info("Ridgecrest: %d days x %d stations from SCEDC into %s", len(days),
             len(STATIONS), SDS)
    for k, day in enumerate(days, 1):            # day by day: progress in the log
        t0 = time.time()
        fetch_ridgecrest(day, day, stations=[f"CI.{s}" for s in STATIONS], sds=SDS, **kw)
        log.info("  %s (%d/%d) %.1f s", day.date(), k, len(days), time.time() - t0)
    for sta in STATIONS:
        tar = f"{OUT}/ridgecrest_CI.{sta}_BHZ_2019.tar"
        files = sum(len(f) for _, _, f in os.walk(os.path.join(SDS, "2019", "CI", sta)))
        subprocess.run(["tar", "--sort=name", "--mtime=@0", "--owner=0", "--group=0",
                        "--numeric-owner", "-C", SDS, "-cf", tar, f"2019/CI/{sta}"],
                       check=True)
        log.info("  %s: %d files, %.1f MB", tar, files, mb(tar))


def mrp():
    from msnoise.papers import MRP
    reg = MRP(cache_dir=os.path.abspath("mrp_meta"))
    for paper, levels in LEVELS.items():
        pointer = reg.get_paper(paper)._pointer.get("levels", {})
        for level in levels:
            entry = pointer[level]
            url, sha = entry["url"], entry["sha256"]
            dest = f"{OUT}/mrp__{paper}__level_{level}_{sha[:12]}.tar.zst"
            log.info("MRP %s level %s: %s", paper, level, url)
            t0 = time.time()
            urllib.request.urlretrieve(url, dest)
            got = sha256(dest)
            if got != sha:
                raise SystemExit(f"{dest}: sha256 {got} != {sha} (bundle_pointer.yaml)")
            log.info("  %.1f MB in %.0f s, sha256 ok", mb(dest), time.time() - t0)


def main():
    os.makedirs(OUT, exist_ok=True)
    mrp()               # first: quick, fails early on a moved archive
    ridgecrest()
    with open(f"{OUT}/SHA256SUMS", "w") as f:
        for fn in sorted(os.listdir(OUT)):
            if fn != "SHA256SUMS":
                f.write(f"{sha256(os.path.join(OUT, fn))}  {fn}\n")
    log.info("SHA256SUMS:\n%s", open(f"{OUT}/SHA256SUMS").read())


if __name__ == "__main__":
    main()

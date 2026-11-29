#!/usr/bin/env python3
"""Derive aig-converted/, xcnf-converted/ and anf-converted/ from cnf-orig/.

Uses the repository's shared converters (cnf2aig.py, cnf2xcnf.py, copied from
picat-costas-arrays/src/) and src/to_anf.py, exactly as the Picat collections do.

    python3 src/convert_formats.py [--jobs N]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import lzma
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parent
SUITE_DIR = SRC.parent
REPO_ROOT = SUITE_DIR.parents[2]
TO_ANF = REPO_ROOT / "src" / "to_anf.py"
sys.path.insert(0, str(SRC))
import cnf2aig  # noqa: E402
import cnf2xcnf  # noqa: E402


def convert(cnf_xz: Path) -> str:
    stem = cnf_xz.name.removesuffix(".cnf.xz")
    aig_xz = SUITE_DIR / "aig-converted" / f"{stem}.aig.xz"
    xcnf_xz = SUITE_DIR / "xcnf-converted" / f"{stem}.xcnf.xz"
    anf_xz = SUITE_DIR / "anf-converted" / f"{stem}.anf.xz"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_aig = Path(tmp) / f"{stem}.aig"
        cnf2aig.cnf_to_aiger(cnf_xz, tmp_aig, comment=f"social-golfer/{stem} (sgp_sat.py)")
        with tmp_aig.open("rb") as fin, lzma.open(aig_xz, "wb", preset=6) as fout:
            shutil.copyfileobj(fin, fout)
    cnf2xcnf.cnf_to_xcnf(cnf_xz, xcnf_xz)
    subprocess.run([sys.executable, str(TO_ANF), str(xcnf_xz), str(anf_xz)], check=True,
                   stdout=subprocess.DEVNULL)
    return stem


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    for d in ("aig-converted", "xcnf-converted", "anf-converted"):
        (SUITE_DIR / d).mkdir(exist_ok=True)
    cnfs = sorted((SUITE_DIR / "cnf-orig").glob("*.cnf.xz"), key=lambda p: p.stat().st_size, reverse=True)
    with cf.ProcessPoolExecutor(args.jobs) as pool:
        for stem in pool.map(convert, cnfs):
            print(stem, flush=True)


if __name__ == "__main__":
    main()

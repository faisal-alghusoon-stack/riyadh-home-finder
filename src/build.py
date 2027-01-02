"""Rebuild the whole project from raw data to reports. Run from the project folder."""
import csv, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
run = subprocess.run(["bash", "src/download.sh"], capture_output=True, text=True); done = run.stdout.splitlines()
bad = [l for l in done if not l.startswith("OK")]
want = len(list(csv.reader(open("data/sources.tsv"), delimiter="\t"))) - 1
if bad or len(done) != want: sys.exit("Raw data problem, nothing was built:\n" + "\n".join(bad or ["files missing"]) + "\n" + run.stderr)
print(f"Raw data: {want} government files verified")
import phase1_quality, clean, locate, analyze, load_db, export_tableau, write_reports, make_slides, make_pdf, make_site
for step in (phase1_quality, clean, locate, analyze, load_db, export_tableau, write_reports, make_slides, make_pdf, make_site):
    print(f"\n== {step.__name__}"); step.main()

"""Turn the recommendation into a one-page PDF using Google Chrome. Skipped if Chrome is missing."""
import shutil, subprocess, tempfile
from pathlib import Path
import markdown
MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = MAC if Path(MAC).exists() else shutil.which("google-chrome") or shutil.which("chromium")
CSS = """@page{size:A4;margin:12mm 15mm}body{font:9.6pt/1.38 Arial,'Geeza Pro',sans-serif;color:#191919}h1{font-size:18pt;margin:0 0 6pt;color:#063F37}
h2{font-size:11.5pt;margin:9pt 0 3pt;color:#0B6E5F}p{margin:0 0 5pt}ul{margin:0 0 4pt;padding-left:14pt}li{margin-bottom:2pt}
table{border-collapse:collapse;width:100%;margin:4pt 0 7pt;font-size:8.8pt}th{text-align:left;background:#EAF2F0}td,th{padding:4pt 5pt;border-bottom:1px solid #D9E0DE}td{white-space:nowrap}em{color:#5C6663}"""
def main():
    if not CHROME: print("Chrome not found: the PDF was not updated"); return
    body = markdown.markdown(Path("reports/recommendation.md").read_text(), extensions=["tables"])
    with tempfile.TemporaryDirectory() as t:
        h = Path(t) / "r.html"; h.write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Riyadh apartment recommendation</title><style>{CSS}</style>{body}")
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={t}/p", "--no-pdf-header-footer", f"--print-to-pdf={Path('reports/recommendation.pdf').resolve()}", h.as_uri()], check=True, capture_output=True, timeout=60)
if __name__ == "__main__": main()

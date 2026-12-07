#!/usr/bin/env python3
"""Build a print-ready PDF of the article for HAL upload.

    python3 build_pdf.py

Rebuilds index.html, writes a stripped print.html (no UI chrome), then
prints it to draft_article_FINAL.pdf with Brave/Chromium headless.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
INDEX = ROOT / "index.html"
PRINT = ROOT / "print.html"
PDF = ROOT / "draft_article_FINAL.pdf"

BRAVE = Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def rebuild_site():
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, cwd=ROOT)


def make_print_html(src: str) -> str:
    """Strip interactive chrome and force Chinese + normal opacity for print."""
    # Drop the presentation control bar and its script: print CSS already
    # hides .bar, but removing them keeps the PDF source self-contained.
    src = re.sub(r'<nav class="bar".*?</nav>\s*', "", src, flags=re.S)
    src = re.sub(r"<script>.*?</script>\s*", "", src, flags=re.S)
    # Ensure Chinese is visible even if a visitor had toggled it off.
    src = src.replace("<html lang=\"fr\">", '<html lang="fr" class="print">', 1)
    # Wrap tables the way the live page does, so print CSS can target them.
    def wrap_table(m):
        return f'<div class="table-wrap">{m.group(0)}</div>'
    src = re.sub(r"<table>.*?</table>", wrap_table, src, flags=re.S)
    return src


def find_browser() -> Path:
    for candidate in (BRAVE, CHROME):
        if candidate.exists():
            return candidate
    sys.exit("error: need Brave or Google Chrome to print HTML → PDF")


def print_pdf(browser: Path):
    # file:// URL so relative illustration paths resolve.
    url = PRINT.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF.resolve()}",
        "--no-first-run",
        "--no-default-browser-check",
        url,
    ]
    print("printing with", browser.name, "…")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not PDF.exists():
        sys.stderr.write(res.stderr or res.stdout or "print failed\n")
        sys.exit(res.returncode or 1)
    size_kb = PDF.stat().st_size / 1024
    print(f"wrote {PDF.name} ({size_kb:.0f} KB)")


def main():
    rebuild_site()
    PRINT.write_text(make_print_html(INDEX.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"wrote {PRINT.name}")
    print_pdf(find_browser())


if __name__ == "__main__":
    main()

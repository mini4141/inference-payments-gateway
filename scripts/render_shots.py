"""Render screenshots with headless Chromium (Playwright). Runs inside the Playwright image.

Usage: python render_shots.py <outdir> <spec> ...
  spec = text:<title>:<file>:<name.png>   terminal-style page rendered from a text file
         url:<url>:<name.png>             live page
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE = """<html><body style="margin:0;background:#0f172a;font-family:Consolas,monospace">
<div style="padding:10px 18px;background:#1e293b;color:#94a3b8;font-size:15px">{title}</div>
<pre style="margin:0;padding:18px;color:#e2e8f0;font-size:15px;line-height:1.45;white-space:pre-wrap">{body}</pre></body></html>"""


def main(out: str, specs: list[str]) -> None:
    outdir = Path(out)
    outdir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        for spec in specs:
            kind, rest = spec.split(":", 1)
            if kind == "text":
                title, path, name = rest.split(":", 2)
                body = html.escape(Path(path).read_text())
                page.set_content(PAGE.format(title=html.escape(title), body=body))
            else:
                url, name = rest.rsplit(":", 1)
                page.goto(url, wait_until="networkidle")
                page.wait_for_timeout(1500)
            page.screenshot(path=str(outdir / name), full_page=True)
            print("wrote", name)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])

"""Package the two reviewed extracts as one self-contained browser demo."""

import argparse
import base64
import re
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "demo"


def uri(name, mime):
    body = base64.b64encode((DEMO / name).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{body}"


def build():
    html = (DEMO / "index.html").read_text(encoding="utf-8")
    html = html.replace('"mark.svg"', '"' + uri("mark.svg", "image/svg+xml") + '"')
    html = html.replace('"style.css"', '"' + uri("style.css", "text/css") + '"')
    html = html.replace(
        'href="openapi.json"',
        'download="openapi.json" href="' + uri("openapi.json", "application/json") + '"',
    )
    html = html.replace('id="raw"', 'id="raw" download="latest.json"')
    html = html.replace("Latest extract</option>", "Saved extract</option>")
    for script in ("snapshot.js", "insights.js", "viewer.js"):
        code = (DEMO / script).read_bytes()
        if script == "insights.js":
            # Use a data URI so the deployed validator runs unchanged without a network request.
            code, count = re.subn(
                rb"const feed =[^;]*;",
                b'const feed = "' + uri("latest.json", "application/json").encode("ascii") + b'";',
                code,
                count=1,
            )
            if count != 1:
                raise ValueError("Feed declaration changed")
            code = code.replace(b'"TED extract"', b'"Offline copy"')
        ref = f'src="{script}"'
        if ref not in html:
            raise ValueError(f"Missing script tag: {script}")
        html = html.replace(
            ref, 'src="data:text/javascript;base64,' + base64.b64encode(code).decode("ascii") + '"'
        )
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.destination.open("x", encoding="utf-8") as file:
        file.write(build())

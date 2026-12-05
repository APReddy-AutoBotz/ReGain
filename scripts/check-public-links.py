"""Check README, exploratory archive and landing links against a built Pages tree."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://apreddy-autobotz.github.io/ReGain/"
SOURCE = "https://github.com/APReddy-AutoBotz/ReGain/blob/c64fe1f6d9f238ba928fffc48aedf69e66e56b84/"
KNEE_SOURCE = "https://github.com/APReddy-AutoBotz/ReGain/blob/5f414dc32110d11f01a299624637e75c054136b7/"


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.ids = set()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "video" and attrs.get("poster"):
            self.targets.append(attrs["poster"])
        if tag in {"a", "iframe", "link", "script", "video", "source"}:
            url = attrs.get("src") or attrs.get("href")
            if url and not url.startswith("data:"):
                self.targets.append(url)


def check_file(path, fragment):
    if not path.is_file():
        raise ValueError(f"Missing link target: {path}")
    if not fragment:
        return
    text = path.read_text(encoding="utf-8")
    if re.fullmatch(r"L[1-9]\d*", fragment):
        valid = int(fragment[1:]) <= len(text.splitlines())
    elif path.suffix == ".md":
        headings = re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M)
        valid = fragment in {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
    elif path.suffix == ".html":
        page = PageLinks()
        page.feed(text)
        valid = fragment in page.ids
    else:
        valid = False
    if not valid:
        raise ValueError(f"Missing link fragment: {path}#{fragment}")


def audit(site):
    checked = []

    def check(url, base):
        if url.startswith(PAGES):
            base, relative = site / "index.html", url.removeprefix(PAGES) or "index.html"
        elif url.startswith(SOURCE):
            base, relative = ROOT / "README.md", url.removeprefix(SOURCE)
        elif url.startswith(KNEE_SOURCE):
            base, relative = ROOT / "README.md", url.removeprefix(KNEE_SOURCE)
        else:
            relative = url
        parsed = urlsplit(relative)
        if parsed.scheme or parsed.netloc:
            raise ValueError(f"Unverified external destination: {url}")
        path = base.parent / unquote(parsed.path) if parsed.path else base
        if path.is_dir():
            path = path / "index.html"
        check_file(path, unquote(parsed.fragment))
        checked.append(url)

    for doc in (ROOT / "README.md", ROOT / "docs/24-exploratory-ankle-brake.md"):
        for url in re.findall(r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
            check(url, doc)
    for file in ("index.html", "transfer.html", "exploratory.html"):
        path = site / file
        page = PageLinks()
        page.feed(path.read_text(encoding="utf-8"))
        for url in page.targets:
            check(url, path)
    return {"result": "PASS", "links_checked": len(checked), "unique_links": sorted(set(checked))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    print(json.dumps(audit(parser.parse_args().site.resolve()), indent=2))

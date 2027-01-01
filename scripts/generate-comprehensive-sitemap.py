"""Publish the actual canonical HTML routes. Keep aliases out of the sitemap."""
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://arthratanmythology.com"


class Canonical(HTMLParser):
    def __init__(self):
        super().__init__()
        self.url = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.url = attrs["href"]


urls = set()
for path in ROOT.rglob("index.html"):
    relative = path.relative_to(ROOT)
    if relative.parts[0] in {"test", "reports", "scripts", "node_modules", "audits", ".git"}:
        continue
    link = Canonical()
    link.feed(path.read_text("utf8").split("</head>")[0])
    url = link.url or (DOMAIN + "/" + relative.as_posix()[:-len("index.html")])
    target = ROOT / urlsplit(url).path.strip("/") / "index.html"
    assert url.startswith(DOMAIN + "/") and target.is_file(), (path, url)
    urls.add(url)

doc = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for url in sorted(urls):
    ET.SubElement(ET.SubElement(doc, "url"), "loc").text = url
ET.indent(doc)
(ROOT / "sitemap.xml").write_bytes(ET.tostring(doc, encoding="utf-8", xml_declaration=True) + b"\n")
print(f"Indexed {len(urls)} distinct canonical pages")

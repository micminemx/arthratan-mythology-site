"""Publish the actual canonical HTML routes. Keep aliases out of the sitemap."""
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
import json
import re
import html
import discovery_scope as ds

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://arthratanmythology.com"


class Canonical(HTMLParser):
    def __init__(self):
        super().__init__()
        self.url = None
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.url = attrs["href"]
        if tag == 'meta' and attrs.get('name') == 'robots' and 'noindex' in attrs.get('content','').lower():
            self.noindex=True


urls = set()
headings={}
for path in ROOT.rglob("index.html"):
    relative = path.relative_to(ROOT)
    if relative.parts[0] in {"test", "reports", "scripts", "node_modules", "audits", ".git","labwork"}:
        continue
    link = Canonical()
    raw=path.read_text('utf8')
    link.feed(raw.split("</head>")[0])
    local=DOMAIN + "/" + relative.as_posix()[:-len("index.html")]
    url = link.url or local
    # Alias stubs can point to a paragraph in the original book. Only
    # the destination page belongs in the sitemap and route manifest.
    if link.noindex or url!=local:
        continue
    target = ROOT / urlsplit(url).path.strip("/") / "index.html"
    assert url.startswith(DOMAIN + "/") and target.is_file(), (path, url)
    urls.add(url)
    heading=re.search(r'<h1\b[^>]*>(.*?)</h1>',raw,re.S|re.I) or re.search(r'<title>(.*?)</title>',raw,re.S|re.I)
    headings[urlsplit(url).path]=ds.clean(html.unescape(re.sub('<[^>]*>','',heading[1])).strip()) if heading else 'Arthitean Codex'

doc = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for url in sorted(urls):
    ET.SubElement(ET.SubElement(doc, "url"), "loc").text = url
ET.indent(doc)
(ROOT / "sitemap.xml").write_bytes(ET.tostring(doc, encoding="utf-8", xml_declaration=True) + b"\n")
print(f"Indexed {len(urls)} distinct canonical pages")

# Use the exact set just inventoried. The older route generator rebuilds
# HTML too, so it must not be used to refresh this metadata in isolation.
manifest=ds.load('static-route-manifest.json')
prior={x['url']:x for x in manifest['routes']}
guides=ds.load('canon-v75.json')['sections']
by_path={g['route']:g for g in guides}
routes=[]
for url in sorted(headings):
    name=headings[url]
    path=url.strip('/')
    group,_,key=path.partition('/')
    kind={'characters':'character','clans':'clan','masterpages':'masterpage',
          'concepts':'concept','myths':'myth','crossscaling':'crossscaling'}.get(group,group)
    old=prior.get(url,{})
    if not key:
        kind=old.get('kind','hub')
    row={**old,'kind':kind,'key':old.get('key',key or group or 'home'),'url':url,
         'title':name,'source':old.get('source',(path+'/' if path else '')+'index.html')}
    if url in ds.wiki:
        item=ds.wiki[url]
        row.update(title=item['name'],source='data/wiki.json')
    if url in by_path:
        row.update(title=by_path[url]['title'],source='data/canon-v75.json')
    if kind=='zubaida':
        assert key in ds.dates, 'Reading missing from dated source manifest'
        row['source']=f'sources/zubaida/{key}.txt'
    if kind=='book':
        row['source']='data/book-v75.json'
    row.update(ds.metadata(kind,url,'',old.get('canon_status','')))
    # Keep the exact published narrative and noncanon status contract.
    if kind in ('myth','crossscaling') and old.get('canon_status'):
        row['canon_status']=old['canon_status']
    routes.append(row)
assert len(routes)==len(urls) and set(ds.wiki)-set(ds.illustrations)<=set(headings)
assert all('/zubaida/'+sid+'/' in headings for sid in ds.reading_ids)
manifest.update(routes=routes,count=len(routes),origin=DOMAIN,scope_note=ds.RULE)
manifest['generated']='2027-01-01T00:00:00Z'  # reproducible v75 release date
encoded=json.dumps(manifest,ensure_ascii=False,indent=2)+'\n'
ds.require_public(encoded)
(ROOT/'data/static-route-manifest.json').write_text(encoded,encoding='utf8',newline='')

# Keep the human-maintained links and regenerate the guide directory
# from the same records used by the book site, including scope labels.
for filename in ('llms.txt','llms-full.txt'):
    file=ROOT/filename
    current=file.read_text('utf8')
    current=re.sub(r'(?s)\n## Reading scope\n.*?(?=\n## |\Z)','',current)
    current=current.replace('Full LLM Canonical Reference','Guide and source directory')
    if filename=='llms-full.txt':
        current=current.split('\n## Foundations\n')[0].rstrip()
        for category in dict.fromkeys(x['category'] for x in guides):
            current+='\n\n## '+category+'\n'
            for g in guides:
                if g['category']==category:
                    current+=f"\n- [{g['title']}]({DOMAIN}{g['route']}) · {ds.guide(g['id'])} · {g['summary']}"
    title,rest=current.split('\n',1)
    updated=(title+'\n\n## Reading scope\n\n'+ds.RULE+'\n\n'
             +f'- [Numbered chapters]({DOMAIN}/ai/shards/book.jsonl)\n'
             +f'- [Source roles and canonical pages]({DOMAIN}/data/static-route-manifest.json)\n\n'
             +rest.lstrip()).rstrip()+'\n'
    ds.require_public(updated)
    file.write_text(updated,encoding='utf8',newline='')

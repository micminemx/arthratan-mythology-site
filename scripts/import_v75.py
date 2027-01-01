"""Compile the supplied Word text into portable chapters, preserving tables and links.

Run only when importing the author's source. No document metadata, hidden parts,
external links, scripts, or unused media are copied into the published edition.
Paragraph identifiers count non-empty blocks in document order including cells.
"""
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
doc = zipfile.ZipFile(sys.argv[1])
body = ET.fromstring(doc.read('word/document.xml')).find(W+'body')
rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(doc.read('word/_rels/document.xml.rels'))}
book, marks, pending, count = [], {}, [], 0
pictures = ROOT / 'assets' / 'book'
pictures.mkdir(exist_ok=True)


def paragraph(p):
    """Resolve bookmarks to the next paragraph, including bookmarks between blocks."""
    global count
    pending.extend(n.get(W+'name') for n in p.iter(W+'bookmarkStart'))
    text = ''.join(n.text or '' for n in p.iter(W+'t'))
    if not text.strip():
        img = p.find('.//{*}blip')
        if img is None:
            return
        target = rels[img.get(R+'embed')]
        assert target in ('media/image4.png', 'media/image5.png')
        filename = Path(target).name
        (pictures/filename).write_bytes(doc.read('word/' + target))
        return ['image', filename]
    count += 1
    for name in pending:
        marks[name] = count
    pending.clear()
    style = p.find(W+'pPr/'+W+'pStyle')
    role = style.get(W+'val') if style is not None else ''
    runs = []
    for node in p:
        mark = node.get(W+'anchor')
        for r in node.iter(W+'r'):
            s = ''.join(n.text or '' for n in r.iter(W+'t'))
            if not s:
                continue
            b = r.find(W+'rPr/'+W+'b')
            bold = int(b is not None and b.get(W+'val') not in ('0','false'))
            if runs and runs[-1][1:] == [mark, bold]:
                runs[-1][0] += s
            else:
                runs.append([s, mark, bold])
    assert ''.join(part[0] for part in runs) == text
    return [count, role, runs]


for block in body:
    if block.tag == W+'bookmarkStart':
        pending.append(block.get(W+'name'))
    elif block.tag == W+'p':
        p = paragraph(block)
        if p is None:
            continue
        if p[1] in ('Title','Heading1'):
            book.append({'start': count, 'title': ''.join(run[0] for run in p[2]), 'blocks': []})
        book[-1]['blocks'].append(p)
    elif block.tag == W+'tbl':
        rows = []
        for row in block.findall(W+'tr'):
            cells = []
            for cell in row.findall(W+'tc'):
                cells.append([result for p in cell.findall(W+'p') if (result := paragraph(p))])
            rows.append(cells)
        book[-1]['blocks'].append(['table',rows])

assert count == 9955 and len(book) == 79, (count, len(book))
assert all(a.get(W+'anchor') in marks for a in body.iter(W+'hyperlink'))
assert sum(t[0]=='image' for c in book for t in c['blocks']) == 2
out = {'chapters':book, 'bookmarks':marks}
(ROOT/'data/book-v75.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',',':')), encoding='utf8')
print(f'{len(book)} chapters, {count} paragraphs and cells, {len(marks)} bookmarks')

"""Render the reading edition from reviewed data. Run from any directory.

    python scripts/build_codex.py

The book is compiled once by import_v75.py. Rebuild the search, A-Z and AI
indices after editorial changes. Ordinary rebuilds never write archive sources.
"""
from pathlib import Path
from html import escape as e
import json
import re
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://arthratanmythology.com'
ORDER = ['Foundations','People','Clans','Rank Eaters','Deityhood','Blessings','Quests','Worlds']
ART = dict(zip(ORDER,['gates','memory-empress','throne-guardians','shattered-divide','golden-ruins','ruin-rebirth','procession','palace']))
PATHS = {'wing-ranks':'deity-ranks','bloodline-blessings':'bloodlines'}


def read(path):
    return json.loads((ROOT/path).read_text('utf-8-sig'))


def write(path, data):
    file = ROOT/path
    file.parent.mkdir(exist_ok=True, parents=True)
    file.write_text(data, encoding='utf8', newline='\n')


def dump(path, data):
    write(path,json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def key(s):
    return re.sub('[^a-z0-9]+','-',s.lower()).strip('-')


def route(slug):
    return '/canon/'+PATHS.get(slug,slug)+'/'


def link(url, title, cls=''):
    return f'<a class="{cls}" href="{e(url)}">{e(title)}</a>'


def art(name):
    return '/assets/art/arthratan-'+name+'.webp'


def nav(current=''):
    # All primary destinations are anchors even without a JS runtime.
    labels = [('/','Home'),('/canon/','Canon'),('/book/','Book'),('/characters/','Characters'),('/clans/','Clans'),('/myths/','Myths'),('/library/','Library')]
    links=''.join(f'<a href="{url}"'+(' aria-current="page"' if name==current else '')+'>'+name+'</a>' for url,name in labels)
    return f'''<a class="jump" href="#content">Skip to content</a>
<header class="mast"><div class="wide bar">
<a class="brand75" href="/"><img width="48" height="44" src="/crest.svg" alt="">Arthitean Codex</a>
<nav aria-label="Main" id="main-nav">{links}</nav>
<form action="/search/" class="lookup" role="search"><button aria-label="Search" type="submit"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg></button><input aria-label="Search the Codex" name="q" type="search" placeholder="Search the Codex" autocomplete="off"><kbd>/</kbd><div class="suggestions" hidden></div></form>
<button class="menu75" type="button" aria-controls="main-nav" aria-expanded="false" aria-label="Toggle menu"><span></span><span></span></button>
</div></header>'''


FOOT = '''<footer class="foot75"><div class="wide"><a class="brand75" href="/"><img width="40" height="38" src="/crest.svg" alt="">Arthitean Codex</a>
<nav aria-label="More places"><a href="/search/">Search</a><a href="/book/">The book</a><a href="/#index">A–Z index</a><a href="/zubaida/">Zubaida transmissions</a><a href="/crawl/">Source index</a><a href="#top">Back to top ↑</a></nav></div></footer>'''


def page(url, title, desc, body, current='', scene='twilight-citadel', extra='', target='content'):
    """Static content, stable canonicals and cards for shared links."""
    home=url=='/'
    title=e(title+('' if home else ' · Arthitean Codex'))
    desc=e(' '.join(desc.split()))
    shell=''
    if home:
        # Keep the original transmission reader independent of the new layout.
        original=(ROOT/'scripts/reader-shell.inc').read_text('utf8')
        shell=f'''<template id="classic" data-scripts="app.js archive.js?b=20270101b source-provenance.js readability-components.js" data-css="styles.css archive.css publication-layers.css readability-components.css">{original}</template>'''
    head=f'''<!doctype html>
<html lang="en" id="top"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#100f15">
<link rel="canonical" href="{SITE}{url}"><link rel="icon" href="/crest.svg">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:image" content="{SITE}{art(scene)}"><meta property="og:url" content="{SITE}{url}">
<link rel="search" href="/search/opensearch.xml" title="Arthitean Codex" type="application/opensearchdescription+xml">
<link id="edition" rel="stylesheet" href="/codex.css"><script defer src="/codex.js"></script>{extra}</head>'''
    skin='front' if home else 'inside'
    return head+f'<body class="{skin}">'+nav(current).replace('href="#content"',f'href="#{target}"')+body+FOOT+shell+'</body></html>\n'


def emit(url,*args,**kwargs):
    write(url.strip('/')+'/index.html' if url!='/' else 'index.html',page(url,*args,**kwargs))


MIXED_CHAPTERS = (2, 3, 10, 14, 27, 34, 35, 38, 40, 42, 43, 44, 50, 52, 60, 65, 66, 74, 75, 77)
NONCANON_CHAPTERS = (76, 78, 79)


def hero(label,title,desc,scene,above=''):
    desc_html = f'<p>{e(desc)}</p>' if desc else ''
    return f'''<div class="banner" style="--scene:url({art(scene)})"><div class="wide">{above}<span class="kicker">{e(label)}</span>
<h1>{e(title)}</h1>{desc_html}</div></div>'''


def picture(path,name,scene,caption):
    return f'''<a class="picture" href="{path}"><img alt="" src="{art(scene)}" width="530" height="370">
<span class="picture-label"><small>{e(caption)}</small><strong>{e(name)}</strong></span><span class="arr" aria-hidden="true">↗</span></a>'''


def row(url,title,desc='',tag=''):
    return f'''<a class="entry" href="{e(url)}"><div>{f'<small>{e(tag)}</small>' if tag else ''}
<strong>{e(title)}</strong>{f'<p>{e(desc)}</p>' if desc else ''}</div><span aria-hidden="true">→</span></a>'''


def heading(text,href='',cta=''):
    return f'<div class="rowtitle"><h2>{e(text)}</h2>{link(href,cta+"  →") if href else ""}</div>'


def section_nav(links):
    return '<nav class="topics" aria-label="Jump to section">'+''.join(link('#'+x,y) for x,y in links)+'</nav>'


def reader_menu(toc, back, label):
    inner=''.join(link('#'+ident, name) for ident,name in toc)
    return f'''<aside class="side"><a href="{back}">← {label}</a>
<details open><summary>On this page</summary><nav aria-label="On this page">{inner}</nav></details></aside>'''


def buttons():
    return '''<div class="reading-tools"><button type="button" data-font="-1" aria-label="Decrease text size">A−</button><button type="button" data-font="1" aria-label="Increase text size">A+</button><button type="button" data-copy>Copy link</button></div>'''


def reader_layout(header,menu,article,tail=''):
    return f'''<main id="content">{header}<div class="wide readwrap">{menu}<article class="reading">{buttons()}{article}{tail}</article></div></main>'''


def book_url(n):
    return f'/book/{n:02}/'


def section_label(title):
    return title if len(title)<68 else title[:64].rsplit(' ',1)[0]+'…'


def book_pages():
    """Two passes tie cross-chapter bookmarks to exact preselected paragraphs."""
    data=read('data/book-v75.json')
    ch=data['chapters']
    marks=data['bookmarks']
    # These names come only from teaching cases. Do not link the same bare
    # name to a historical roster. Scope is local to the original passage.
    exercise_names=[x['name'] for x in read('data/illustrations.json').values() if x['target'].startswith('/book/')]
    case_name=re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,exercise_names))+r')(?!\w)')
    cues={}
    dest, titles, toc, focus = {},{},[],[]
    for i,c in enumerate(ch,1):
        c['number']=i
        here=book_url(i)
        end=ch[i]['start'] if i<len(ch) else 9956
        for pos in range(c['start'],end):
            dest[pos]=here+'#p'+str(pos)
            titles[pos]=c['title']
        for block in c['blocks']:
            if block[0] in ('table','image'):
                continue
            n,style,runs=block
            if style.startswith('Heading'):
                text=''.join(s for s,_,_ in runs)
                focus.append([text, dest[n],c['title']])
    # The same paragraph numbers drive full-text search, bookmarks and the
    # chapter view. Keep scope notices outside the original numbered text.
    def block_html(block, in_cell=False):
        if block[0]=='image':
            name=block[1]
            is_male = (name=='image4.png')
            plate_num = 1 if is_male else 2
            subject = 'male' if is_male else 'female'
            path='/assets/book/'+name
            return f'<figure><a href="{path}"><img loading="lazy" alt="Illustrated comparison of human and Arthitean {subject} baselines" src="{path}"></a><figcaption>Plate {plate_num}. Comparative anatomy: human and Arthitean {subject} baselines (open full resolution).</figcaption></figure>'
        if block[0]=='table':
            rows=[]
            for i,r in enumerate(block[1]):
                cells=[]
                for column,cell in enumerate(r):
                    tag='td' if i and column else 'th'
                    scope=' scope="col"' if not i else ' scope="row"' if not column else ''
                    cells.append('<'+tag+scope+'>'+''.join(block_html(p,True) for p in cell)+'</'+tag+'>')
                rows.append('<tr>'+''.join(cells)+'</tr>')
            return f'<div class="scrolltable" role="region" aria-labelledby="{nearest}" tabindex="0"><table>'+''.join(rows)+'</table></div>'
        n,style,runs=block
        words=''.join(t for t,_,_ in runs)
        if (23<=n<=39 or n==47 or 7874<=n<8292 or n>=8839 or case_name.search(words)
                or re.match(r'(?i)^(invented example|worked example|illustrative case|hypothetical case|example\s*[-—:.])',words)
                or re.search(r'(?i)\b(?:fictional minor branch|invented challenger)\b',words)):
            cues[n]='Non-canon example'
        elif 7281<=n<=7294 or re.search(r'(?i)\bin (?:this|the) simulation\b',words):
            cues[n]='Simulation'
        tag={'Heading2':'h2','Heading3':'h3'}.get(style,'p')
        output=''
        for s,mark,bold in runs:
            if mark:
                output+=f'<a href="{dest[marks[mark]]}">{e(s)}</a>'
            else:
                output+='<strong>'+e(s)+'</strong>' if bold and (tag=='p' or in_cell) else e(s)
        return f'<{tag} id="p{n}">{output}</{tag}>\n'
    for c in ch:
        i=c['number']
        items=[]
        description=''
        for b in c['blocks'][1:]:
            if b[0] in ('table','image'):
                continue
            n,role,runs=b
            t=''.join(x[0] for x in runs)
            if role=='Heading2':
                items.append(('p'+str(n),section_label(t)))
            if not description and not role and len(t)>60:
                description=t[:174].rsplit(' ',1)[0]+('…' if len(t)>174 else '')
        title=c['title']
        scope='Arthitean God v75   ·   1 January 2027'
        if i in NONCANON_CHAPTERS:
            scope='Non-canon example · This is a teaching case. Its events, appointments and results do not establish imperial history.'
            description=scope
        elif i in MIXED_CHAPTERS:
            scope='Rules and non-canon examples · Imagined contests, appointments and simulations illustrate the rules. Their results apply only to the exercise.'
            description=scope
        header=hero(f'Book  /  {i:02} of {len(ch)}',title,scope,'archive-scholars')
        header=header.replace('<h1>',f'<h1 id="p{c["start"]}">')
        menu=reader_menu(items or [('p'+str(c['start']),section_label(title))],'/book/','Book contents')
        nearest='p'+str(c['start'])
        segments=[]
        for b in c['blocks'][1:]:
            if b[0] not in ('image','table') and b[1].startswith('Heading'):
                nearest='p'+str(b[0])
            segments.append(block_html(b))
        content=''.join(segments)
        content=re.sub(r'(<figure>.*?</figure>\s*<figure>.*?</figure>)',r'<div class="plate-pair">\1</div>',content,flags=re.S)
        if i not in NONCANON_CHAPTERS:
            extra='Non-canon example · These standings are invented.' if i in (2,3) else 'Non-canon example · This case illustrates the rule.'
            for ident in (23,47,5282,5416,693,762,4877,1811,3242,4090,1231,1545,1550,1609,2079,2127,4021,4137):
                marker=f'<p id="p{ident}">'
                if marker in content and f'</aside>{marker}' not in content:
                    content=content.replace(marker,f'<aside class="scope-note">{extra}</aside>'+marker)
        if i in NONCANON_CHAPTERS:
            content='<aside class="scope-note">Non-canon example · The author uses this case to explain the rules.</aside>'+content
        around=''.join(row(book_url(j),ch[j-1]['title'],'','Previous chapter' if j<i else 'Next chapter') for j in (i-1,i+1) if 0<j<=len(ch))
        emit(book_url(i),title,description or title,reader_layout(header,menu,content,'<div class="next">'+around+'</div>'),'Book','archive-scholars')
    body='<main id="content">'+hero('Full text   /   1 January 2027','Arthitean God v75','Read the complete text, follow the original cross-references or jump straight to an example.','archive-scholars')+'<div class="wide room">'
    groups={1:'Quick guides',5:'The governing rules',next(c['number'] for c in ch if c['start']==616):'World canon',next(c['number'] for c in ch if c['start']==3810):'Appendices'}
    body+=section_nav([(key(v),v) for v in groups.values()])
    for c in ch:
        i=c['number']
        if i in groups:
            body+=f'<h2 class="sub" id="{key(groups[i])}">{groups[i]}</h2>'
        notice=('<small>Non-canon example · </small>' if i in NONCANON_CHAPTERS
                else '<small>Rules &amp; non-canon examples · </small>' if i in MIXED_CHAPTERS
                else '')
        suffix=' <small>(includes baseline anatomy comparison plates)</small>' if i==56 else ''
        body+=f'<a class="chapter" href="{book_url(i)}"><small>{i:02}</small><span>{notice}{e(c["title"])}{suffix}</span><b aria-hidden="true">→</b></a>'
    emit('/book/','Arthitean God v75','Complete book with 79 chapters, tables, illustrations and cross-references.',body+'</div></main>','Book','archive-scholars')
    # A compact heading list powers suggestions without loading the Word manuscript.
    dump('data/book-headings.json',focus)
    dump('data/passage-scope.json',cues)
    return dest,titles


WINGS=['Ordinary Arthitean','Archarthitean','Lesser Deity','Greater Deity','High-Ranked Deity','True Deity','Outer Deity']


def special(slug):
    if slug=='wing-ranks':
        tiers=''.join(f'<li><span>{i} {"pair" if i==1 else "pairs"}</span><strong>{name}</strong><i aria-hidden="true">{"◆ "*i}</i></li>' for i,name in enumerate(WINGS,1))
        return f'<h2 id="wing-ladder">The seven-tier ladder</h2><ol class="tiers">{tiers}</ol>'
    if slug=='first-steps':
        return '<p><a href="/canon/arthiteans/">Arthiteans</a> have one to seven pairs of retractable black-phoenix wings. The wings reveal a person’s stage of deityhood. To find out who gives orders in the Empire, start with the clans.</p>'
    if slug=='branch-clans':
        return '<div class="pairs">'+row(route('clan-rank'),'Clan Rank','How well does the clan perform overall?')+row(route('branch-clan-rank'),'Branch Clan Rank','How well does it govern the branches beneath it?')+'</div>'
    if slug=='arthiteans':
        return '<p class="plate-link"><a href="/book/56/#p4556">View the two baseline anatomy comparison plates →</a></p>'
    if slug=='rank-eaters':
        return '<div class="three">'+''.join(row(route(s),n,'',tag) for tag,n,s in [('H1','Personal advancement','kafai'),('H2','Clan Rank','clan-rank'),('H3','Branch Clan Rank','branch-clan-rank')])+'</div>'
    return ''


def guides(items,dest,titles):
    book=read('data/book-v75.json')['chapters']
    chapter_num={book_url(c['number'] if 'number' in c else i):i for i,c in enumerate(book,1)}
    old=read('data/legacy-anchors.json')
    previous=read('scripts/guide-headings.json')
    for s in items.values():
        slug=s['slug']
        title=s['title']
        cat=s['category']
        scene=ART[cat]
        back='/canon/#'+key(cat)
        top=hero(cat,title,s['summary'],scene,link(back,'← Browse guides','back'))
        status_note = 'Current canon · Arthitean God v75'
        if slug=='mythic-extents':
            status_note = 'Legacy term & current rule · Hypertransscale is the current general measure; Mythic Feat Extent is the historical Archdeity term.'
        elif slug=='editorial-boundaries':
            status_note = 'Editorial guide · Explains which edition governs current rules versus dated Zubaida transmissions.'
        toc=[('wing-ladder','The seven-tier ladder')] if slug=='wing-ranks' else []
        copy=f'<aside class="scope-note canon-status">{e(status_note)} · <a href="/zubaida/">Compare dated transmissions</a></aside>'
        copy+=special(slug)
        ids=set(x for x,_ in toc)
        for j,sec in enumerate(s['sections']):
            ident=key(sec['heading'])
            if not ident or ident in ids:
                ident='entry-'+str(j)
            ids.add(ident)
            toc.append((ident,sec['heading']))
            copy+=f'<h2 id="{ident}">{e(sec["heading"])}</h2>'
            if slug=='mythic-extents' and j==0:
                copy+='<blockquote>“'+e(paragraph_text(book,529).split('. ',1)[1])+'”</blockquote>'
            copy+=''.join('<p>'+e(p)+'</p>' for p in sec['paragraphs'])
            # Coalesce adjacent citations for legible reading while retaining precise anchors.
            groups=defaultdict(list)
            for n in sorted(set(sec['refs'])):
                groups[chapter_num[dest[n].split('#')[0]]].append(n)
            refs=[]
            for ch,ns in groups.items():
                for n in ns:
                    refs.append(f'<a href="{dest[n]}" title="{e(titles[n])}, passage {n}" aria-label="Chapter {ch}, passage {n}">¶{n}</a>')
            copy+='<div class="refs"><small>Source · '+e(section_label(sec['heading']))+'</small>'
            if len(refs)>4:
                copy+=' '.join(refs[:1])+f'<details><summary>{len(refs)-1} more passages</summary>'+' '.join(refs[1:])+'</details>'
            else:
                copy+=' '.join(refs)
            copy+='</div>'
        # Keep deep links into the previous eleven chapter URLs useful.
        for before,after in previous.get(slug,{}).items():
            anchor=key(before)
            near=key(after)
            if anchor and anchor not in ids and near in ids:
                marker=f'<h2 id="{near}">'
                copy=copy.replace(marker,f'<span id="{anchor}"></span>'+marker)
                ids.add(anchor)
        for n,anchor in enumerate(old.get(PATHS.get(slug,slug),[])):
            if anchor in ids:
                continue
            near=toc[min(n,len(toc)-1)][0]
            marker=f'<h2 id="{near}">'
            copy=copy.replace(marker,f'<span id="{anchor}"></span>'+marker)
        related=heading('Continue reading')+''.join(row(route(r),items[r]['title'],'',items[r]['category']) for r in s['related'])
        content=reader_layout(top,reader_menu(toc,back,cat),copy,related)
        emit(route(slug),title,s['summary'],content,'Canon',scene)
    parts='<main id="content">'+hero('Arthitean God  /  v75','The canon','Choose a subject, follow a reading path, or consult the complete text of the book.','gates')+'<div class="wide room">'
    parts+=section_nav([(key(c),c) for c in ORDER]+[('all','A–Z')])
    parts+='<div class="shortcuts">'+link(route('first-steps'),'Start with a guide →')+link('/book/','Read the full book →')+'</div>'
    basics=set(read('data/legacy-anchors.json'))
    for c in ORDER:
        parts+=f'<h2 class="sub" id="{key(c)}">{c}</h2><div class="pairs">'
        for name,item in items.items():
            if item['category']==c:
                tag='Legacy term · v75' if name=='mythic-extents' else 'Editorial guide' if name=='editorial-boundaries' else ''
                parts+=row(route(name),item['title'],item['summary'],tag).replace('class="entry"','class="entry tile"' if PATHS.get(name,name) in basics else 'class="entry"')
        parts+='</div>'
    parts+='<h2 class="sub" id="all">All guides A–Z</h2><div class="alphabet">'+''.join(link(route(i['slug']),'Wing ranks' if i['slug']=='wing-ranks' else i['title']) for i in sorted(items.values(),key=lambda x:'wing ranks' if x['slug']=='wing-ranks' else x['title'].casefold()))+'</div>'
    emit('/canon/','The canon','Read the current Arthitean God v75 guides to clans, character histories, the seven ranks and the worlds of the Empire.',parts+'</div></main>','Canon','gates')


def paragraph_text(book,n):
    for c in book:
        for b in c['blocks']:
            if b[0]==n:
                return ''.join(x[0] for x in b[2])


def home(items):
    body='''<main id="content">
<section class="hero75"><img class="landscape" src="/assets/art/arthratan-twilight-citadel.webp" width="1600" height="900" alt="" fetchpriority="high">
<div class="wide"><div class="intro75"><div class="kicker">The Arthitean Codex</div>
<h1>Arthratan<br><em>Mythology</em></h1>
<p>Enter the empire of Rhayhara. Meet its winged deities, trace the rival clans and follow the contests that shape their world.</p>
<div class="actions"><a class="primary75" href="/canon/first-steps/">Start with a guide <span>→</span></a><a class="quiet" href="/book/">Read the book</a></div>
</div></div>
</section>
<div class="wide afterhero">'''
    body+=heading('Explore the Codex','/#index','A–Z index')
    body+='<div class="pictures">'+''.join(picture(*x) for x in [
        ('/characters/','Characters','memory-empress','People of the Empire'),
        ('/clans/','Clans','throne-guardians','Houses & rivalries'),
        ('/canon/#deityhood','Deityhood','golden-ruins','Wings & titles'),
        ('/myths/','Myths','shattered-divide','Stories & trials')])+'</div>'
    body+='<div class="feature"><img loading="lazy" src="'+art('procession')+'''" alt=""><div><span class="kicker">Inside the Empire</span><h2>How can a branch outrank its parent?</h2><p>A branch can answer to another clan and still perform better overall. Clan Rank measures that performance. Branch Clan Rank measures how well a clan governs the branches beneath it.</p><a href="/canon/branch-clans/">Explore the two rankings →</a></div></div>'''
    body+=heading('Reading paths','/book/','Full text')
    body+='<div class="paths">'+''.join(row(route(s),items[s]['title'],items[s]['summary'],tag) for s,tag in [('rank-eaters','Competition'),('rhayhara','Royal family'),('five-endowments','Bloodlines')])+'</div>'
    body+='<div class="archivebar">'+link('/zubaida/','Zubaida transmissions  ↗')+link('/divine/','Divine v144  ↗')+link('/hgl/','Hypergendered Logic  ↗')+link('/library/','All collections  →')+'</div></div></main>'
    emit('/','Arthratan Mythology · The Arthitean Codex','Explore the people, clans and worlds of Arthratan Mythology, with the complete text of Arthitean God v75.',body,'Home')


def library():
    series=[
        ('Read the book',[('/book/','Arthitean God v75','All chapters, tables and worked examples.'),('/canon/','Guides by subject','Short introductions linked to the passages behind them.'),('/canon/branch-clans/','Branch clans','How authority passes from one clan to another.'),('/canon/editorial-boundaries/','How to read the records','Which edition governs a disputed rule?')]),
        ('Explore the world',[('/characters/','Characters','The imperial family, allies, rivals and adversaries.'),('/clans/','Clans','The branches, houses and officers of the Empire.'),('/myths/','Myths','Narrative accounts of trials and encounters.'),('/#atlas','Visual atlas','Explore the illustrated collections.')]),
        ('Source archives',[('/#stories','Zubaida transmissions','Open the original session and thread reader.'),('/zubaida/','Zubaida source archive','Browse all 179 source-bearing transmissions by ID.'),('/divine/','Divine v144','317 sections of the earlier edition.'),('/hgl/','Hypergendered Logic','293 pages in the original collection.')]),
        ('Research',[('/#index','A–Z site index','Look up a name, title or alternate spelling.'),('/masterpages/','Masterpages','Thematic articles and formal explanations.'),('/concepts/','Concepts','Terms and their uses across the collection.'),('/#ontology','Causal ontology','Examine causal relations and their definitions.'),('/crossscaling/','Crossscaling','Noncanonical comparisons, kept separate from the stories.'),('/chronology/','Chronology','How earlier interpretations changed.'),('/provenance/','Provenance','Source records and editorial layers.'),('/crawl/','Data and text indexes','Machine-readable records and plain text.')])]
    body='<main id="content">'+hero('All collections','Library','Find a story, open a source record or read the book from the beginning.','archive-scholars')+'<div class="wide room">'
    for title,listing in series:
        body+=heading(title)+'<div class="pairs">'+''.join(row(*a) for a in listing)+'</div>'
    emit('/library/','Library','Stories, guides, source archives and research indexes.',body+'</div></main>','Library','archive-scholars')


if __name__=='__main__':
    guides_list=read('data/canon-v75.json')['sections']
    items={i['slug']:i for i in guides_list}
    assert len(items)==len(guides_list)
    dest,titles=book_pages()
    guides(items,dest,titles)
    library()
    home(items)
    print(f'Rendered {len(items)} guides, {len(dest)} passages, home and library')

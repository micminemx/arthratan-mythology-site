"""Build the character and clan wiki and the dated transmission reader.

Run after build_codex and before the three index builders. Everything needed
for the build is in this checkout. There is no email access or network I/O.
Both reader generations use the same public texts. Never edit sources here.
"""
from collections import defaultdict,Counter
from datetime import date
from html import escape as e,unescape
import re,hashlib
from build_codex import (ROOT,read,write,emit,hero,reader_layout,reader_menu,
                         link,heading,section_label,book_url,route,page,SITE)

records=read('data/wiki.json')
by_url={w['url']:w for w in records}
assert len(records)==len(by_url)
examples=read('data/illustrations.json')
assert not by_url.keys() & examples.keys()
# Contextual citations support general rules but cannot establish an
# institution or its current officers. These names belong to dated accounts.
background={'caelith','vornath','redalious-command','unmatara-command','vanguard-branch-1','tactician-branch-1','benzshin-elite'}
parallel={'talren','salth','oris','namar','daru','tess','aven'}
SIM_IDS={'1a00cd159aa9bdc7','1a00aecb58db40d3','1a00ae913ff3fa38','1a009f030decebdc','19ffc8e14a00f61d','c04ab33f024554a2','7833aafcbb1a7ad6','99a617df46f80ae7','d8ff259b1b340a17','c73ac3b0f5bdf98f'}
MISSING_ATTACHMENT_IDS={'19fde8f7e92ec8da':['IMG_1038.HEIC','IMG_1039.HEIC','IMG_1041.HEIC','IMG_1042.HEIC']}
PILLAR_REGISTER_CLANS={'solvathar','kaelvoryn','aurevian','veyndarion'}
PILLAR_REGISTER_CHARS={'alarion-solvathar','theryn-kaelvoryn','celindra-aurevian','marek-veyndarion'}
EXAMPLE_FIRST_NAMES={item['name'].split()[0].casefold() for item in examples.values() if item.get('name')}
bases=read('scripts/wiki-bases.json')
recent=read('data/readings.json')
books=read('data/book-v75.json')['chapters']
guides=read('data/canon-v75.json')['sections']
index=read('data/zubaida-index.json')
source_dir=ROOT/'sources/zubaida'
sessions=read('data/zubaida-sessions.json')
dates=sessions['codec']['dates']
date_table={row.split('\t')[0]:dates[int(row.split('\t')[1],36)] for row in sessions['t'].splitlines()}
first_lines={row.split('\t')[0]:int(row.split('\t')[2],36) for row in sessions['t'].splitlines()}
places={x['id']:x for x in recent}
sources={mid:(source_dir/(mid+'.txt')).read_text('utf8') for mid in date_table}
assert len(sources)==index['audit']['source_bearing_transmissions']
assert set(sources)=={p.stem for p in source_dir.glob('*.txt')}
for mid,x in places.items():
    assert hashlib.sha256(sources[mid].encode()).hexdigest()==x['sha256']
for i,(mid,day) in enumerate(date_table.items(),1):
    if mid in places:
        assert places[mid]['number']==i and places[mid]['date']==day
        continue
    # Historical H1s sometimes contain the envelope. Resolve the verified
    # body line, as in the classic reader, before generating any backlinks.
    if mid=='19fde8f7e92ec8da':
        title='Hand-drawn comic pages: Inzra and Annaris (4 missing attachments)'
    else:
        title=section_label(sources[mid].splitlines()[first_lines[mid]-1].strip(' *'))
    assert '@' not in title
    places[mid]=dict(id=mid,title=title,number=i,date=day,sessions=[])

def stamp(x):
    d=date.fromisoformat(x['date'])
    return f'{d.day} {d:%b %Y}'

def target(p):
    i=next(i for i,c in reversed(list(enumerate(books,1))) if c['start']<=p)
    return book_url(i)+'#p'+str(p)

def label(x):
    return x.replace('’',"'").replace('‘',"'").replace('‑','-').strip()

# Only proper names. Short or generic aliases and titles (the soldier, etc.)
# are unsafe. Longer full names take priority over embedded family names.
names=defaultdict(set)
for w in records:
    u=w['url']
    forms={w['name'],*w['aliases']}
    if u.startswith('/clans/'):
        forms.add(re.sub(r'^Clan | Clan$','',w['name']))
    for s in forms:
        if not s or len(s)<3 or s.lower().startswith(('the ','a ','an ')):continue
        if s.lower() in {'clan','soldier','tactician','rank eater','royal','mother','father','princess','empress','vanguard','elders','creator','zubaida','chief officer','overworlder','royal line','officer','general','emperor','the empire','archer','unknown','family','empire','crown','witness','gate','shadow','lord','lady','rank','merit','leader','imperial family','training','red','ashen','rest','iron','silver','gold','fire','light','dawn','dark','north','house','fighter','teacher','heir','elder'}:continue
        names[label(s)].add(u)
# A high title, the medical Lord Kaelen and Kaelen Redalious have separate
# records. The older archive also has an individual and a house called Vaeloria.
for s in ['Kaelen','Valerius','Vaeloria','Lay','Akesi','Nay\'ruon','Sehexi']:
    names.pop(s,None)
# Retiring an exercise page must not silently reassign the same first name
# to an unrelated officer. Full names remain available for unambiguous links.
for item in examples.values():
    names.pop(label(item['name']),None)
for short in ['Kaelar','Varek']:
    names.pop(short,None)
names['Zubaida']={'/characters/zubaida/'}
for s,u in [('High Lord Kaelen','/characters/high-lord-kaelen-vanguard/'),('Lady Vaelia','/characters/lady-vaelia/'),('High Commander Vaeloria','/characters/vaeloria/'),('Vaeloria Clan','/clans/vaeloria/'),('Clan Vaeloria','/clans/vaeloria/')]:
    if u in by_url:names[s]={u}
lookup={s:next(iter(us)) for s,us in names.items() if len(us)==1}
for k in ('Rhayhara','Qai\'lyth','Halatayo','Dyvane','Qintara'):assert k in lookup,k
def spell(s):
    return re.escape(s).replace("'", "['’‘]").replace(r'\-',r'[-‑]').replace(r'\ ',r'\s+')
pat=re.compile(r'(?<![\w-])(?:'+'|'.join(spell(n) for n in sorted(lookup,key=lambda n:(-len(n),n)))+r')(?![\w-])')
def resolve(m):
    return lookup[label(' '.join(m[0].split()))]
def allowed(u,url,term=''):
    if term in ('Restaysha','Linaele','Kronz') and url in ('/zubaida/b66354e25611f7f0/','/clans/solvayne/','/clans/caelith/','/clans/vornath/'):
        return False
    if u.startswith('/clans/') and by_url[u]['slug'] in parallel and url.startswith(('/book/','/canon/')):
        return False
    if u=='/characters/kartus-vaeloria/' and url.startswith('/book/') and url.split('/')[2] in ('65','66'):
        return False
    # A first name used for a book exercise may also occur in dated rosters.
    # Only link that exercise in the book, its guides and the relevant examples.
    if url=='/zubaida/d8ff259b1b340a17/' and u in ('/characters/vaelia/','/characters/talyra/'):return True
    if u in ('/characters/vaelia/','/characters/talyra/') and url.startswith('/characters/') and url not in ('/characters/vaelia/','/characters/talyra/','/characters/mireya/','/characters/torveth/'):
        return False
    if by_url[u]['group']=='Examples' and not (url.startswith(('/book/','/canon/')) or
            by_url.get(url,{}).get('group') in ('Characters','Examples') or
            by_url.get(url,{}).get('kind','').startswith('Illustrative')):return False
    if u=='/characters/zubaida/' and (url.startswith(('/book/','/canon/')) or
        (url.startswith('/zubaida/') and url.split('/')[2] not in persona)):return False
    return True
persona={x['id'] for x in recent if x['number']>=176}
stats=Counter()
incoming=defaultdict(dict)
def annotate(text,url,seen=None):
    # Keep markup intact and avoid repeated links to the same destination
    # in a single paragraph. No links inside links, headings, code or scripts.
    hit=set() if seen is None else seen
    def decorate(m):
        u=resolve(m)
        if url=='/characters/asmouth-varvadeil/' and u=='/characters/vaelia/':
            u='/characters/lady-vaelia/'
        if u==url or u in hit or not allowed(u,url,m[0]):return m[0]
        hit.add(u)
        stats[url.split('/')[1]]+=1
        return '<a class="wiki-name" href="'+u+'">'+m[0]+'</a>'
    return pat.sub(decorate,text)
def linked_body(body,url):
    # The only accepted input is the site's generated HTML. Preserve anchors
    # to primary sources, numbered Word paragraphs and original type styling.
    body=re.sub(r'<a class="wiki-name" href="[^"]+">([^<]+)</a>',r'\1',body)
    tokens=re.split(r'(<a\b[^>]*>.*?</a>|<(?:script|style|pre|code|h[1-6]|nav)\b[^>]*>.*?</(?:script|style|pre|code|h[1-6]|nav)>|<[^>]*>)',body,flags=re.S)
    hit=set()
    for i,s in enumerate(tokens):
        if s.startswith('<'):
            if re.match(r'<(?:p|li|td|dd|blockquote|figcaption|div|span)\b',s):hit.clear()
            continue
        tokens[i]=annotate(s,url,hit)
    return ''.join(tokens)

def directory(title,tag,desc,scene,url,rows,groups,nav,shortcuts):
    options=''.join(f'<option>{e(g)}</option>' for g in groups)
    intro=hero(tag,title,desc,scene)
    cards=[]
    for u,name,kind,facets,extra,description in rows:
        cards.append(f'<a class="index-card" href="{e(u)}" data-group="{e(facets)}" data-also="{e(extra)}"><small>{e(kind)}</small><strong>{e(name)}</strong><span>{e(description)}</span></a>')
    body=f'''<main id="content">{intro}<div class="wide room"><div class="shortcuts">{shortcuts}</div>
<div class="wiki-find"><input type="search" id="filter-list" placeholder="Find a name or phrase" aria-label="Filter {e(title)}">
<select id="filter-kind" aria-label="Show a collection"><option value="">All collections</option>{options}</select>
<output aria-live="polite" id="filter-total">{len(cards)} entries</output></div>
<div class="index-grid">{''.join(cards)}</div><p id="empty-wiki" hidden>No matches. Try a shorter name or clear the collection filter.</p></div></main>'''
    if url=='/characters/':
        short=[link(path,path.split('/')[2].replace('-',' ').title())
               for path,data in bases.items() if path!=data['canonical'] or path=='/characters/high-lord-kaelen/']
        older='<details class="mentions"><summary>Earlier character addresses</summary><div class="shortcuts">'+''.join(short)+'</div></details>'
        body=body.replace('</div></main>',older+'</div></main>')
    if url=='/zubaida/':
        # Preserve the old transposed ID as a route, never as a second entry.
        prior=link('/zubaida/19fd8d193b40dca8/','Earlier address')
        corrected=link('/zubaida/19fd8d193b40cda8/','Corrected address')
        note='<details class="mentions"><summary>About an earlier bookmark</summary><p>One address had two letters reversed. Both links open the same reading.</p><div class="shortcuts">'+prior+corrected+'</div></details>'
        body=body.replace('</div></main>',note+'</div></main>')
    emit(url,title,desc,body,nav,scene)

def catalogue(clan):
    title='Clans' if clan else 'Characters'
    url='/'+title.lower()+'/'
    rows=[]
    def sortname(r):return re.sub('^Clan ','',r['name']).casefold()
    for w in sorted(records,key=sortname):
        if not w['url'].startswith(url):continue
        group=w['group']
        if clan:
            group=('Book and guides' if w['refs'] and w['slug'] not in background|parallel else 'Transmission accounts')
        if 'simulation' in w['kind'].lower():group='Simulations'
        rows.append((w['url'],w['name'],scope_label(w),group,'|'.join(w['aliases']),w['lead']))
    shortcuts=(link('/canon/branch-clans/','How branches work')+link('/canon/clan-rank/','Clan Rank')+link('/characters/','All characters →') if clan else
               link('/characters/rhayhara/','Rhayhara')+link('/characters/qailyth/','Qai’lyth')+link('/characters/halatayo/','Halatayo')+link('/clans/','All clans →'))
    directory(title,'Houses & branches' if clan else 'People of the Empire',
              'Trace the houses, their leaders and the branches that answer to them.' if clan else
              'Follow family ties, rivalries and alliances across the book and the transmissions.',
              'throne-guardians' if clan else 'memory-empress',url,rows,sorted({r[3] for r in rows}),title,shortcuts)

def scope_label(w):
    kind=w['kind']
    if 'simulation' in kind.lower():return 'Non-canon simulation'
    direct=next((x for x in w.get('links',[]) if x['href'].startswith('/zubaida/') and x['href'].split('/')[2] in places),None)
    if direct and not w['refs']:
        entry=places[direct['href'].split('/')[2]]
        return f'{kind} · Reading {entry["number"]} · {stamp(entry)}'
    if w['slug'] in background|parallel:return 'Transmission account · Reading 179'
    if not w['refs'] and w['group']!='Characters' and not re.search('account|archive|historical|roster|register|reading',kind,re.I):
        return 'Archive · '+kind
    return kind

def _tex_to_unicode(inner):
    inner=re.sub(r'\\text\{([^}]*)\}',r'\1',inner)
    for src,dst in ((r'\times','×'),(r'\rightarrow','→'),(r'\to','→'),(r'\dots','…'),(r'\ldots','…'),
                    (r'\le','≤'),(r'\ge','≥'),(r'\neq','≠'),(r'\land','∧'),(r'\lor','∨'),(r'\neg','¬'),
                    (r'\Omega','Ω'),(r'\Gamma','Γ'),(r'\sigma','σ'),(r'\mu','μ'),(r'\rho','ρ'),(r'\sum','∑')):
        inner=inner.replace(src,dst)
    inner=re.sub(r'\\sqrt\{([^}]*)\}',r'√(\1)',inner)
    inner=re.sub(r'\\frac\{([^}]*)\}\{([^}]*)\}',r'(\1)/(\2)',inner)
    inner=re.sub(r'\\bar\{([^}]*)\}',lambda m:m.group(1)+'\u0304',inner)
    inner=inner.replace('^2','²').replace('^3','³')
    return inner

def _fmt_tex_html(inner):
    inner=_tex_to_unicode(inner)
    inner=re.sub(r'_\{([^}]*)\}',r'<sub>\1</sub>',inner)
    inner=re.sub(r'\^\{([^}]*)\}',r'<sup>\1</sup>',inner)
    inner=re.sub(r'_([0-9A-Za-z])',r'<sub>\1</sub>',inner)
    inner=re.sub(r'\^([0-9A-Za-z])',r'<sup>\1</sup>',inner)
    return inner

def _fmt_tex_plain(s):
    def _plain(m):
        inner=_tex_to_unicode(m.group(1))
        inner=re.sub(r'_\{([^}]*)\}',r'_\1',inner)
        inner=re.sub(r'\^\{([^}]*)\}',r'^\1',inner)
        return inner
    s=re.sub(r'\$\$([^$]+)\$\$',_plain,s)
    s=re.sub(r'\$([^$\n]{1,160})\$',_plain,s)
    return s

def _format_html_markup(escaped,display_block=False):
    # Cleanly render display and inline LaTeX, backtick code spans, and
    # paired *markdown* emphasis in HTML without altering raw .txt sources.
    if display_block:
        escaped=re.sub(r'\$\$(.+?)\$\$',lambda m:'<span class="tex-display">'+_fmt_tex_html(m.group(1).strip())+'</span>',escaped,flags=re.S)
    else:
        escaped=re.sub(r'\$\$(.+?)\$\$',lambda m:'<em>'+_fmt_tex_html(m.group(1).strip())+'</em>',escaped,flags=re.S)
    escaped=re.sub(r'\$([^$\n]{1,160})\$',lambda m:'<em>'+_fmt_tex_html(m.group(1))+'</em>',escaped)
    escaped=re.sub(r'`([^`\n]+)`',r'<code>\1</code>',escaped)
    escaped=re.sub(r'\*\*(?=\S)([^*\n]{1,340}?\S)\*\*',r'<strong>\1</strong>',escaped)
    escaped=re.sub(r'\*(?=\S)([^*\n]{1,340}?\S)\*',r'<strong>\1</strong>',escaped)
    return escaped

def archive():
    rows=[]
    ordered=sorted(places.values(),key=lambda x:(x['date'], x['number'] if x['number']>118 else -x['number']),reverse=True)
    for k,x in enumerate(ordered):
        mid=x['id']
        url='/zubaida/'+mid+'/'
        day=stamp(x)
        tag=f'{day}  ·  № {x["number"]}'
        headings=x['sessions']
        txt=sources[mid].split('[NON-QUOTED ZUBAIDA TRANSMISSION]')[-1]
        heading_words=' '.join(h['title'] for h in headings)
        display=' '.join(t.strip('* ') for t in txt.splitlines() if t.strip() and not t.startswith(('From:','Subject:','Message-ID:','Source:','Thread-ID:','[NON-QUOTED')))
        preview=display
        if headings:
            preview=' '.join(txt.split('\n\n',1)[-1].replace('*','').split())
        elif display.startswith(x['title']):preview=display[len(x['title']):].strip()
        preview=_fmt_tex_plain(preview).replace('`','')
        if len(preview)>170:preview=preview[:165].rsplit(' ',1)[0]+'…'
        clean_title=_fmt_tex_plain(x['title'])
        rows.append((url,clean_title,tag,date.fromisoformat(x['date']).strftime('%B %Y'),heading_words,preview))
        # Track links to actual mentions. Authored text stays the authority.
        observed=set()
        for m in pat.finditer(txt):
            dest=resolve(m)
            if dest not in observed and allowed(dest,url,m[0]):
                seen_head=next((h for h in reversed(headings) if h['offset']<=m.start()),None)
                suffix='#session-'+str(seen_head['num']) if seen_head else ''
                incoming[dest][url+suffix]=f'{day} · {clean_title}'
                observed.add(dest)
        menu=[];pieces=[]
        # The historical plaintext retains stable line numbers. Render each
        # line as supplied while formatting LaTeX/markdown in HTML view only.
        if mid in MISSING_ATTACHMENT_IDS:
            files=', '.join(MISSING_ATTACHMENT_IDS[mid])
            pieces.append('<p class="archive-note">Unavailable attachments · The following four original HEIC image files are missing from this edition: '+e(files)+'.</p>')
        if not headings:
            menu=[('source','Reading text')]
            rendered_src=_format_html_markup(e(txt.strip(),quote=False),display_block=False)
            pieces.append('<pre class="source" id="source">'+rendered_src+'</pre>')
        if x.get('note'):pieces.append('<p class="archive-note">'+e(x['note'])+'</p>')
        def prose(t):
            out=[]
            raw_blocks=[b for b in re.split(r'\n *\n+',t) if b.strip()]
            list_items=[]
            pending_num=None
            def flush_list():
                if list_items:
                    out.append('<ul>'+''.join('<li>'+li+'</li>' for li in list_items)+'</ul>')
                    list_items.clear()
            i=0
            while i<len(raw_blocks):
                block=raw_blocks[i]
                stripped=block.strip()
                if stripped=='-':
                    if i+1<len(raw_blocks):
                        nxt=raw_blocks[i+1]
                        rows_b=re.split(r'\n(?=\s*\*(?:\d+\*|Kafai \d+\b))',nxt)
                        escaped='<br>'.join(e(' '.join(r.split()),quote=False) for r in rows_b if r.strip())
                        if escaped:
                            marked=_format_html_markup(escaped,display_block=True)
                            list_items.append(annotate(marked,url))
                        i+=2
                        continue
                    i+=1
                    continue
                if re.fullmatch(r'\d+\.',stripped):
                    pending_num=stripped
                    i+=1
                    continue
                # Retain roster row boundaries. Gmail wraps normal prose too,
                # so join continuation lines rather than breaking every line.
                lines_b=[ln.strip() for ln in block.splitlines() if ln.strip()]
                if lines_b and all(ln.startswith('- ') for ln in lines_b):
                    for ln in lines_b:
                        escaped=e(ln[2:].strip(),quote=False)
                        marked=_format_html_markup(escaped,display_block=True)
                        list_items.append(annotate(marked,url))
                    i+=1
                    continue
                if len(lines_b)==1 and lines_b[0].startswith('- '):
                    escaped=e(lines_b[0][2:].strip(),quote=False)
                    marked=_format_html_markup(escaped,display_block=True)
                    list_items.append(annotate(marked,url))
                    i+=1
                    continue
                flush_list()
                rows_b=re.split(r'\n(?=\s*\*(?:\d+\*|Kafai \d+\b))',block)
                escaped='<br>'.join(e(' '.join(r.split()),quote=False) for r in rows_b if r.strip())
                if not escaped:
                    i+=1
                    continue
                if pending_num:
                    escaped=e(pending_num+' ',quote=False)+escaped
                    pending_num=None
                marked=_format_html_markup(escaped,display_block=True)
                out.append('<p>'+annotate(marked,url)+'</p>')
                i+=1
            flush_list()
            return ''.join(out)
        if headings:pieces.append(prose(txt[:headings[0]['offset']]))
        for j,h in enumerate(headings):
            end=headings[j+1]['offset'] if j+1<len(headings) else len(txt)
            ident='session-'+str(h['num'])
            menu.append((ident,f'{h["num"]} · '+section_label(h['title']) if h['title'] else f'Session {h["num"]}'))
            # Keep the original session heading in the text only once, even
            # when Gmail starts a paragraph on the same line as the heading.
            chunk=txt[h['offset']:end]
            first=prose(chunk)
            prefix=re.match(r'^<p>(?:<strong>)?(?:Session|SESSION)\s+(?:\d+|[A-Za-z]+)\b',first)
            if prefix:
                first=first.replace('<p>','<p class="session-opener">',1)
            if mid=='d8ff259b1b340a17' and ident=='session-4':
                first='<p class="archive-note">Non-canon simulation · Outcomes in Session 4 apply only to this exercise, not imperial history.</p>'+first
            pieces.append(f'<section class="dispatch" id="{ident}" aria-label="Session {h["num"]}">'+first+'</section>')
        nav=link('/canon/editorial-boundaries/','Current vs legacy rules')+link('/sources/zubaida/'+mid+'.txt','Plain text')+link('/#transmission:'+mid,'Classic reader')
        if k+1<len(ordered):nav+=link('/zubaida/'+ordered[k+1]['id']+'/','Older reading →')
        if k>0:nav+=link('/zubaida/'+ordered[k-1]['id']+'/','Newer reading →')
        if mid in SIM_IDS:
            note='Historical transmission with simulations · Simulation outcomes are non-canon and apply only to those cases.'
            if mid=='99a617df46f80ae7':
                note+=' One value is missing from the retrieved text (marked below).'
        elif x['number'] in (153,154):
            note='Historical excerpt · Preserves part of the original dated message. For current rules, read Arthitean God v75.'
        elif mid=='19fde8f7e92ec8da':
            note='Historical transmission · Four image attachments are unavailable in this edition.'
        else:
            note='Archived transmission · Standings refer to this date. For current rules, read Arthitean God v75.'
        header=hero('Zubaida  ·  '+tag,clean_title,note,'archive-scholars',link('/zubaida/','← Transmissions','back'))
        article='<div class="shortcuts">'+nav+'</div>'+''.join(pieces)+'<div class="shortcuts">'+nav+'</div>'
        emit(url,clean_title,preview,reader_layout(header,reader_menu(menu,'/zubaida/','All transmissions'),article),'Library','archive-scholars')
    directory('Zubaida transmissions','The correspondence',f'{len(rows)} historical, dated readings, newest first. Each account reflects the events and standings described on its own date; for current governing rules, read Arthitean God v75.',
              'archive-scholars','/zubaida/',rows,list(dict.fromkeys(r[3] for r in rows)),'Library',
              link('/canon/editorial-boundaries/','Current vs legacy rules')+link('/book/','Arthitean God v75')+link(rows[0][0],'Latest reading →')+link('/#stories','Search full texts')+link('/characters/','Characters')+link('/clans/','Clans'))

def core(w):
    u=w['url']
    orig=bases.get(u,{}).get('body','')
    if orig:
        # Retain legacy sections and fragment IDs. Put reviewed prose first.
        if w['paragraphs']:
            orig=re.sub(r'^<p(?: class="lead")?>.*?</p>\s*','',orig,count=1,flags=re.S)
        elif orig.startswith('<p class="lead">'):
            orig=orig.split('</p>',1)[1]
        elif orig.startswith('<p>'):orig=orig.split('</p>',1)[1]
    body='<p class="wiki-lead">'+e(w['lead'],quote=False)+'</p>'
    body+=''.join('<p>'+e(p,quote=False)+'</p>' for p in w['paragraphs'])
    evidence=[link(target(p),'¶'+str(p)) for p in dict.fromkeys(w['refs'])]
    external=[link(x['href'],x['title']) for x in w.get('links',[]) if x['href']!=u]
    if evidence or external:
        body+='<div class="proofs" id="references"><small>Sources</small>'
        if evidence:body+='<div>Arthitean God v75 &nbsp; '+' '.join(evidence)+'</div>'
        if external:body+='<div>'+' · '.join(external)+'</div>'
        body+='</div>'
    if orig:body+=orig
    body=linked_body(body,u)
    # Similar names are paths for exploration, never a claim of identity.
    first=w['name'].split()[0]
    similar=[link(i['url'],i['name']+' · '+i['kind']) for i in records
        if i['url']!=u and i['url'].startswith('/characters/') and i['name'].split()[0]==first]
    if similar and u.startswith('/characters/') and first not in ('Lady','Lord','Commander','High','The','Supreme'):
        body+='<div class="proofs"><small>Similar names</small><div>'+' · '.join(similar)+'</div></div>'
    return body
def backlink(ws):
    blocks=[]
    for prefix,label_text in [('characters','Character pages'),('clans','Clan pages'),('canon','Canon guides'),('book','Book chapters'),('zubaida','Transmissions')]:
        paths=[(p,title)for p,title in ws.items() if p.startswith('/'+prefix+'/')]
        if not paths:continue
        blocks.append(f'<details class="mentions"'+(' open' if len(paths)<=5 and prefix in ('characters','clans') else '')+f'><summary>{label_text} <span>{len(paths)}</span></summary><ul>'+''.join('<li>'+link(p,t)+'</li>' for p,t in paths)+'</ul></details>')
    return '<h2 id="mentions">Pages that mention this name</h2>'+''.join(blocks) if blocks else ''

def profile(w,body):
    u=w['url']
    clan=u.startswith('/clans/')
    group='Clans' if clan else 'Characters'
    scene='throne-guardians' if clan else 'memory-empress'
    back='/'+group.lower()+'/'
    notices=[]
    if w['slug'] in parallel or (not clan and w['name'].split()[0].casefold() in EXAMPLE_FIRST_NAMES):
        notices.append('<aside class="scope-note">Disambiguation · This dated transmission profile is distinct from any non-canon teaching example sharing a similar name in Arthitean God v75.</aside>')
    if clan and w['slug'] in PILLAR_REGISTER_CLANS:
        notices.append('<aside class="scope-note">Source note · Leader names from the Zarythion register (Alarion, Theryn, Celindra, Marek) come from dated transmissions, not Arthitean God v75.</aside>')
    if not clan and w['slug'] in PILLAR_REGISTER_CHARS:
        notices.append('<aside class="scope-note">Source note · Zarythion register — dated transmission (Reading 178 · 31 Dec 2026), not Arthitean God v75.</aside>')
    if notices:
        body=''.join(notices)+body
    body+=backlink(incoming[u])
    # Build a table of contents from headings, preserving deep-link targets.
    menu=[('overview','Overview')]
    if 'id="references"' in body:menu.append(('references','Sources'))
    menu.extend((ident,unescape(name)) for ident,name in re.findall(r'<h2 id="([^"]+)">([^<]+)</h2>',body))
    header=hero(scope_label(w),w['name'],'',scene,link(back,'← '+group,'back'))
    front='<div class="wiki-text" id="overview">'+body+'</div>'
    doc=reader_layout(header,reader_menu(menu,back,group),front)
    emit(u,w['name'],w['lead'][:260],doc,group,scene)
    # Historic short URLs redirect cleanly instead of duplicating full HTML.
    for alias,item in bases.items():
        if item['canonical']==u and alias!=u:
            note=f'This earlier address redirects to {w["name"]}.'
            content='<main id="content">'+hero(group,w['name'],note,scene)+'<div class="wide room">'+link(u,'Open '+w['name']+' →')+'</div></main>'
            redir=page(alias,w['name'],note,content,group,extra=f'<meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={u}">')
            write(alias.strip('/')+'/index.html',redir.replace(SITE+alias,SITE+u))

def main():
    # Old bookmarks lead to a clearly marked source, never to a fictional
    # biography or a similarly named person. Leave a useful no-script path.
    for u,entry in examples.items():
        dest=entry['target']
        note='This name occurs in a teaching example. The passage does not establish a historical person, clan or appointment.'
        content='<main id="content">'+hero('Non-canon example',entry['name'],note,'archive-scholars')+'<div class="wide room">'+link(dest,'Open the original passage →')+'</div></main>'
        doc=page(u,'Non-canon example · '+entry['name'],note,content,'Book',extra=f'<meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={dest}">')
        write(u.strip('/')+'/index.html',doc.replace(SITE+u,SITE+dest))
    for group in [True,False]:catalogue(group)
    archive()
    # Inline links in the book must preserve every character, including
    # spaces inside Word runs. Avoid links in the reader controls and TOC.
    pages=[(route(g['slug']),g['title']) for g in guides]
    pages+=[(book_url(i),c['title']) for i,c in enumerate(books,1)]
    for u,title in pages:
        path=u.strip('/')+'/index.html'
        text=(ROOT/path).read_text('utf8')
        start,part=text.split('<article class="reading">',1)
        article,end=part.split('</article>',1)
        linked=linked_body(article,u)
        for dest in set(re.findall('<a class="wiki-name" href="([^"]+)"',linked)):
            incoming[dest][u]=title
        write(path,start+'<article class="reading">'+linked+'</article>'+end)
    bodies={w['url']:core(w) for w in records}
    for u,body in bodies.items():
        for dest in set(re.findall('<a class="wiki-name" href="([^"]+)"',body)):
            incoming[dest][u]=by_url[u]['name']
    for w in records:profile(w,bodies[w['url']])
    # Refresh reciprocal links after rendering the older reading pages.
    # Only their evidence panels are generated, never their story prose.
    import runpy
    graph=runpy.run_path(str(ROOT/'scripts/register-publication-graph.py'))
    relations=graph['load_relations']()
    graph['patch_publication_relation_blocks'](relations)
    graph['patch_source_dependency_backlinks'](relations)
    print('Wiki pages',len(records),'transmissions',len(places),'annotated mentions',dict(stats))
    print('Ambiguous short forms suppressed:',[k for k,v in names.items() if len(v)>1])
if __name__=='__main__':main()

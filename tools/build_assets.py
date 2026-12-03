"""Build template.docx (empty body) and exemplar JSON from the reference notes.
Usage: python3 -I build_assets.py <outdir> <sanyark.docx> <other.docx>...
"""
import sys, re, json, zipfile, io, base64

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
SECTION_KEYS = [
    ('company_overview', ['company overview']),
    ('founding_team', ['founding', 'team']),
    ('funding', ['funding']),
    ('risks', ['risk']),
    ('rationale', ['rationale']),
    ('business_model', ['revenue', 'business model', 'unit economics', 'financial']),
    ('commercial', ['commercial', 'go-to-market', 'competitive', 'differentiation']),
    ('product', ['product', 'technology', 'architecture']),
    ('market', ['market']),
]

def key_for(title):
    t = title.lower()
    for k, words in SECTION_KEYS:
        if any(w in t for w in words):
            return k
    return 'other'

def split_top(body):
    out, i = [], 0
    pat = re.compile(r'<(w:p|w:tbl|w:sectPr)[ >]')
    while True:
        m = pat.search(body, i)
        if not m:
            break
        tag, start = m.group(1), m.start()
        op = re.compile(r'<%s[ >]|</%s>|<%s[^>]*/>' % (tag, tag, tag))
        depth = 0
        for mm in op.finditer(body, start):
            s = mm.group(0)
            if s.startswith('</'):
                depth -= 1
            elif not s.endswith('/>'):
                depth += 1
            if depth == 0:
                end = mm.end()
                break
        out.append(body[start:end])
        i = end
    return out

def unesc(s):
    return s.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&apos;', "'").replace('&amp;', '&')

def runs(p):
    res = []
    for r in re.findall(r'<w:r[ >].*?</w:r>', p, re.S):
        t = ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', r))
        if not t:
            continue
        b = '<w:b w:val="1"/>' in r or '<w:b/>' in r
        res.append((unesc(t), b))
    return res

def ptext(p):
    return ''.join(t for t, _ in runs(p)).strip()

def para_block(p):
    rs = runs(p)
    if not rs:
        return None
    ilvl = re.search(r'<w:ilvl w:val="(\d)"', p)
    num = re.search(r'<w:numId w:val="(\d+)"', p)
    ind = re.search(r'<w:ind w:left="(\d+)"', p)
    sub = (ilvl and ilvl.group(1) != '0') or (ind and int(ind.group(1)) >= 1440) or (num and num.group(1) == '1')
    label, text = None, ''.join(t for t, _ in rs)
    # leading bold run(s) = label
    lb = ''
    for t, b in rs:
        if b:
            lb += t
        else:
            break
    if lb.strip() and len(lb.strip()) < 120:
        rest = text[len(lb):]
        label = lb.strip()
        if label.endswith(':'):
            label = label[:-1].strip()
        rest = rest.strip()
        if rest.startswith(':'):
            rest = rest[1:].strip()
        if rest.startswith('- ') or rest.startswith('– '):
            rest = rest[2:].strip()
        text = rest
        # company name bolded at sentence start (e.g. "Sanyark Space is ...") - not a label
        if text and not lb.strip().endswith(':') and not sub and text[:1].islower():
            label, text = None, ''.join(t for t, _ in rs).strip()
    return {'kind': 'sub_bullet' if sub else 'bullet', 'label': label, 'text': text.strip() or None, 'table': None}

def table_block(t):
    rows = []
    for tr in re.findall(r'<w:tr>.*?</w:tr>', t, re.S):
        cells = ['\n'.join(x for x in (ptext(p) for p in re.findall(r'<w:p[ >].*?</w:p>', tc, re.S)) if x)
                 for tc in re.findall(r'<w:tc>.*?</w:tc>', tr, re.S)]
        rows.append(cells)
    second = re.findall(r'<w:tr>.*?</w:tr>', t, re.S)
    fcb = False
    if len(second) > 1:
        tc0 = re.findall(r'<w:tc>.*?</w:tc>', second[1], re.S)[0]
        fcb = '<w:b w:val="1"/>' in tc0
    return {'kind': 'table', 'label': None, 'text': None,
            'table': {'columns': rows[0], 'rows': rows[1:], 'first_col_bold': fcb}}

def doc_to_json(path):
    z = zipfile.ZipFile(path)
    x = z.read('word/document.xml').decode('utf8')
    body = x[x.index('<w:body>') + 8:x.index('</w:body>')]
    els = split_top(body)
    title = ptext(els[0]).split('–')[0].split('-')[0].strip()
    note = {'company_name': title, 'snapshot': {}, 'sections': []}
    cur = None
    first_table = True
    for e in els[1:]:
        if e.startswith('<w:tbl'):
            tb = table_block(e)
            if first_table and cur is None:
                first_table = False
                for r in [tb['table']['columns']] + tb['table']['rows']:
                    note['snapshot'][r[0]] = r[1] if len(r) > 1 else ''
                continue
            if cur is not None:
                cur['blocks'].append(tb)
            continue
        if e.startswith('<w:sectPr'):
            continue
        if 'w:val="Heading2"' in e or 'w:val="Heading 2"' in e:
            t = ptext(e)
            if not t:
                continue
            cur = {'key': key_for(t), 'title': t, 'blocks': []}
            note['sections'].append(cur)
            continue
        if cur is None:
            continue
        b = para_block(e)
        if b:
            cur['blocks'].append(b)
    return note

def make_template(path):
    z = zipfile.ZipFile(path)
    out = io.BytesIO()
    zo = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED)
    for item in z.infolist():
        data = z.read(item.filename)
        if item.filename == 'word/document.xml':
            x = data.decode('utf8')
            head = x[:x.index('<w:body>') + 8]
            body = x[x.index('<w:body>') + 8:x.index('</w:body>')]
            sect = split_top(body)[-1]
            data = (head + '{{BODY}}' + sect + '</w:body></w:document>').encode('utf8')
        elif item.filename == 'word/_rels/document.xml.rels':
            x = data.decode('utf8')
            x = re.sub(r'<Relationship Id="rId1\d\d"[^>]*/>', '', x)
            data = x.encode('utf8')
        zo.writestr(item, data)
    zo.close()
    return out.getvalue()

if __name__ == '__main__':
    outdir = sys.argv[1]
    tpl = make_template(sys.argv[2])
    open(outdir + '/template.docx', 'wb').write(tpl)
    open(outdir + '/template.b64', 'w').write(base64.b64encode(tpl).decode())
    ex = [doc_to_json(p) for p in sys.argv[2:]]
    km = {'sector': 'sector', 'location': 'location', 'investment ask': 'investment_ask', 'pitch deck': 'pitch_deck', 'website': 'website'}
    for n in ex:
        n['snapshot'] = {km.get(k.lower(), k): v for k, v in n['snapshot'].items()}
        for sec in n['sections']:
            sec['blocks'] = [{k: v for k, v in b.items() if v is not None} for b in sec['blocks']]
    json.dump(ex, open(outdir + '/exemplars.json', 'w'), ensure_ascii=False, indent=1)
    for n in ex:
        print(n['company_name'], n['snapshot'], [(s['key'], len(s['blocks'])) for s in n['sections']])

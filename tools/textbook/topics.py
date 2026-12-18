"""Build "Name a key term from <topic>" prompts from OpenStax chapters and sections.

Answers for a section = terms the book prints in bold there, plus key terms from elsewhere in the
same subject that the section uses at least twice and that are specific (found in under 6% of the
subject's sections). Answers are ranked by how often the subject's books mention them.
Section prompts need 12+ answers, chapter prompts 30+ (15+ when no section in the chapter qualifies). Plant, clinical and off-syllabus chapters
are skipped; exam tags come from TAGS below.

Usage: python topics.py PATH/TO/osbooks-clones  ->  writes topics.json next to this file
"""
import re, os, sys, json, xml.etree.ElementTree as ET
from collections import Counter, defaultdict

NS = {'col': 'http://cnx.rice.edu/collxml', 'md': 'http://cnx.rice.edu/mdml'}
BOOKS = {  # key: (family, display name, collection)
 'bio':   ('bio',   'Biology 2e',             'osbooks-biology-bundle/collections/biology-2e.collection.xml'),
 'ap':    ('ap',    'Anatomy & Physiology 2e', 'osbooks-anatomy-physiology/collections/anatomy-and-physiology-2e.collection.xml'),
 'micro': ('micro', 'Microbiology',           'osbooks-microbiology/collections/microbiology.collection.xml'),
 'chem':  ('chem',  'Chemistry 2e',           'osbooks-chemistry-bundle/collections/chemistry-2e.collection.xml'),
 'orgo':  ('orgo',  'Organic Chemistry',      'osbooks-organic-chemistry/collections/organic-chemistry.collection.xml'),
 'phys':  ('phys',  'College Physics 2e',     'osbooks-college-physics-bundle/collections/college-physics-2e.collection.xml'),
 'up1':   ('phys',  'University Physics Vol. 1', 'osbooks-university-physics-bundle/collections/university-physics-volume-1.collection.xml'),
 'up2':   ('phys',  'University Physics Vol. 2', 'osbooks-university-physics-bundle/collections/university-physics-volume-2.collection.xml'),
 'up3':   ('phys',  'University Physics Vol. 3', 'osbooks-university-physics-bundle/collections/university-physics-volume-3.collection.xml'),
 'psych': ('psych', 'Psychology 2e',          'osbooks-psychology/collections/psychology-2e.collection.xml'),
 'neuro': ('neuro', 'Intro to Behavioral Neuroscience', 'osbooks-neuroscience/collections/introduction-behavioral-neuroscience.collection.xml'),
 'life':  ('dev',   'Lifespan Development',   'osbooks-lifespan-development/collections/lifespan-development.collection.xml'),
 'soc':   ('soc',   'Introduction to Sociology 3e', 'osbooks-introduction-sociology/collections/introduction-sociology-3e.collection.xml'),
 'stats': ('stats', 'Introductory Statistics 2e', 'osbooks-introductory-statistics-bundle/collections/introductory-statistics-2e.collection.xml'),
}
# subject corpora used to rank answers (books pooled by subject)
SUBJ = {'bio': 'bio', 'ap': 'bio', 'micro': 'bio', 'chem': 'chem', 'orgo': 'chem', 'phys': 'phys', 'up1': 'phys',
        'up2': 'phys', 'up3': 'phys', 'psych': 'psych', 'neuro': 'psych', 'life': 'psych', 'soc': 'psych', 'stats': 'psych'}
M, D, O, A = 'm', 'd', 'o', 'a'
ALL = 'mdoa'
def rng(a, b, t): return {i: t for i in range(a, b + 1)}
# Exam tags per chapter. Missing chapter = skipped. Overrides by section title keyword in SEC_TAGS.
TAGS = {
 'bio': {**rng(1, 7, ALL), **rng(9, 22, ALL), 23: 'do', 24: 'doa', **rng(27, 29, 'do'), **rng(33, 43, ALL), **rng(44, 47, 'doa')},
 'ap': {**rng(1, 6, ALL), 7: 'a', 8: 'a', 9: 'a', 10: ALL, 11: 'a', **rng(12, 15, ALL), **rng(17, 28, ALL)},
 'micro': {2: 'doa', 3: ALL, 4: 'doa', 5: 'doa', 6: ALL, 7: ALL, 8: ALL, 9: 'doa', 10: ALL, 11: ALL, 12: ALL, 13: 'doa', 15: 'a', 16: 'a', 17: ALL, 18: ALL},
 'chem': {**rng(1, 17, ALL), 18: 'do', 19: 'do', 20: ALL, 21: ALL},
 'orgo': rng(1, 31, ALL),
 'phys': {**rng(2, 27, 'mo'), 29: 'mo', 30: 'mo', 31: 'mo'},
 'up1': rng(1, 17, 'mo'), 'up2': {**rng(1, 5, 'mo'), **rng(7, 13, 'mo'), 16: 'mo'}, 'up3': rng(1, 8, 'mo') | {10: 'mo'},
 'psych': {**rng(1, 12, 'ma'), 14: 'ma', 15: 'ma'},
 'neuro': {1: 'ma', 2: 'ma', 3: 'ma', **rng(5, 13, 'ma'), 15: 'ma', 16: 'ma', 18: 'ma', 19: 'ma'},
 'life': {**rng(1, 11, 'ma'), **rng(13, 16, 'ma')},
 'soc': rng(1, 21, 'ma'),
 'stats': {**rng(1, 9, ALL), **rng(10, 13, 'ma')},  # DAT/OAT Quantitative Reasoning covers probability & statistics
}
SEC_TAGS = [('ap', 'circulatory pathways', 'a'), ('bio', 'photosynth', ''), ('bio', 'plant', ''),
            ('micro', 'alga', ''), ('bio', 'alga', '')]
SKIP_TITLE = re.compile(r'^(introduction|key terms|summary|chapter review|review questions|preface|index|appendix|glossary)', re.I)
PLANT = re.compile(r'plant|alga|chlorophyl|chloroplast|thylakoid|photosynth|stomat|xylem|phloem|pollen|seed|flower|angiosperm|gymnosperm|'
                   r'fern|moss|bryophyt|lignin|cellulose wall|cotyledon|endosperm|carpel|stamen|petal|sepal|sporophyte|gametophyte|'
                   r'auxin|gibberellin|cytokinin|abscisic|rubisco|calvin cycle|c4|cam plant|tracheid|cambium|meristem|root hair|leaf|leaves|'
                   r'fruit|vascular plant|tuber|rhizome|grana|stroma|photosystem|plasmodesma|lichen|mycorrhiz|seaweed|kelp|diatom|'
                   r'dinoflagellate|phytoplankton|cuticle of', re.I)
CLINICAL = re.compile(r'\b(syndrome|carcinoma|therapy|drug|medication|antibiotic|treatment|diagnos|symptom|surgery)\b', re.I)

def clean(s): return re.sub(r'\s+', ' ', s).strip()
def plain(el): return clean(''.join(el.itertext())) if el is not None else ''
WORD = re.compile(r"[a-z0-9α-ω]+(?:['’-][a-z0-9]+)*")
def toks(s): return WORD.findall(s.lower())
def sing(t):
    if len(t) <= 3: return t
    if t.endswith('ies'): return t[:-3] + 'y'
    if re.search(r'(ss|us|is|sis)$', t): return t
    if re.search(r'(sses|xes|ches|shes|zes)$', t): return t[:-2]
    if t.endswith('s'): return t[:-1]
    return t
def key(name):  # dedupe key: tokens with simple plural folding
    return ' '.join(sing(t) for t in toks(name))

def chapters(base, bk):
    root = ET.parse(os.path.join(base, BOOKS[bk][2])).getroot()
    out = []
    def walk(node):
        for sc in node.findall('col:content/col:subcollection', NS) if node.tag.endswith('collection') else node.findall('col:content/col:subcollection', NS):
            mods = [m.get('document') for m in sc.findall('col:content/col:module', NS)]
            if mods: out.append((sc.find('md:title', NS).text.strip(), mods))
            else: walk(sc)
    walk(root)
    return out

def read_module(base, bk, mid):
    f = os.path.join(base, BOOKS[bk][2].split('/')[0], 'modules', mid, 'index.cnxml')
    if not os.path.exists(f): return None
    raw = open(f, encoding='utf-8').read()
    title = clean(re.sub(r'<[^>]+>', '', (re.findall(r'<title>(.*?)</title>', raw, re.S) or [''])[0]))
    body = re.sub(r'<(m:math|math)[^>]*>.*?</\1>', ' ', raw, flags=re.S)
    terms = []
    for z in re.findall(r'<term[^>]*>(.*?)</term>', body, re.S):
        z = clean(re.sub(r'<[^>]+>', '', z)).strip(' .,:;')
        if z: terms.append(z)
    text = clean(re.sub(r'<[^>]+>', ' ', body))
    return title, terms, text

def split_alias(t):
    """'adenosine triphosphate (ATP)' -> ['adenosine triphosphate','ATP']"""
    t = re.sub(r'^(a|an|the)\s+', '', t.strip(), flags=re.I)
    t = re.sub(r'\s*\([a-z]+(-[a-z]+)+\)', '', t)  # pronunciation guides like (a-sil)
    m = re.match(r'^(.*?)\s*\(([^()]{1,25})\)\s*$', t)
    names = [m.group(1), m.group(2)] if m else [t]
    out = []
    for n in names:
        for p in re.split(r'\s+(?:or|/)\s+|;', n):
            p = p.strip(' ,.')
            if p and p.lower() not in [o.lower() for o in out]: out.append(p)
    return out

def good_term(t):
    w = toks(t)
    if not re.match(r'^[A-Za-z]', t) or re.search(r'[,;]|\b(or|and)$|\d\)|[′=]', t): return False
    if not w or len(w) > 5 or len(t) > 45: return False
    if all(x.isdigit() for x in w): return False
    if len(t) < 3 and not t.isupper(): return False
    if PLANT.search(t) or CLINICAL.search(t): return False
    return True

def ngrams(ws, n=5):
    for i in range(len(ws)):
        for k in range(1, n + 1):
            if i + k <= len(ws): yield ' '.join(ws[i:i + k])

# Relevance trims (applied to prompt titles after building)
DROP = re.compile(r'treatment of viral|bacterial diseases in humans|diseases, disorders, and injuries|drugs that affect|diseases associated|'
                  r'gene therapy|pharmaceutical|clinical|susceptibility to psych|tissue injury|brain disorders|health risks|'
                  r'medical applications|household wiring|superconduct|einstein|relativi|maxwell|rlc|ac circuits|inductance|'
                  r'quantum mechanics|wave functions|particle in a box|tunneling|condensed matter|products of vectors|carnot|'
                  r'lasers|particle physics|frontiers|nature of science|history of psychology|careers', re.I)
LIFE_KEEP = re.compile(r'theor|cognit|language|temperament|attachment|identity|self|emotional development|memory|physical aging|'
                       r'puberty|prenatal|genetics and environment|themes of development|meaning of aging|sensory development|death', re.I)
def keep(p):
    if DROP.search(p['p']): return False
    if p['s'] == 'dev': return 'chapter' not in p['p'] and bool(LIFE_KEEP.search(p['p']))
    return True

MIN_SEC = int(os.environ.get('MIN_SEC', 12))
def main(base):
    secs = []  # dict(book, ch, chtitle, sec, title, terms, text, tags)
    for bk in BOOKS:
        for ci, (ct, mods) in enumerate(chapters(base, bk), 1):
            tag = TAGS.get(bk, {}).get(ci)
            if not tag or PLANT.search(ct): continue
            si = 0
            for mid in mods:
                r = read_module(base, bk, mid)
                if not r: continue
                title, terms, text = r
                if SKIP_TITLE.match(title):
                    if title.lower().startswith('introduction'):
                        secs.append(dict(book=bk, ch=ci, cht=ct, sec=0, title=title, terms=terms, text=text, tags=tag, intro=True))
                    continue
                si += 1
                t2 = tag
                for b, kw, tg in SEC_TAGS:
                    if b == bk and kw in title.lower(): t2 = tg
                if not t2: continue
                secs.append(dict(book=bk, ch=ci, cht=ct, sec=si, title=title, terms=terms, text=text, tags=t2, intro=False))
    print('sections', len(secs), file=sys.stderr)
    # vocabulary per subject: every bold term (aliases split)
    vocab = defaultdict(dict)  # subj -> key -> [display names]
    for s in secs:
        for t in s['terms']:
            al = [a for a in split_alias(t) if good_term(a)]
            if al: vocab[SUBJ[s['book']]].setdefault(key(al[0]), al)
    # token n-gram sets per section; document frequency; corpus counts
    alias_keys = defaultdict(dict)  # subj -> alias tokens string -> vocab key
    for sj, V in vocab.items():
        for k, al in V.items():
            for a in al:
                tk = ' '.join(toks(a))
                if tk and (len(tk) > 3 or a.isupper()): alias_keys[sj].setdefault(tk, k)
    count = defaultdict(Counter); df = defaultdict(Counter); nsec = Counter()
    for s in secs:
        sj = SUBJ[s['book']]; AK = alias_keys[sj]; c = Counter()
        for g in ngrams(toks(s['text'])):
            k = AK.get(g)
            if k: c[k] += 1
        s['hits'] = c; count[sj].update(c); df[sj].update(c.keys()); nsec[sj] += 1
    def own_keys(group):
        ks = []
        for s in group:
            for t in s['terms']:
                al = [a for a in split_alias(t) if good_term(a)]
                if al: ks.append(key(al[0]))
        return list(dict.fromkeys(ks))
    def answers_for(group, pool=()):
        sj = SUBJ[group[0]['book']]; V = vocab[sj]; own = []; hits = Counter()
        for s in group:
            for t in s['terms']:
                al = [a for a in split_alias(t) if good_term(a)]
                if al: own.append(key(al[0]))
            hits.update(s['hits'])
        keys = list(dict.fromkeys(own))
        lim = max(3, 0.04 * nsec[sj])
        for k, n in hits.items():  # key terms bolded elsewhere in the same chapter, used here at least twice
            if n >= 2 and k in pool and df[sj][k] <= 0.15 * nsec[sj] and k not in keys: keys.append(k)
        ans = [V[k] for k in keys if k in V]
        ans.sort(key=lambda al: -count[sj][key(al[0])])
        return [[a[0][:1].upper() + a[0][1:] if not a[0][:2].isupper() else a[0]] + a[1:] for a in ans]
    out = []
    bych = defaultdict(list)
    for s in secs: bych[(s['book'], s['ch'])].append(s)
    seen_titles = {}
    for (bk, ci), group in bych.items():
        fam, bname, _ = BOOKS[bk]
        body = [s for s in group if not s['intro']]
        tags = ''.join(sorted(set(''.join(s['tags'] for s in body)), key='mdoa'.index))
        if not body: continue
        pool = set(own_keys(group)); ch_ans = answers_for(group)
        cht = group[0]['cht']
        n_sec_ok = sum(len(answers_for([x], pool)) >= 15 for x in body)
        if len(body) > 1 and (len(ch_ans) >= 30 or (n_sec_ok == 0 and len(ch_ans) >= 15)):
            out.append(dict(id=f'{bk}{ci}', e=tags, s=fam, p=f'Name a key term from the chapter “{cht}”',
                            n=f'OpenStax {bname}, chapter {ci}', A=ch_ans))
        for s in body:
            a = answers_for([s], pool)
            if len(a) < MIN_SEC: continue
            tk = key(s['title'])
            if tk in seen_titles and SUBJ[bk] == seen_titles[tk]: continue
            seen_titles[tk] = SUBJ[bk]
            out.append(dict(id=f'{bk}{ci}_{s["sec"]}', e=s['tags'], s=fam, p=f'Name a key term from “{s["title"]}”',
                            n=f'OpenStax {bname}, section {ci}.{s["sec"]}', A=a))
    out = [p for p in out if keep(p)]
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'topics.json'), 'w'), ensure_ascii=False)
    per = Counter(); fams = Counter()
    for p in out:
        for e in p['e']: per[e] += 1
        fams[p['s']] += 1
    print('topic prompts', len(out), 'per exam', dict(per), 'by family', dict(fams), file=sys.stderr)

if __name__ == '__main__':
    main(sys.argv[1])

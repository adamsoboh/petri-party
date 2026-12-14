"""Petri Party question-bank generator.

Builds "name a ___" prompts from public data (mostly Wikidata), keeping only prompts with
30+ valid answers. Each answer pool is sliced by facts in the data (taxonomy, functional
groups, elements, enzyme classes, biological processes, anatomy, units...). Rarity is ranked
by popularity (number of Wikipedia language editions covering the item).

Output (in out/):
  bank.js     window.PP_BANK = {v, built, A: [answers], P: [prompts]}
  report.txt  counts per exam/family, samples, dropped prompts

Exam tags: m = MCAT, d = DAT, o = OAT, a = PA-CAT.
"""
import os, re, sys, json, time, unicodedata, collections, random
sys.path.insert(0, os.path.dirname(__file__))
from wd import sparql, log, qid, chunks

OUT = 'out'
os.makedirs(OUT, exist_ok=True)
MIN_ANSWERS = 30
REPORT = []

def rep(*a):
    s = ' '.join(str(x) for x in a)
    REPORT.append(s)
    log(s)

# ---------------------------------------------------------------- answers registry
class Bank:
    def __init__(self):
        self.answers = {}      # key -> {name, aliases:set, pop}
        self.prompts = []      # dicts
    def answer(self, key, name, aliases=(), pop=0):
        a = self.answers.get(key)
        if not a:
            a = self.answers[key] = {'name': clean(name), 'aliases': set(), 'pop': pop}
        a['pop'] = max(a['pop'], pop)
        for x in aliases:
            x = clean(x)
            if x and x.lower() != a['name'].lower():
                a['aliases'].add(x)
        return key
    def prompt(self, fam, exams, subj, text, members, note=''):
        members = [m for m in dict.fromkeys(members) if m in self.answers]
        self.prompts.append({'f': fam, 'e': exams, 's': subj, 'p': text, 'n': note, 'm': members})

B = Bank()

BAD_WORDS = re.compile(r'\b(suicid\w*|sex\w*|porn\w*|rape|nazi|penis|vagina|anal|orgasm|erotic\w*|incest)\b', re.I)

def clean(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFC', str(s)).replace('|', '/').replace('\n', ' ').strip()
    s = re.sub(r'\s+', ' ', s)
    if len(s) > 70 or re.fullmatch(r'[\d\W_]+', s) or s.startswith('Q') and s[1:].isdigit():
        return ''
    return s

def num(x, d=0):
    try:
        return int(float(x))
    except Exception:
        return d

def cap1(s):
    return s[:1].upper() + s[1:] if s else s

# ---------------------------------------------------------------- 1. taxonomy
KINGDOM_WORD = {
    'Q729': ('animal', 'tax-animal'), 'Q756': ('plant', 'tax-plant'), 'Q764': ('fungus', 'tax-other'),
    'Q10876': ('bacterium', 'tax-other'), 'Q10872': ('archaeon', 'tax-other'),
}
RANK_OK = {  # rank item -> label used in prompts
    'Q36732': 'kingdom', 'Q38348': 'phylum', 'Q37517': 'class', 'Q36602': 'order',
    'Q35409': 'family', 'Q164280': 'subfamily',
    'Q5867959': 'suborder', 'Q5867051': 'subclass', 'Q2136103': 'superfamily',
    'Q2752679': 'infraorder', 'Q2361851': 'infraclass', 'Q3150876': 'subphylum',
    'Q3965313': 'realm',
}
SPECIES = 'Q7432'
VIRUS_REALMS = {'Riboviria', 'Duplodnaviria', 'Monodnaviria', 'Varidnaviria', 'Adnaviria', 'Ribozyviria', 'Singelaviria'}

def taxonomy(min_sl):
    rep(f'== Taxonomy (species in {min_sl}+ Wikipedia languages)')
    from wd import sparql_tsv
    ranks = ' '.join('wd:' + r for r in RANK_OK)
    base = f'?t wdt:P105 wd:{SPECIES}; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})'
    sp = {}
    for t, sl, name, lab in sparql_tsv(f'''SELECT ?t ?sl ?name ?lab WHERE {{ {base} ?t wdt:P225 ?name.
        OPTIONAL {{ ?t rdfs:label ?lab FILTER(lang(?lab)="en") }} }}'''):
        if t not in sp:
            sp[t] = {'name': name, 'sl': num(sl), 'lab': lab}
        elif lab and not sp[t]['lab']:
            sp[t]['lab'] = lab
    rep(f'  species: {len(sp)}')
    cn = collections.defaultdict(set)
    for t, c in sparql_tsv(f'SELECT ?t ?c WHERE {{ {base} ?t wdt:P1843 ?c FILTER(lang(?c)="en") }}'):
        cn[t].add(c)
    anc = collections.defaultdict(set)
    for t, a in sparql_tsv(f'''SELECT DISTINCT ?t ?anc WHERE {{ {base} ?t wdt:P171+ ?anc.
        ?anc wdt:P105 ?rank. VALUES ?rank {{ {ranks} }} }}'''):
        anc[t].add(a)
    nodes = {}
    for a, rank, name, lab in sparql_tsv(f'''SELECT DISTINCT ?anc ?rank ?name ?lab WHERE {{ {base} ?t wdt:P171+ ?anc.
        ?anc wdt:P105 ?rank. VALUES ?rank {{ {ranks} }} OPTIONAL {{ ?anc wdt:P225 ?name }}
        OPTIONAL {{ ?anc rdfs:label ?lab FILTER(lang(?lab)="en") }} }}'''):
        n = nodes.setdefault(a, {'rank': rank, 'name': name, 'lab': lab})
        n['name'] = n['name'] or name
        n['lab'] = n['lab'] or lab
    rep(f'  ancestor nodes: {len(nodes)}')
    groups = collections.defaultdict(list)
    for t, s in sp.items():
        a = anc.get(t, set())
        kingdom = next((k for k in KINGDOM_WORD if k in a), None)
        is_virus = not kingdom and any(nodes.get(x, {}).get('name') in VIRUS_REALMS for x in a)
        if not kingdom and not is_virus:
            continue
        word, fam = ('virus', 'tax-other') if is_virus else KINGDOM_WORD[kingdom]
        lab = s['lab'] if s['lab'] and s['lab'].lower() != s['name'].lower() else ''
        common = sorted(cn.get(t, ()), key=len)
        name = cap1(lab) if lab else cap1(common[0]) if common else s['name']
        if BAD_WORDS.search(name):
            continue
        key = 'tx:' + t
        B.answer(key, name, {s['name']} | cn.get(t, set()), s['sl'])
        groups[('KINGDOM', kingdom or 'virus')].append(key)
        for x in a:
            n = nodes.get(x)
            if n and n['rank'] in RANK_OK and n['rank'] != 'Q36732':
                groups[(x, word, fam)].append(key)
    made = 0
    for k, mem in groups.items():
        if len(mem) < MIN_ANSWERS:
            continue
        if k[0] == 'KINGDOM':
            kw = k[1]
            word, fam = ('virus', 'tax-other') if kw == 'virus' else KINGDOM_WORD[kw]
            B.prompt(fam, 'mdoa', 'Biology', f'Name {an(word)} {word} species', mem,
                     'Any species counts. Common or scientific names both work.')
            made += 1
            continue
        x, word, fam = k
        n = nodes[x]
        rank = RANK_OK[n['rank']]
        sci = n['name'] or n['lab']
        if not sci or rank == 'clade' and not n['lab']:
            continue
        common = n['lab'] if n['lab'] and n['lab'].lower() != sci.lower() else ''
        text = f'Name {an(word)} {word} in the {rank} {sci}' + (f' ({common})' if common else '')
        B.prompt(fam, 'mdoa', 'Biology', text, mem, 'Any species in this group counts. Common or scientific names both work.')
        made += 1
    rep(f'  taxonomy prompts: {made}')

def an(w):
    return 'an' if w[:1].lower() in 'aeiou' else 'a'

def gram_stain():
    rep('== Gram stain')
    rows = sparql('''SELECT ?t ?g ?sl ?name ?lab WHERE { ?t wdt:P2597 ?g; wikibase:sitelinks ?sl. FILTER(?sl >= 2)
      OPTIONAL { ?t wdt:P225 ?name } OPTIONAL { ?t rdfs:label ?lab FILTER(lang(?lab)="en") } }''')
    by = collections.defaultdict(list)
    glab = {}
    for r in rows:
        g = qid(r['g'])
        name = r.get('name') or r.get('lab')
        if not name:
            continue
        key = 'tx:' + qid(r['t'])
        B.answer(key, cap1(r.get('lab') or name) if (r.get('lab') or '').lower() != (name or '').lower() else name,
                 {name}, num(r['sl']))
        by[g].append(key)
    labs = {qid(r['g']): r['l'] for r in sparql('SELECT DISTINCT ?g ?l WHERE { ?t wdt:P2597 ?g. ?g rdfs:label ?l FILTER(lang(?l)="en") }')}
    for g, mem in by.items():
        lab = labs.get(g, '')
        if len(mem) >= MIN_ANSWERS and lab:
            word = 'Gram-positive' if 'positive' in lab.lower() else 'Gram-negative' if 'negative' in lab.lower() else ''
            if not word:
                continue
            B.prompt('microbe', 'mdoa', 'Microbiology', f'Name a {word} bacterium',
                     mem, 'Any genus or species counts.')
            rep(f'  {lab}: {len(mem)}')

# ---------------------------------------------------------------- 2. chemistry
FG = [  # (name for prompts, SMARTS, exams)
    ('alcohol', '[CX4][OX2H]'), ('phenol', 'c[OX2H]'), ('ether', '[OD2]([#6])[#6]'),
    ('aldehyde', '[CX3H1](=O)[#6]'), ('ketone', '[#6][CX3](=O)[#6]'),
    ('carboxylic acid', '[CX3](=O)[OX2H1]'), ('ester', '[#6][CX3](=O)[OX2H0][#6]'),
    ('amide', '[NX3][CX3](=[OX1])'), ('amine', '[NX3;!$(N-C=[O,N,S]);!$(N-[a]);!$(N=*);!$(N#*);!$(N-N);!$(N-O)]'),
    ('primary amine', '[NX3;H2;!$(NC=O)][#6]'), ('nitrile', '[NX1]#[CX2]'), ('nitro compound', '[$([NX3](=O)=O),$([NX3+](=O)[O-])]'),
    ('alkyl halide', '[CX4][F,Cl,Br,I]'), ('aryl halide', 'c[F,Cl,Br,I]'), ('thiol', '[#16X2H]'),
    ('thioether', '[#6][SX2][#6]'), ('sulfonamide', 'S(=O)(=O)N'), ('sulfonic acid', 'S(=O)(=O)[OH]'),
    ('acyl chloride', 'C(=O)Cl'), ('acid anhydride', 'C(=O)OC(=O)'), ('alkene', '[CX3]=[CX3]'), ('alkyne', '[CX2]#[CX2]'),
    ('epoxide', 'C1OC1'), ('lactone', '[#6;R][CX3;R](=O)[OX2;R][#6;R]'), ('lactam', '[#6;R][CX3;R](=O)[NX3;R]'),
    ('imine', '[CX3]=[NX2][#6,#1]'), ('azo compound', '[#6]N=N[#6]'), ('peroxide', 'OO'),
    ('phosphate ester', 'P(=O)(O)(O)O[#6]'), ('carbamate', '[NX3]C(=O)O[#6]'), ('urea derivative', '[NX3]C(=O)[NX3]'),
    ('quaternary ammonium compound', '[NX4+]'), ('alpha-amino acid', '[NX3][CX4][CX3](=O)[OX2H1,OX1-]'),
    ('beta-lactam', 'O=C1CCN1'), ('benzene ring compound', 'c1ccccc1'), ('pyridine ring compound', 'n1ccccc1'),
    ('furan ring compound', 'o1cccc1'), ('thiophene ring compound', 's1cccc1'), ('pyrrole ring compound', '[nH]1cccc1'),
    ('imidazole ring compound', 'c1cnc[nH]1'), ('indole ring compound', 'c1ccc2[nH]ccc2c1'),
    ('purine ring compound', 'c1ncc2nc[nH]c2n1'), ('steroid', 'C1CCC2C(C1)CCC1C2CCC2CCCC12'),
    ('glycoside (sugar-linked compound)', '[OX2;R]C([OX2;R])O[#6]'),
]
ELEM_NAME = {'F': 'fluorine', 'Cl': 'chlorine', 'Br': 'bromine', 'I': 'iodine', 'N': 'nitrogen', 'S': 'sulfur',
             'P': 'phosphorus', 'Si': 'silicon', 'B': 'boron', 'Na': 'sodium', 'K': 'potassium', 'Ca': 'calcium',
             'Mg': 'magnesium', 'Fe': 'iron', 'Cu': 'copper', 'Zn': 'zinc', 'Li': 'lithium', 'Al': 'aluminum',
             'Hg': 'mercury', 'Pb': 'lead', 'Ag': 'silver', 'Sn': 'tin', 'Co': 'cobalt', 'Ni': 'nickel', 'Cr': 'chromium',
             'Mn': 'manganese', 'Ba': 'barium', 'Ti': 'titanium', 'As': 'arsenic', 'Se': 'selenium', 'Pt': 'platinum',
             'Au': 'gold', 'U': 'uranium', 'Sr': 'strontium', 'Cs': 'cesium', 'Rb': 'rubidium', 'Bi': 'bismuth',
             'Sb': 'antimony', 'Cd': 'cadmium', 'Tl': 'thallium', 'V': 'vanadium', 'Mo': 'molybdenum', 'W': 'tungsten',
             'Xe': 'xenon', 'O': 'oxygen', 'Ge': 'germanium', 'Ga': 'gallium', 'Zr': 'zirconium', 'Ru': 'ruthenium',
             'Rh': 'rhodium', 'Pd': 'palladium', 'Os': 'osmium', 'Ir': 'iridium', 'Te': 'tellurium', 'Be': 'beryllium'}

def chemistry(min_sl):
    rep(f'== Chemistry (compounds in {min_sl}+ languages)')
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors, Descriptors
    RDLogger.DisableLog('rdApp.*')
    rows = sparql(f'''SELECT ?c ?sm ?sl ?lab ?f WHERE {{ ?c wdt:P233 ?sm; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})
      OPTIONAL {{ ?c rdfs:label ?lab FILTER(lang(?lab)="en") }} OPTIONAL {{ ?c wdt:P274 ?f }} }}''', endpoint='qlever', fallback='wdqs')
    comp = {}
    for r in rows:
        c = qid(r['c'])
        if c in comp or not r.get('lab'):
            continue
        comp[c] = r
    rep(f'  compounds: {len(comp)}')
    pats = [(n, Chem.MolFromSmarts(s)) for n, s in FG]
    by = collections.defaultdict(list)
    elem_org = collections.defaultdict(list)
    elem_inorg = collections.defaultdict(list)
    for c, r in comp.items():
        m = Chem.MolFromSmiles(r['sm'])
        if m is None or m.GetNumHeavyAtoms() < 1 or (m.GetNumAtoms() == 1 and m.GetAtomWithIdx(0).GetTotalNumHs() == 0):
            continue
        lab = r['lab']
        if BAD_WORDS.search(lab):
            continue
        key = 'ch:' + c
        aliases = set()
        f = r.get('f', '')
        if f and len(f) <= 12:
            aliases.add(re.sub(r'[₀-₉]', lambda x: str(ord(x.group()) - 0x2080), f))
        B.answer(key, cap1(lab), aliases, num(r['sl']))
        els = {a.GetSymbol() for a in m.GetAtoms()}
        organic = 'C' in els and any(a.GetSymbol() == 'C' and a.GetTotalNumHs() > 0 for a in m.GetAtoms())
        by['_organic' if organic else '_inorganic'].append(key)
        if organic and els <= {'C', 'H'}:
            by['_hydrocarbon'].append(key)
        if organic:
            if m.GetRingInfo().NumRings() == 0:
                by['_acyclic'].append(key)
            if any(a.GetIsAromatic() for a in m.GetAtoms()):
                by['_aromatic'].append(key)
            if Chem.FindMolChiralCenters(m, includeUnassigned=True):
                by['_chiral'].append(key)
            if any(a.GetIsAromatic() and a.GetSymbol() != 'C' for a in m.GetAtoms()):
                by['_heteroaromatic'].append(key)
            if els <= {'C', 'H'} and not any(b.GetBondTypeAsDouble() > 1 for b in m.GetBonds()):
                by['_alkane'].append(key)
        for n, p in pats:
            if p is not None and m.HasSubstructMatch(p):
                by[n].append(key)
        for e in els:
            if e in ('C', 'H'):
                continue
            (elem_org if organic else elem_inorg)[e].append(key)
    special = {'_organic': 'Name an organic compound', '_inorganic': 'Name an inorganic compound',
               '_hydrocarbon': 'Name a hydrocarbon', '_acyclic': 'Name an organic compound with no rings',
               '_aromatic': 'Name an aromatic compound', '_chiral': 'Name a chiral compound (it has a stereocenter)',
               '_heteroaromatic': 'Name a heteroaromatic compound (a ring atom other than carbon)',
               '_alkane': 'Name an alkane or cycloalkane'}
    made = 0
    for k, mem in by.items():
        if len(mem) < MIN_ANSWERS:
            continue
        text = special.get(k) or f'Name {an(k)} {k}'
        fam = 'chem-class'
        exams = 'mdoa'
        B.prompt(fam, exams, 'Organic chemistry' if k not in ('_inorganic',) else 'General chemistry', text, mem,
                 'Any compound with this structure counts.')
        made += 1
    for e, mem in elem_org.items():
        if len(mem) >= MIN_ANSWERS and e in ELEM_NAME:
            B.prompt('chem-element', 'mdoa', 'Organic chemistry', f'Name an organic compound that contains {ELEM_NAME[e]}', mem)
            made += 1
    for e, mem in elem_inorg.items():
        if len(mem) >= MIN_ANSWERS and e in ELEM_NAME:
            B.prompt('chem-element', 'mdoa', 'General chemistry', f'Name an inorganic compound that contains {ELEM_NAME[e]}', mem)
            made += 1
    # functional group x element combos (only when big enough)
    for n, _ in pats:
        base = set(by.get(n, ()))
        if len(base) < 2 * MIN_ANSWERS:
            continue
        for e in ('N', 'Cl', 'S', 'F', 'Br'):
            mem = [x for x in elem_org.get(e, ()) if x in base]
            if len(mem) >= MIN_ANSWERS and len(mem) <= 0.9 * len(base):
                B.prompt('chem-combo', 'mdoa', 'Organic chemistry', f'Name {an(n)} {n} that also contains {ELEM_NAME[e]}', mem)
                made += 1
    rep(f'  chemistry prompts: {made}')

def elements():
    rep('== Elements')
    rows = sparql('''SELECT ?e ?lab ?sym ?z ?sl ?cls ?clsl ?disc ?named WHERE { ?e wdt:P31 wd:Q11344; wdt:P1086 ?z; wikibase:sitelinks ?sl.
      ?e rdfs:label ?lab FILTER(lang(?lab)="en") OPTIONAL { ?e wdt:P246 ?sym }
      OPTIONAL { ?e wdt:P279 ?cls. ?cls rdfs:label ?clsl FILTER(lang(?clsl)="en") }
      OPTIONAL { ?e wdt:P575 ?disc } OPTIONAL { ?e wdt:P138 ?named } }''')
    el = {}
    for r in rows:
        e = el.setdefault(qid(r['e']), {'lab': r['lab'], 'sym': set(), 'z': num(r['z']), 'sl': num(r['sl']),
                                         'cls': set(), 'disc': None, 'named': False})
        if r.get('sym'): e['sym'].add(r['sym'])
        if r.get('clsl'): e['cls'].add(r['clsl'])
        if r.get('disc') and r['disc'][:4].lstrip('-').isdigit():
            y = int(r['disc'][:4]) if not r['disc'].startswith('-') else -1
            e['disc'] = y if e['disc'] is None else min(e['disc'], y)
        if r.get('named'): e['named'] = True
    keys = {}
    for q, e in el.items():
        if e['z'] < 1 or e['z'] > 118:
            continue
        keys[q] = B.answer('el:' + q, cap1(e['lab']), e['sym'], e['sl'])
    cls = collections.defaultdict(list)
    for q, e in el.items():
        if q in keys:
            for c in e['cls']:
                cls[c].append(keys[q])
    for c, mem in cls.items():
        if len(mem) >= MIN_ANSWERS:
            B.prompt('elements', 'mdoa', 'General chemistry', f'Name an element that is {an(c)} {c}', mem)
    def add(text, pred):
        mem = [keys[q] for q, e in el.items() if q in keys and pred(e)]
        if len(mem) >= MIN_ANSWERS:
            B.prompt('elements', 'mdoa', 'General chemistry', text, mem)
    add('Name an element with atomic number above 50', lambda e: e['z'] > 50)
    add('Name an element with atomic number 1 to 56', lambda e: e['z'] <= 56)
    add('Name an element discovered in the 1800s', lambda e: e['disc'] and 1800 <= e['disc'] < 1900)
    add('Name an element discovered or made after 1900', lambda e: e['disc'] and e['disc'] >= 1900)
    add('Name an element named after a person, place or myth', lambda e: e['named'])
    add('Name an element whose symbol does not start with the letter of its English name',
        lambda e: any(s and s[0].lower() != e['lab'][0].lower() for s in e['sym']))
    add('Name a heavy element (atomic number 70 or higher)', lambda e: e['z'] >= 70)
    rep(f'  elements: {len(keys)}')

# ---------------------------------------------------------------- 3. biochemistry
EC_NAMES = {'1': 'an oxidoreductase', '2': 'a transferase', '3': 'a hydrolase', '4': 'a lyase', '5': 'an isomerase',
            '6': 'a ligase', '7': 'a translocase',
            '1.1': 'an oxidoreductase acting on alcohol (CH-OH) groups', '1.2': 'an oxidoreductase acting on aldehyde or oxo groups',
            '1.3': 'an oxidoreductase acting on CH-CH groups', '1.4': 'an oxidoreductase acting on CH-NH2 groups',
            '1.6': 'an oxidoreductase acting on NADH or NADPH', '1.11': 'a peroxidase', '1.13': 'an oxygenase (one substrate)',
            '1.14': 'an oxygenase acting on paired donors (e.g., hydroxylases, P450s)', '1.15': 'a superoxide-handling enzyme',
            '2.1': 'a transferase moving one-carbon groups (e.g., methyltransferases)', '2.3': 'an acyltransferase',
            '2.4': 'a glycosyltransferase', '2.5': 'a transferase moving alkyl or aryl groups', '2.6': 'a transaminase or other N-group transferase',
            '2.7': 'a kinase or other phosphate-transferring enzyme', '2.8': 'a sulfur-group transferase',
            '3.1': 'an esterase (hydrolyzes ester bonds)', '3.2': 'a glycosylase (hydrolyzes sugar bonds)', '3.4': 'a protease (peptidase)',
            '3.5': 'a hydrolase acting on non-peptide C-N bonds', '3.6': 'an enzyme that hydrolyzes acid anhydrides (e.g., ATPases)',
            '4.1': 'a carbon-carbon lyase', '4.2': 'a carbon-oxygen lyase (e.g., dehydratases)', '4.3': 'a carbon-nitrogen lyase',
            '5.1': 'a racemase or epimerase', '5.3': 'an intramolecular oxidoreductase isomerase', '5.4': 'a mutase (intramolecular transferase)',
            '6.1': 'a ligase forming C-O bonds (e.g., tRNA synthetases)', '6.3': 'a ligase forming C-N bonds', '6.4': 'a ligase forming C-C bonds (carboxylases)',
            '3.4.21': 'a serine protease', '3.4.22': 'a cysteine protease', '3.4.24': 'a metalloprotease',
            '2.7.11': 'a protein serine/threonine kinase', '2.7.10': 'a protein tyrosine kinase', '2.7.1': 'a kinase that phosphorylates an alcohol group (e.g., hexokinase)',
            '3.1.3': 'a phosphatase', '3.1.1': 'a carboxylic ester hydrolase (e.g., lipases, esterases)', '3.2.1': 'a glycosidase', '3.6.1': 'an enzyme that hydrolyzes phosphoanhydrides (e.g., ATPases, GTPases)',
            '1.1.1': 'a dehydrogenase that uses NAD+ or NADP+'}

def enzymes(min_sl):
    rep('== Enzymes by EC class')
    rows = sparql(f'''SELECT ?x ?ec ?sl ?lab WHERE {{ ?x wdt:P591 ?ec; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})
      ?x rdfs:label ?lab FILTER(lang(?lab)="en") }}''')
    by = collections.defaultdict(set)
    for r in rows:
        key = B.answer('ec:' + qid(r['x']), cap1(r['lab']), (), num(r['sl']))
        parts = r['ec'].split('.')
        for i in range(1, 4):
            if len(parts) >= i and all(p.isdigit() for p in parts[:i]):
                by['.'.join(parts[:i])].add(key)
    for ec, mem in by.items():
        if len(mem) >= MIN_ANSWERS and ec in EC_NAMES:
            B.prompt('enzyme', 'mdoa', 'Biochemistry', f'Name {EC_NAMES[ec]}', list(mem), f'Enzyme class EC {ec}.')
            rep(f'  EC {ec}: {len(mem)}')

GO_KEEP = re.compile(r'apoptot|DNA repair|DNA replication|transcription|translation|glycoly|gluconeogen|immune|inflammat|cell cycle|'
                     r'mitotic|meiotic|muscle contraction|coagulation|lipid|fatty acid|cholesterol|insulin|hormone|signal|ion transport|'
                     r'synaptic|neurotransmitter|angiogenesis|wound|oxidative|autophagy|development|differentiation|protein folding|'
                     r'ubiquitin|phosphorylation|endocytosis|exocytosis|secretion|cell adhesion|chemotaxis|spermatogenesis|oogenesis|'
                     r'fertilization|circadian|response to|homeostasis|metabolic process|biosynthetic|catabolic|transport|'
                     r'cytoskeleton|migration|proliferation|memory|learning|digestion|respiration|blood pressure|heart|kidney|'
                     r'bone|cartilage|skin|vision|hearing|smell|taste|sensory', re.I)
GO_DROP = re.compile(r'positive regulation|negative regulation|regulation of|^cellular |involved in|via|by|process$', re.I)

def proteins(min_sl):
    rep('== Human proteins by biological process (GO)')
    rows = sparql(f'''SELECT ?p ?sl ?lab ?go ?gol WHERE {{ ?p wdt:P31 wd:Q8054; wdt:P703 wd:Q15978631; wikibase:sitelinks ?sl.
      FILTER(?sl >= {min_sl}) ?p rdfs:label ?lab FILTER(lang(?lab)="en")
      ?p wdt:P682 ?go. ?go rdfs:label ?gol FILTER(lang(?gol)="en") }}''', endpoint='qlever', fallback='wdqs')
    sym = {}
    for r in sparql(f'''SELECT ?p ?s WHERE {{ ?p wdt:P31 wd:Q8054; wdt:P703 wd:Q15978631; wikibase:sitelinks ?sl.
      FILTER(?sl >= {min_sl}) ?p wdt:P702 ?g. ?g wdt:P353 ?s }}'''):
        sym.setdefault(qid(r['p']), set()).add(r['s'])
    by = collections.defaultdict(set)
    gl = {}
    for r in rows:
        p = qid(r['p'])
        key = B.answer('pr:' + p, cap1(r['lab']), sym.get(p, ()), num(r['sl']))
        g = qid(r['go'])
        gl[g] = r['gol']
        by[g].add(key)
    made = 0
    cand = sorted(((len(m), g) for g, m in by.items() if MIN_ANSWERS <= len(m) <= 700), reverse=True)
    for n, g in cand:
        lab = gl[g]
        if not GO_KEEP.search(lab) or GO_DROP.search(lab):
            continue
        B.prompt('protein', 'mdoa', 'Biochemistry', f'Name a human protein involved in {lab}', list(by[g]),
                 'Protein names and gene symbols both count.')
        made += 1
    rep(f'  protein prompts: {made}')

# ---------------------------------------------------------------- 4. anatomy
ANAT_TYPES = {'Q4936952': 'anatomical structure'}

def anatomy(min_sl):
    rep('== Anatomy')
    rows = sparql(f'''SELECT ?x ?lab ?sl ?cls ?clsl WHERE {{ ?x wdt:P1402 ?fma; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})
      ?x rdfs:label ?lab FILTER(lang(?lab)="en")
      OPTIONAL {{ ?x wdt:P279|wdt:P31 ?cls. ?cls rdfs:label ?clsl FILTER(lang(?clsl)="en") }} }}''', endpoint='qlever', fallback='wdqs')
    items = {}
    for r in rows:
        x = qid(r['x'])
        it = items.setdefault(x, {'lab': r['lab'], 'sl': num(r['sl']), 'cls': set()})
        if r.get('clsl'):
            it['cls'].add(r['clsl'].lower())
    keys = {x: B.answer('an:' + x, cap1(it['lab']), (), it['sl']) for x, it in items.items() if not BAD_WORDS.search(it['lab'])}
    # relations
    rel = {}
    for prop, word in (('P2286', 'arterial supply'), ('P2289', 'venous drainage'), ('P3261', 'branch of'), ('P361', 'part of')):
        for r in sparql(f'''SELECT ?x ?y ?yl WHERE {{ ?x wdt:P1402 ?f; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})
          ?x wdt:{prop} ?y. ?y rdfs:label ?yl FILTER(lang(?yl)="en") }}'''):
            rel.setdefault((prop, qid(r['y']), r['yl']), set()).add(qid(r['x']))
    # innervation: look up the property id by label
    for r in sparql('SELECT ?p WHERE { VALUES ?l { "innervated by"@en "nerve supply"@en } ?p a wikibase:Property; rdfs:label ?l }'):
        pid = qid(r['p'])
        for r2 in sparql(f'''SELECT ?x ?y ?yl WHERE {{ ?x wdt:{pid} ?y. ?y rdfs:label ?yl FILTER(lang(?yl)="en") }}'''):
            rel.setdefault(('INN', qid(r2['y']), r2['yl']), set()).add(qid(r2['x']))
    TEMPL = {'P2286': 'Name a structure supplied by the {y}', 'P2289': 'Name a structure drained by the {y}',
             'P3261': 'Name a branch of the {y}', 'P361': 'Name a part of the {y}', 'INN': 'Name a structure innervated by the {y}'}
    made = 0
    for (prop, y, yl), xs in rel.items():
        mem = [keys[x] for x in xs if x in keys]
        if len(mem) >= MIN_ANSWERS:
            B.prompt('anatomy', 'a', 'Anatomy', TEMPL[prop].format(y=yl), mem)
            made += 1
    # by type ("Name a skeletal muscle", "Name an artery"...)
    cls = collections.defaultdict(list)
    for x, it in items.items():
        if x in keys:
            for c in it['cls']:
                cls[c].append(keys[x])
    for c, mem in cls.items():
        if len(mem) >= MIN_ANSWERS and c not in ('anatomical structure', 'anatomical entity', 'class of anatomical entity', 'organism subdivision'):
            organ_level = any(w in c for w in ('organ', 'gland', 'bone', 'brain', 'tissue', 'cell'))
            B.prompt('anatomy', 'mdoa' if organ_level else 'a', 'Anatomy', f'Name {an(c)} {c}', mem)
            made += 1
    rep(f'  anatomy prompts: {made}')

# ---------------------------------------------------------------- 5. physics, psych
def physics_psych():
    rep('== Units, particles, psychology')
    rows = sparql('''SELECT ?u ?ul ?sl ?q ?ql ?sym WHERE { ?u wdt:P111 ?q; wikibase:sitelinks ?sl.
      ?u rdfs:label ?ul FILTER(lang(?ul)="en") ?q rdfs:label ?ql FILTER(lang(?ql)="en")
      OPTIONAL { ?u wdt:P5061 ?sym FILTER(lang(?sym)="en") } }''')
    by = collections.defaultdict(set)
    for r in rows:
        key = B.answer('un:' + qid(r['u']), r['ul'], {r['sym']} if r.get('sym') and len(r['sym']) > 1 else (), num(r['sl']))
        by[r['ql']].add(key)
    for q, mem in by.items():
        if len(mem) >= MIN_ANSWERS:
            B.prompt('physics', 'mo', 'Physics', f'Name a unit of {q}', list(mem))
    def simple(cls, text, exams, fam, subj, deep=False, min_sl=1):
        path = 'wdt:P31/wdt:P279*' if deep else 'wdt:P31'
        rs = sparql(f'''SELECT ?x ?l ?sl WHERE {{ ?x {path} wd:{cls}; wikibase:sitelinks ?sl. FILTER(?sl >= {min_sl})
          ?x rdfs:label ?l FILTER(lang(?l)="en") }}''')
        mem = [B.answer('x:' + qid(r['x']), cap1(r['l']), (), num(r['sl'])) for r in rs if not BAD_WORDS.search(r['l'])]
        if len(set(mem)) >= MIN_ANSWERS:
            B.prompt(fam, exams, subj, text, mem)
            rep(f'  {text}: {len(set(mem))}')
    simple('Q173227', 'Name a physical constant', 'mo', 'physics', 'Physics', min_sl=2)
    simple('Q66001', 'Name a subatomic particle (hadron, lepton, boson...)', 'mo', 'physics', 'Physics', deep=True, min_sl=3)
    simple('Q1127759', 'Name a cognitive bias', 'ma', 'psych', 'Psych/Soc', min_sl=1)
    simple('Q175854', 'Name a phobia', 'ma', 'psych', 'Psych/Soc', min_sl=2)
    simple('Q222867', 'Name a named organic reaction', 'mdoa', 'chem-class', 'Organic chemistry', deep=True, min_sl=2)
    simple('Q2996394', 'Name a biological process', 'mdoa', 'protein', 'Biology', min_sl=8)

# ---------------------------------------------------------------- 6. letter facets (kept to a minority)
def letters():
    rep('== Letter facets')
    pools = collections.defaultdict(list)
    for p in B.prompts:
        if p['p'] in ('Name an animal species', 'Name a plant species', 'Name an organic compound', 'Name an inorganic compound'):
            pools[p['p']] = (p['f'], p['e'], p['s'], p['m'])
    made = 0
    word = {'Name an animal species': 'an animal whose English name', 'Name a plant species': 'a plant whose English name',
            'Name an organic compound': 'an organic compound whose name', 'Name an inorganic compound': 'an inorganic compound whose name'}
    for pname, (fam, ex, subj, mem) in pools.items():
        by = collections.defaultdict(list)
        for k in mem:
            a = B.answers[k]
            n = a['name']
            if fam.startswith('tax') and re.match(r'^[A-Z][a-z]+ [a-z]+$', n):
                continue  # scientific-name-only species don't count for "English name" letters
            c = unicodedata.normalize('NFKD', n)[:1].upper()
            if c.isalpha():
                by[c].append(k)
        for c, ks in sorted(by.items()):
            if len(ks) >= MIN_ANSWERS:
                B.prompt('letters', ex, subj, f'Name {word[pname]} starts with {c}', ks)
                made += 1
    rep(f'  letter prompts: {made}')

# ---------------------------------------------------------------- finishing: aliases, dedupe, tiers, output
def finalize():
    rep('== Finalize')
    # 1) drop near-duplicate prompts (answer sets overlapping 90%+); keep the bigger/earlier one
    kept = []
    sets = []
    dropped = 0
    order = sorted(range(len(B.prompts)), key=lambda i: -len(B.prompts[i]['m']))
    for i in order:
        p = B.prompts[i]
        s = set(p['m'])
        if len(s) < MIN_ANSWERS or BAD_WORDS.search(p['p']):
            dropped += 1
            continue
        dup = False
        for j, t in sets:
            small, big = (s, t) if len(s) <= len(t) else (t, s)
            if len(small & big) >= 0.9 * len(small) and len(small) >= 0.85 * len(big):
                dup = True
                break
        if dup:
            dropped += 1
            continue
        sets.append((len(kept), s))
        kept.append(p)
    rep(f'  prompts kept {len(kept)}, dropped {dropped} (duplicates/too small)')
    # 2) aliases claimed by two answers in the same prompt are removed from both
    used = set(k for p in kept for k in p['m'])
    def norm(s):
        s = unicodedata.normalize('NFKD', s.lower())
        return re.sub(r'[^a-z0-9]', '', s)
    for p in kept:
        seen = collections.defaultdict(set)
        for k in p['m']:
            a = B.answers[k]
            for x in {a['name']} | a['aliases']:
                seen[norm(x)].add(k)
        for nm, ks in seen.items():
            if len(ks) > 1:
                for k in ks:
                    a = B.answers[k]
                    a['aliases'] = {x for x in a['aliases'] if norm(x) != nm}
        # the same visible name twice in one prompt: keep the more popular one
        byname = {}
        mem = []
        for k in sorted(p['m'], key=lambda k: -B.answers[k]['pop']):
            n = norm(B.answers[k]['name'])
            if n in byname:
                continue
            byname[n] = k
            mem.append(k)
        p['m'] = mem
    # 3) ids, popularity order
    keys = sorted(used, key=lambda k: -B.answers[k]['pop'])
    idx = {k: i for i, k in enumerate(keys)}
    A = []
    for k in keys:
        a = B.answers[k]
        al = sorted(x for x in a['aliases'] if 1 < len(x) <= 60)[:8]
        A.append('|'.join([a['name']] + al))
    P = []
    for p in kept:
        mem = sorted(p['m'], key=lambda k: -B.answers[k]['pop'])
        if len(mem) < MIN_ANSWERS:
            continue
        P.append([p['f'], p['e'], p['s'], p['p'], p['n'], ','.join(base36(idx[k]) for k in mem)])
    # stable order: by family then text
    P.sort(key=lambda r: (r[0], r[3]))
    data = {'v': 1, 'built': time.strftime('%Y-%m-%d'), 'A': A, 'P': P}
    js = 'window.PP_BANK=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(os.path.join(OUT, 'bank.js'), 'w').write(js)
    rep(f'  bank.js: {len(js)/1e6:.2f} MB, {len(A)} answers, {len(P)} prompts')
    meta = {'built': data['built'], 'counts': {ex: sum(1 for p in P if ex in p[1]) for ex in 'mdoa'}}
    open(os.path.join(OUT, 'meta.js'), 'w').write('window.PP_META=' + json.dumps(meta) + ';\n')
    # report
    for ex, nm in (('m', 'MCAT'), ('d', 'DAT'), ('o', 'OAT'), ('a', 'PA-CAT')):
        ps = [p for p in P if ex in p[1]]
        fams = collections.Counter(p[0] for p in ps)
        rep(f'  {nm}: {len(ps)} prompts  ' + ', '.join(f'{f} {n}' for f, n in fams.most_common()))
    rnd = random.Random(1)
    rep('== Samples')
    for p in rnd.sample(P, min(60, len(P))):
        ids = p[5].split(',')
        rep(f'  [{p[0]}|{p[1]}] {p[3]}  ({len(ids)} answers) e.g. ' + '; '.join(A[int(i, 36)].split('|')[0] for i in ids[:4]) +
            ' ... rarest: ' + A[int(ids[-1], 36)].split('|')[0])

def base36(n):
    s = ''
    while True:
        n, r = divmod(n, 36)
        s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
        if n == 0:
            return s

def step(name, fn, *a):
    t = time.time()
    try:
        fn(*a)
    except Exception as e:
        import traceback
        rep(f'!! {name} FAILED: {e}')
        traceback.print_exc()
    rep(f'   ({name}: {time.time()-t:.0f}s)')

if __name__ == '__main__':
    t0 = time.time()
    only = set(os.environ.get('ONLY', '').split(',')) - {''}
    def want(n):
        return not only or n in only
    if want('taxonomy'): step('taxonomy', taxonomy, int(os.environ.get('TAX_SL', '12')))
    if want('gram'): step('gram', gram_stain)
    if want('chemistry'): step('chemistry', chemistry, int(os.environ.get('CHEM_SL', '6')))
    if want('elements'): step('elements', elements)
    if want('enzymes'): step('enzymes', enzymes, 2)
    if want('proteins'): step('proteins', proteins, 4)
    if want('anatomy'): step('anatomy', anatomy, 3)
    if want('physics'): step('physics', physics_psych)
    if want('letters'): step('letters', letters)
    step('finalize', finalize)
    rep(f'== Done in {time.time()-t0:.0f}s')
    open(os.path.join(OUT, 'report.txt'), 'w').write('\n'.join(REPORT))

"""Builds Petri Party's question bank from curated answer lists, checked against open textbooks.

For each prompt in prompts.py:
  1. Candidate answers come from the prompt's own list plus any imported legacy lists.
  2. An answer is kept only if one of its names appears in the OpenStax textbooks for that
     subject (so every answer is something a student meets while studying).
  3. Answers are ranked by how often they appear in those books: most-mentioned first.
     The site turns that order into tiers (top 5% Common ... 3 rarest Extremophile).
  4. Prompts with fewer than 30 kept answers are dropped and listed in the report.

Usage: python build.py /path/to/openstax/txt  -> writes ../../data/prompts.js and report.txt
The txt folder holds one lowercase plain-text file per book: bio, ap, micro, chem, orgo,
psych, soc, phys, stats (made by extract.py from the openstax/osbooks-* repositories).
"""
import json, os, re, sys, unicodedata
from prompts import PROMPTS

HERE = os.path.dirname(os.path.abspath(__file__))
TXT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'txt')
MIN = 30
# Nothing about plants, anywhere.
NO_PLANTS = ('Chloroplast|Chloroplasts|Thylakoid|Thylakoids|Thylakoid membrane|Thylakoid lumen|Stroma|Stroma lamellae|Grana|Granum|'
             'Photosystem I|Photosystem II|Plasmodesmata|Central vacuole|Cell plate|Chloroplast DNA|Rubisco|Phytosterols/plant sterols|'
             'Lichen|Mycorrhiza|Mycorrhiza/mycorrhizae|Chlorophyll|Gibberellic acid|Photosynthesis|Amyloplast|Chromoplast|Leucoplast|'
             'Etioplast|Elaioplast|Proteinoplast|Phragmoplast|Tonoplast|Middle lamella|Primary cell wall|Secondary cell wall|Raphide|'
             'Glomeromycota|Plant hormone|Auxin|Cytokinin|Abscisic acid|Ethylene (plant hormone)|Pollen|Seed|Xylem|Phloem|Stomata|Cellulase|Pectinase|Xylanase|Lignin|Pectin')
LEGACY = json.load(open(os.path.join(HERE, 'legacy_pools.json')))
BOOKS = {}
def book(b):
    if b not in BOOKS:
        BOOKS[b] = ' ' + open(os.path.join(TXT, b + '.txt')).read() + ' '
    return BOOKS[b]

def norm_alias(a):
    a = unicodedata.normalize('NFKC', a).lower().strip()
    a = a.replace('’', "'").replace('–', '-').replace('—', '-')
    return a

CACHE = {}
def count(alias, books, mode):
    """Occurrences of alias at the start of a word in the given books."""
    a = norm_alias(alias)
    key = (a, books, mode)
    if key in CACHE:
        return CACHE[key]
    if mode == 'affix':
        s = a.strip('-')
        n = sum(book(b).count(s) for b in books) if len(s) >= 3 else 0
    elif len(a) < 3 or (alias.isupper() and len(alias) <= 5):
        n = -1  # too short to check reliably (or an abbreviation that collides with ordinary words)
    else:
        n = 0
        for b in books:
            t = book(b)
            fast = t.count(' ' + a) + t.count('(' + a)
            if fast and len(a) <= 7:
                # short names: count whole words only ("add" must not match "added")
                fast = len(re.findall(r'(?<![a-z0-9])' + re.escape(a) + r'(?:s|es)?(?![a-z0-9])', t))
            n += fast
    CACHE[key] = n
    return n

def parse_answers(text):
    out = []
    for line in re.split(r'\n|\|', text):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        al = [x.strip() for x in line.split('/') if x.strip()]
        if al:
            out.append(al)
    return out

def build():
    report, prompts, ids = [], [], set()
    for P in PROMPTS:
        books = tuple(P['books'].split())
        mode = P.get('mode', 'word')
        cands = parse_answers(P.get('answers', ''))
        for imp in P.get('imports', []):
            if imp not in LEGACY:
                report.append(f'!! missing import: {imp}')
                continue
            cands += [list(x) for x in LEGACY[imp]]
        drop = {norm_alias(x) for x in parse_answers(P.get('exclude', '') + '|' + NO_PLANTS) for x in x}
        # merge duplicates (same alias twice -> one answer)
        items, own = [], {}
        for al in cands:
            al = [a for a in al if norm_alias(a) not in drop]
            if not al:
                continue
            tgt = next((own[norm_alias(a)] for a in al if norm_alias(a) in own), None)
            if tgt is None:
                tgt = []
                items.append(tgt)
            for a in al:
                if norm_alias(a) not in own:
                    own[norm_alias(a)] = tgt
                    tgt.append(a)
        kept, gone = [], []
        for al in items:
            ns = [count(a, books, mode) for a in al]
            best = max(ns)
            if best == -1 and P.get('trust_short'):
                best = 1
            if best > 0:
                kept.append((best, al))
            else:
                gone.append(al[0])
        kept.sort(key=lambda x: -x[0])
        line = f"{'OK ' if len(kept) >= MIN else 'LOW'} {len(kept):4} kept / {len(items):4}  [{P['e']}] {P['p']}"
        report.append(line)
        if len(kept) >= MIN:
            pid = P['id']
            assert pid not in ids, pid
            ids.add(pid)
            prompts.append([pid, P['e'], P['s'], P['p'], P.get('n', ''), [al for _, al in kept]])
            report.append('      top: ' + '; '.join(al[0] for _, al in kept[:6]) + '  | rarest: ' + '; '.join(al[0] for _, al in kept[-4:]))
        if gone and P.get('show_dropped', True):
            report.append('      not in books: ' + '; '.join(gone[:25]) + (' …' if len(gone) > 25 else ''))
    # per-exam totals
    for ex, nm in (('m', 'MCAT'), ('d', 'DAT'), ('o', 'OAT'), ('a', 'PA-CAT')):
        report.append(f'{nm}: {sum(1 for p in prompts if ex in p[1])} prompts')
    out = os.path.join(HERE, '..', '..', 'data', 'prompts.js')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w').write('window.PP_PROMPTS=' + json.dumps({'v': 2, 'P': prompts}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    open(os.path.join(HERE, 'report.txt'), 'w').write('\n'.join(report) + '\n')
    print('\n'.join(r for r in report if not r.startswith('      not in')))

if __name__ == '__main__':
    build()

"""Shared helpers for the question-bank generator: polite, cached SPARQL access to Wikidata.

Queries go to the Wikidata Query Service first. Very large scans fall back to QLever, a fast
public Wikidata mirror, when WDQS times out. Results are cached in tools/raw (kept between
GitHub Actions runs), so rebuilding never re-downloads what it already has.
"""
import json, os, time, hashlib, urllib.request, urllib.parse

UA = 'PetriPartyBankBuilder/1.0 (free study game; https://gitlab.com/adamsoboh/petri-party)'
RAW = os.path.join(os.path.dirname(__file__), 'raw')
os.makedirs(RAW, exist_ok=True)
PREFIX = '''PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX schema: <http://schema.org/>
'''
ENDPOINTS = {
    'wdqs': 'https://query.wikidata.org/sparql',
    'qlever': 'https://qlever.dev/api/wikidata',
}

def log(*a):
    print(*a, flush=True)

def http(url, data=None, accept='application/json', tries=5, timeout=300):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={
                'User-Agent': UA, 'Accept': accept,
                **({'Content-Type': 'application/x-www-form-urlencoded'} if data else {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode('utf-8')
        except Exception as e:
            last = e
            wait = (45 if '429' in str(e) else 10) * (k + 1)
            log(f'  retry {k+1}: {str(e)[:100]} (waiting {wait}s)')
            time.sleep(wait)
    raise RuntimeError(f'request failed: {last}')

def sparql_tsv(q, endpoint='qlever'):
    """Large result sets as TSV (much smaller than JSON). Returns a list of tuples of plain values."""
    q = PREFIX + q
    h = hashlib.sha1(q.encode()).hexdigest()[:16]
    fn = os.path.join(RAW, 't-' + h + '.tsv')
    if not os.path.exists(fn):
        t = time.time()
        body = urllib.parse.urlencode({'query': q}).encode()
        txt = http(ENDPOINTS[endpoint], data=body, accept='text/tab-separated-values', tries=6)
        open(fn, 'w').write(txt)
        log(f'  tsv {txt.count(chr(10))} rows in {time.time()-t:.0f}s')
        time.sleep(30)
    out = []
    for line in open(fn).read().split('\n')[1:]:
        if not line:
            continue
        out.append(tuple(_val(x) for x in line.split('\t')))
    return out

def _val(x):
    x = x.strip()
    if x.startswith('<') and x.endswith('>'):
        return x[1:-1].rsplit('/', 1)[-1]
    if x.startswith('"'):
        end = x.rfind('"')
        return x[1:end].replace('\\"', '"')
    return x

def sparql(q, endpoint='wdqs', fallback='qlever', tries=3):
    """Run a SPARQL query and return a list of {var: value} dicts. Cached on disk."""
    q = PREFIX + q
    h = hashlib.sha1(q.encode()).hexdigest()[:16]
    fn = os.path.join(RAW, 'q-' + h + '.json')
    if os.path.exists(fn):
        return json.load(open(fn))
    t = time.time()
    try:
        body = urllib.parse.urlencode({'query': q}).encode()
        txt = http(ENDPOINTS[endpoint], data=body, accept='application/sparql-results+json', tries=tries)
    except Exception as e:
        if not fallback:
            raise
        log(f'  {endpoint} failed ({str(e)[:80]}); trying {fallback}')
        body = urllib.parse.urlencode({'query': q}).encode()
        txt = http(ENDPOINTS[fallback], data=body, accept='application/sparql-results+json', tries=tries)
    rows = [{k: v['value'] for k, v in b.items()} for b in json.loads(txt)['results']['bindings']]
    json.dump(rows, open(fn, 'w'))
    log(f'  {len(rows)} rows in {time.time()-t:.0f}s')
    time.sleep(30 if endpoint == 'qlever' else 3)
    return rows

def qid(uri):
    return uri.rsplit('/', 1)[-1]

def chunks(xs, n):
    xs = list(xs)
    for i in range(0, len(xs), n):
        yield xs[i:i+n]

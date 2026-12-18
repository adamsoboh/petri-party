"""Append the topic prompts (topics.json) to data/prompts.js. Safe to rerun: old topic prompts (ids starting 'k') are replaced."""
import json, os, re
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, '..', '..', 'data', 'prompts.js')
src = open(out, encoding='utf-8').read()
data = json.loads(re.sub(r'^window\.PP_PROMPTS=|;\s*$', '', src.strip()))
data['P'] = [p for p in data['P'] if not str(p[0]).startswith('k')]
n0 = len(data['P'])
LABEL = {'bio': 'Biology', 'ap': 'Anatomy & Physiology', 'micro': 'Microbiology', 'chem': 'Gen chem', 'orgo': 'Orgo', 'phys': 'Physics',
         'psych': 'Psychology', 'neuro': 'Neuroscience', 'dev': 'Development', 'soc': 'Sociology', 'stats': 'Statistics'}
for t in json.load(open(os.path.join(here, 'topics.json'), encoding='utf-8')):
    data['P'].append(['k' + t['id'], t['e'], LABEL[t['s']], t['p'], t['n'], t['A']])
open(out, 'w', encoding='utf-8').write('window.PP_PROMPTS=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
per = {e: sum(e in p[1] for p in data['P']) for e in 'mdoa'}
print('broad', n0, 'topic', len(data['P']) - n0, 'per exam', per, 'bytes', os.path.getsize(out))

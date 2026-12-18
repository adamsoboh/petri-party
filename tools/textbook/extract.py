import re,glob,html,os,unicodedata
M={'bio':'osbooks-biology-bundle','ap':'osbooks-anatomy-physiology','micro':'osbooks-microbiology','chem':'osbooks-chemistry-bundle','orgo':'osbooks-organic-chemistry','psych':'osbooks-psychology','soc':'osbooks-introduction-sociology','phys':'osbooks-college-physics-bundle','stats':'osbooks-introductory-statistics-bundle'}
os.makedirs('txt',exist_ok=True)
for k,r in M.items():
    out=[]
    for f in glob.glob(f'{r}/modules/*/index.cnxml'):
        s=open(f,encoding='utf8').read()
        s=re.sub(r'<m:math.*?</m:math>',' ',s,flags=re.S)
        s=re.sub(r'<[^>]+>',' ',s)
        s=html.unescape(s)
        s=unicodedata.normalize('NFKC',s)
        out.append(s)
    t=re.sub(r'\s+',' ',' '.join(out)).lower()
    open(f'txt/{k}.txt','w').write(t)
    print(k,len(t)//1000,'k chars')

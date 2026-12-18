"""Read OpenStax collections and return chapters/sections with their bold key terms."""
import re,os,json,sys
BOOKS={ # key: (subject corpus, collection path)
 'bio':('bio','osbooks-biology-bundle/collections/biology-2e.collection.xml'),
 'ap':('ap','osbooks-anatomy-physiology/collections/anatomy-and-physiology-2e.collection.xml'),
 'micro':('micro','osbooks-microbiology/collections/microbiology.collection.xml'),
 'chem':('chem','osbooks-chemistry-bundle/collections/chemistry-2e.collection.xml'),
 'orgo':('orgo','osbooks-organic-chemistry/collections/organic-chemistry.collection.xml'),
 'phys':('phys','osbooks-college-physics-bundle/collections/college-physics-2e.collection.xml'),
 'up1':('phys','osbooks-university-physics-bundle/collections/university-physics-volume-1.collection.xml'),
 'up2':('phys','osbooks-university-physics-bundle/collections/university-physics-volume-2.collection.xml'),
 'up3':('phys','osbooks-university-physics-bundle/collections/university-physics-volume-3.collection.xml'),
 'psych':('psych','osbooks-psychology/collections/psychology-2e.collection.xml'),
 'neuro':('psych','osbooks-neuroscience/collections/introduction-behavioral-neuroscience.collection.xml'),
 'life':('psych','osbooks-lifespan-development/collections/lifespan-development.collection.xml'),
 'soc':('soc','osbooks-introduction-sociology/collections/introduction-sociology-3e.collection.xml'),
 'stats':('stats','osbooks-introductory-statistics-bundle/collections/introductory-statistics-2e.collection.xml'),
}
def clean(s): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',s)).strip()
def load(base):
  out=[]
  for bk,(subj,c) in BOOKS.items():
    root=c.split('/')[0];x=open(os.path.join(base,c)).read()
    for ci,(t,body) in enumerate(re.findall(r'<col:subcollection>\s*<md:title>(.*?)</md:title>(.*?)</col:subcollection>',x,re.S),1):
      secs=[]
      for m in re.findall(r'document="(m\d+)"',body):
        f=os.path.join(base,root,'modules',m,'index.cnxml')
        if not os.path.exists(f):continue
        d=open(f).read();title=clean((re.findall(r'<title>(.*?)</title>',d,re.S) or [''])[0])
        terms=[];seen=set()
        for z in re.findall(r'<term[^>]*>(.*?)</term>',d,re.S):
          z=clean(z).strip(' .,:;')
          k=z.lower()
          if k in seen or not 2<len(z)<60: continue
          seen.add(k);terms.append(z)
        secs.append((m,title,terms))
      out.append(dict(book=bk,subj=subj,ch=ci,title=clean(t),secs=secs))
  return out
if __name__=='__main__':
  for c in load(sys.argv[1]):
    allt={t.lower() for s in c['secs'] for t in s[2]}
    good=sum(len(s[2])>=15 for s in c['secs'])
    print(f"{c['book']}.{c['ch']} [{len(allt)}|{good}] {c['title']}")

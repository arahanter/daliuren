import re, subprocess, os, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
from html.parser import HTMLParser

class T(HTMLParser):
    def __init__(self):
        super().__init__(); self.out=[]; self.skip=0; self.title=None
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip+=1
        if tag in ('p','div','br','h1','h2','h3','h4','li','tr'): self.out.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip: self.skip-=1
        if tag in ('p','div','h1','h2','h3','h4','li'): self.out.append('\n')
    def handle_data(self,d):
        if not self.skip: self.out.append(d)

def fetch(url):
    r=subprocess.run(['curl','-sS','-m','30','-A','Mozilla/5.0',url],capture_output=True,text=True)
    return r.stdout

def extract(h):
    p=T(); p.feed(h)
    txt=''.join(p.out); txt='\n'.join(l.strip() for l in txt.split('\n') if l.strip())
    return txt

start='https://www.shidianguji.com/zh/book/SK1599/chapter/1k1lql7vm29te'
url=start; seen=[]; n=0
while url and n<12:
    n+=1
    cid=url.rsplit('/',1)[-1]
    h=fetch(url)
    txt=extract(h)
    title=txt.split('識典古籍')[0].strip() if '識典古籍' in txt else ''
    open(f'data/pages/{n:02d}_{cid}.html','w',encoding='utf-8').write(h)
    open(f'data/pages/{n:02d}_{cid}.txt','w',encoding='utf-8').write(txt)
    print(n, cid, title, len(txt), flush=True)
    # find next-button href
    m=re.search(r'class="next-button"><a href="([^"]+)"[^>]*title="([^"]*)"',h)
    if not m:
        m=re.search(r'next-button[^>]*>\s*<a href="([^"]+)"[^>]*title="([^"]*)"',h)
    if not m:
        print("   no next link, stop"); break
    nxt,ntitle=m.group(1),m.group(2)
    print("   -> next:",ntitle,nxt, flush=True)
    if nxt in seen: print("   loop, stop"); break
    seen.append(nxt)
    url='https://www.shidianguji.com'+nxt if nxt.startswith('/') else nxt

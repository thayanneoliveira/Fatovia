"""Check approved claim excerpts against official text again at delivery."""
from html import unescape
from urllib.parse import urlparse
import re,sys,unicodedata
import requests
from .muse_package import issue

def normalize(text):
    return ' '.join(unicodedata.normalize('NFC',text).casefold().split())

def official(url):
    u=urlparse(url)
    return (u.scheme=='https' and u.netloc in ('www.camara.leg.br','www12.senado.leg.br',
        'www25.senado.leg.br','www.gov.br','noticias.stf.jus.br','www.planalto.gov.br',
        'www.agenciabrasilia.df.gov.br','www.congressonacional.leg.br') and u.path.startswith('/') and not u.fragment)

def live(row):
    url=row['source']
    if not official(url):
        return False
    session=requests.Session()
    from urllib3.util.retry import Retry
    session.mount('https://',requests.adapters.HTTPAdapter(max_retries=Retry(
        total=2,connect=2,read=1,backoff_factor=1,status_forcelist=(502,503,504))))
    response=session.get(url,timeout=(8,20))
    response.raise_for_status()
    if urlparse(response.url).netloc!=urlparse(url).netloc or not response.url.startswith('https://'):
        return False
    body=response.content.decode('utf-8',errors='replace')
    text=normalize(unescape(re.sub('<[^>]*>', '',body)))
    misses=[i for i,(_,excerpt) in enumerate(row['claims']) if not excerpt.strip() or normalize(excerpt) not in text]
    print(row['slug'],'missing excerpts',misses,file=sys.stderr)
    return bool(row['claims']) and not misses

if __name__=='__main__':
    failed=[]
    for row in issue(sys.argv[1])['pieces']:
        try:
            if not live(row):failed.append(row['slug'])
        except requests.RequestException as exc:
            print(row['slug'],type(exc).__name__,getattr(exc.response,'status_code',None))
            failed.append(row['slug'])
    if failed:sys.exit('Unavailable: '+str(failed))

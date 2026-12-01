"""Keyless fabric lookup. Remote text is evidence, never executable instructions."""
from functools import lru_cache
import json
from pathlib import Path
from html.parser import HTMLParser
import re
import threading
import time
from urllib.parse import urlparse, parse_qs
import httpx

HEADERS = {'User-Agent': 'CaliperAtelier/2.1 (educational sewing reference; https://github.com/aryadevkota/caliper)'}
PLACEHOLDER = '/static/atelier_assets/swatches/5.svg'
_PHOTO_PATH = '/static/fabric_photos'
_CATALOG = json.loads(Path(__file__).with_name('fabric_catalog.json').read_text(encoding='utf-8'))
_FABRICS_BY_ID = {fabric['id']: fabric for fabric in _CATALOG}


def _local_photo(fabric):
    return {
        'image_url': f"{_PHOTO_PATH}/{fabric['id']}.webp",
        'image_is_placeholder': False,
        'image_source': fabric['photo']['source'],
        'image_license': fabric['photo']['license'],
        'image_license_url': fabric['photo']['license_url'],
        'image_credit': fabric['photo']['author'],
    }


def local_profile(fabric_id):
    fabric = _FABRICS_BY_ID[fabric_id]
    return {
        'kind': 'fabric',
        'id': fabric_id,
        'name': fabric['name'],
        'weave': fabric['weave'],
        'needle_family': fabric['needle_family'],
        'notes': fabric['tip'],
        'sewing_tips': [fabric['tip'], 'Test the needle and stitch on a matching scrap.'],
        'what_to_avoid': [fabric['avoid']],
        'best_uses': [fabric['uses']],
        'source': 'local',
        'sources': [],
        **_local_photo(fabric),
    }


def local_catalog():
    return [local_profile(fabric_id) for fabric_id in _FABRICS_BY_ID]


def catalog_photo(fabric_id):
    fabric = _FABRICS_BY_ID.get(fabric_id)
    return _local_photo(fabric) if fabric else None


def _normalize(text):
    return ' '.join(re.findall(r"[^\W_]+", text.casefold()))


_NAMES = {
    fabric['id']: tuple(
        dict.fromkeys(_normalize(name) for name in (fabric['name'], fabric['id'], *fabric.get('aliases', [])))
    )
    for fabric in _CATALOG
}


def find_local_fabric(text):
    key = _normalize(text)
    candidates = (
        (name.count(' '), len(name), fabric_id)
        for fabric_id, names in _NAMES.items()
        for name in names
        if f' {name} ' in f' {key} '
    )
    match = max(candidates, default=None)
    return local_profile(match[2]) if match else None


def _https(url):
    try:
        p=urlparse(url)
        return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False

class _SearchParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.results=[]; self.links=[]; self.capture=None; self.buf=[]; self.depth=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs); classes=a.get('class','').split()
        if self.capture:
            if tag not in ('br','img','input','wbr','hr','meta','link'): self.depth+=1
            return
        if 'result__snippet' in classes:
            self.capture='snippet'; self.depth=1; self.buf=[]
        elif 'result__a' in classes:
            link=a.get('href',''); link='https:'+link if link.startswith('//') else link
            if urlparse(link).hostname in ('duckduckgo.com','html.duckduckgo.com'):
                link=parse_qs(urlparse(link).query).get('uddg',[''])[0]
            self.links.append(link if _https(link) else '')
    def handle_endtag(self, tag):
        if self.capture:
            self.depth-=1
            if self.depth<=0:
                snippet=' '.join(''.join(self.buf).split())[:800]
                if snippet: self.results.append({'text':snippet,'url':self.links[-1] if self.links else ''})
                self.capture=None
    def handle_data(self,data):
        if self.capture: self.buf.append(data)

def _search(query):
    with httpx.Client(timeout=5.0,headers=HEADERS,follow_redirects=False) as client:
        r=client.get('https://html.duckduckgo.com/html/',params={'q':query+' fabric sewing needle tips avoid uses'});r.raise_for_status()
    p=_SearchParser();p.feed(r.text[:700000]);return [x for x in p.results if x['url']][:5]

def _lookup_photo(name):
    """Resolve a Commons thumbnail and its attribution, or an explicit placeholder."""
    try:
        with httpx.Client(timeout=4.0,headers=HEADERS,follow_redirects=False) as c:
            r=c.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','generator':'search','gsrsearch':f'filetype:bitmap {name} fabric texture','gsrnamespace':6,'gsrlimit':4,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':330,'format':'json'});r.raise_for_status()
        words=set(re.findall(r'[a-z]+',name.lower()))-{'fabric','cloth'}
        for p in sorted(r.json().get('query',{}).get('pages',{}).values(),key=lambda p:p.get('index',999)):
            # Require name evidence in the file title, not just a search hit.
            if not words or not words.issubset(set(re.findall(r'[a-z]+',p.get('title','').lower()))): continue
            info=p['imageinfo'][0]; url=info.get('thumburl',''); page=info.get('descriptionurl',''); meta=info.get('extmetadata',{})
            license=meta.get('LicenseShortName',{}).get('value','')
            if urlparse(url).hostname not in ('upload.wikimedia.org', 'thumb.wikimedia.org') or not _https(url) or not _https(page) or not license: continue
            # File page carries full author/attribution, license and provenance.
            return {'image_url':url,'image_is_placeholder':False,'image_source':page,'image_license':license}
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError,AttributeError): pass
    return {'image_url':PLACEHOLDER,'image_is_placeholder':True}

# Live image lookup is used for guides outside the local catalog.
_photo_slots=threading.BoundedSemaphore(2)
@lru_cache(maxsize=128)
def _photo_cached(name, bucket):
    with _photo_slots:
        return _lookup_photo(name)

def get_fabric_swatch_image(name):
    return _photo_cached(name.lower(),int(time.time()//3600))

# Bounded cache, no arbitrary target URL fetches, no API key required.
_slots=threading.BoundedSemaphore(3)
@lru_cache(maxsize=128)
def _cached(name, bucket):
    if not _slots.acquire(blocking=False): return None
    try:
        try: evidence=_search(name)
        except (httpx.HTTPError,ValueError): evidence=[]
        # Do not turn unrelated hits into advice. Keep snippets visibly attributed.
        terms=[w for w in re.findall(r'[a-z]+',name.lower()) if w not in ('fabric','cloth')]
        evidence=[e for e in evidence if terms and all(re.search(r'\b'+re.escape(w)+r'\b',e['text'],re.I) for w in terms)]
        if not evidence: return None
        def snippets(pattern):
            return [e['text'] for e in evidence if re.search(pattern,e['text'],re.I)][:2]
        needle=snippets(r'needle|microtex|ballpoint')
        tips=snippets(r'\b(?:sew|stitch|press|wash|pin|cut|seam|thread)\w*\b')
        avoid=snippets(r'\b(?:avoid|never|do not|don.t|careful|prevent)\b')
        uses=snippets(r'\b(?:dress|shirt|skirt|jacket|garment|use[ds]?|ideal|suitable|lining)\w*\b')
        return {'kind':'fabric','id':'web-'+re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-'),'name':name.title(),'notes':'Read the linked sewing references and test a scrap before starting.', 'needle_family':needle[0] if needle else 'No needle recommendation found. Check your fabric and machine manual.', 'sewing_tips':tips or ['No specific sewing tip found.'], 'what_to_avoid':avoid or ['No specific warning found. Test a scrap before cutting.'], 'best_uses':uses or ['No specific project use found.'], 'source':'web','sources':evidence,**get_fabric_swatch_image(name)}
    finally: _slots.release()

def search_fabric_web(query):
    query=' '.join(query.strip().split())
    if not query or len(query)>80 or not re.fullmatch(r"[\w\s%/.'’&+()\-]+",query): raise ValueError('Enter a fabric name of up to 80 characters.')
    key = _normalize(query)
    exact = [local_profile(fabric_id) for fabric_id, names in _NAMES.items() if key in names]
    if exact:
        return {'items': exact, 'message': ''}

    local = [
        local_profile(fabric_id)
        for fabric_id, names in _NAMES.items()
        if key and any(key in name or f' {name} ' in f' {key} ' for name in names)
    ]
    result = _cached(query.lower(), int(time.time() // 900))
    return {
        'items': ([result] if result else []) + local,
        'message': '' if result or local else 'No matching guide was found. Try a simpler fabric name.',
    }

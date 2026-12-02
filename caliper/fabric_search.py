"""Keyless fabric lookup and universal fabric construction analyzer.

Remote text is evidence only, never executable instructions.
"""
from functools import lru_cache
import json
from pathlib import Path
from html.parser import HTMLParser
import re
import threading
import time
from urllib.parse import urlparse, parse_qs, quote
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
    if not key:
        return None
    exact = next((fid for fid, names in _NAMES.items() if key in names), None)
    if exact:
        return local_profile(exact)
    candidates = [
        (name.count(' '), len(name), fabric_id)
        for fabric_id, names in _NAMES.items()
        for name in names
        if name and f' {name} ' in f' {key} '
    ]
    if not candidates:
        return None
    _, _, best_id = max(candidates)
    best_weave = _FABRICS_BY_ID[best_id]['weave']
    # Do not force a woven catalog match when the query explicitly specifies a knit/coated/pile/lace construction.
    if best_weave == 'woven' and any(w in key.split() for w in ('knit', 'jersey', 'interlock', 'ponte', 'scuba', 'rib', 'fleece', 'terry', 'tricot', 'spandex', 'elastane', 'lycra', 'lace', 'tulle', 'mesh', 'velvet', 'leather', 'vinyl', 'waxed', 'coated')):
        return None
    if best_weave == 'knit' and any(w in key.split() for w in ('woven', 'twill', 'poplin', 'taffeta', 'organza', 'chiffon', 'satin')):
        return None
    return local_profile(best_id)


def search_local_catalog(query):
    """Rank local catalog matches immediately without network calls."""
    key = _normalize(query)
    if not key:
        return []
    tokens = [t for t in key.split() if t not in ('fabric', 'cloth', 'material')]
    scored = []
    for fabric in _CATALOG:
        fid = fabric['id']
        names = _NAMES[fid]
        haystack = _normalize(' '.join((
            fabric['name'],
            ' '.join(fabric.get('aliases', [])),
            fabric['weave'],
            fabric['needle_family'],
            fabric['uses'],
            fabric['tip'],
        )))
        if key in names:
            score = (4, len(fabric['name']))
        elif any(n.startswith(key) for n in names):
            score = (3, -len(fabric['name']))
        elif any(key in n or f' {n} ' in f' {key} ' for n in names):
            score = (2, -len(fabric['name']))
        elif tokens and all(re.search(r'\b' + re.escape(t), haystack) for t in tokens):
            score = (1, -len(fabric['name']))
        else:
            continue
        scored.append((score, fid))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [local_profile(fid) for _, fid in scored]


def _swatch_url(name, weave):
    return f"/api/fabrics/swatch?name={quote(name, safe='')}&weave={quote(weave, safe='')}"


def analyze_custom_fabric(name, *, construction=None, weight=None, stretch=None):
    """Synthesize accurate sewing guidance for any arbitrary fabric name or fiber blend."""
    clean_name = ' '.join(name.strip().split())
    if not clean_name:
        raise ValueError('Enter a fabric name.')
    lower = clean_name.casefold()

    # 1. Extract quantitative weight cues (GSM, oz, denier)
    gsm = None
    m_gsm = re.search(r'\b(\d+(?:\.\d+)?)\s*gsm\b', lower)
    m_oz = re.search(r'\b(\d+(?:\.\d+)?)\s*oz\b', lower)
    m_den = re.search(r'\b(\d{2,4})\s*d\b', lower)
    if m_gsm:
        gsm = float(m_gsm.group(1))
    elif m_oz:
        gsm = float(m_oz.group(1)) * 33.906
    elif m_den:
        den = int(m_den.group(1))
        gsm = 45.0 if den <= 50 else 120.0 if den <= 150 else 280.0 if den <= 400 else 420.0

    # 2. Construction detection (respecting explicit user override)
    c_override = (construction or '').strip().lower()
    if c_override in ('woven', 'knit', 'lace', 'net', 'pile', 'coated', 'nonwoven', 'foam-backed', 'textured'):
        weave = c_override
    elif c_override == 'sheer':
        weave = 'woven'
    elif any(k in lower for k in ('lace', 'guipure', 'chantilly', 'alencon', 'alençon', 'eyelet', 'broderie')):
        weave = 'lace'
    elif any(k in lower for k in ('tulle', 'mesh', 'net', 'bobbinet', 'marquisette', 'crinoline', 'illusion')):
        weave = 'net'
    elif any(k in lower for k in ('neoprene', 'scuba foam')):
        weave = 'foam-backed'
    elif any(k in lower for k in ('leather', 'suede', 'nubuck', 'vinyl', 'pvc', 'pu ', 'patent', 'oilcloth', 'waxed', 'oilskin', 'laminated', 'pul', 'cork', 'gore-tex', 'goretex', 'hardshell', 'waterproof', 'coated', 'softshell')):
        weave = 'coated'
    elif any(k in lower for k in ('felt', 'interfacing', 'stabilizer', 'fusible', 'batting', 'wadding', 'tyvek', 'nonwoven', 'kraft-tex')):
        weave = 'nonwoven'
    elif any(k in lower for k in ('velvet', 'velveteen', 'corduroy', 'velour', 'minky', 'sherpa', 'faux fur', 'fur', 'shearling', 'plush', 'terry', 'chenille', 'panne')):
        weave = 'pile'
    elif any(k in lower for k in ('knit', 'jersey', 'interlock', 'ponte', 'scuba', 'rib', 'french terry', 'fleece', 'lycra', 'spandex', 'elastane', 'tricot', 'hacci', 'milano', 'pointelle', 'cable', 'sweater', 'bullet', 'swim')):
        weave = 'knit'
    elif any(k in lower for k in ('pique', 'piqué', 'waffle', 'thermal')):
        weave = 'textured'
    else:
        weave = 'woven'

    # 3. Stretch detection
    s_override = (stretch or '').strip().lower()
    has_elastane = any(k in lower for k in ('spandex', 'elastane', 'lycra', 'stretch', '4-way', '2-way', 'compression', 'power mesh'))
    if s_override in ('high', 'moderate', 'none'):
        stretch_band = s_override
    elif weave == 'knit' or (has_elastane and weave != 'woven'):
        stretch_band = 'high' if any(k in lower for k in ('lycra', 'spandex', 'elastane', 'swim', '4-way', 'rib', 'power', 'scuba', 'jersey')) else 'moderate'
    elif has_elastane:
        stretch_band = 'moderate'
    else:
        stretch_band = 'none'

    # 4. Weight detection
    w_override = (weight or '').strip().lower()
    is_sheer = c_override == 'sheer' or weave in ('lace', 'net') or any(k in lower for k in ('chiffon', 'organza', 'organdy', 'voile', 'georgette', 'habotai', 'batiste', 'gauze', 'sheer', 'translucent', 'ultralight', 'gossamer', 'silnylon', 'cheesecloth'))
    is_heavy = any(k in lower for k in ('denim', 'canvas', 'duck', 'sailcloth', 'cordura', 'ballistic', 'melton', 'boiled wool', 'heavy', 'upholstery', 'leather', 'nubuck', 'waxed', 'buckram', 'haircloth', 'sherpa', 'faux fur', 'tweed', 'coating', 'outerwear'))
    is_light = any(k in lower for k in ('lawn', 'poplin', 'challis', 'charmeuse', 'crepe', 'crêpe', 'habotai', 'cupro', 'bemberg', 'tricot', 'light', 'lightweight', 'fine', 'lining', 'shirting'))
    if w_override in ('ultralight', 'light', 'medium', 'heavy', 'extra_heavy'):
        weight_band = w_override
    elif gsm is not None:
        weight_band = 'ultralight' if gsm < 85 else 'light' if gsm < 150 else 'medium' if gsm < 280 else 'heavy' if gsm < 400 else 'extra_heavy'
    elif is_sheer:
        weight_band = 'ultralight'
    elif is_heavy:
        weight_band = 'heavy'
    elif is_light:
        weight_band = 'light'
    else:
        weight_band = 'medium'

    # 5. Fiber sensitivities
    is_protein = any(k in lower for k in ('silk', 'wool', 'merino', 'cashmere', 'alpaca', 'mohair', 'angora', 'camel', 'vicuna'))
    is_cellulose = any(k in lower for k in ('cotton', 'linen', 'hemp', 'ramie', 'bamboo', 'rayon', 'viscose', 'modal', 'tencel', 'lyocell', 'cupro', 'bemberg', 'boro'))
    is_synthetic = any(k in lower for k in ('poly', 'nylon', 'acrylic', 'spandex', 'elastane', 'lycra', 'acetate', 'vinyl', 'pvc', 'pu', 'neoprene', 'gore-tex', 'goretex', 'tyvek', 'fleece', 'minky', 'scuba', 'metallic', 'lurex'))
    is_hide_or_coated = weave in ('coated', 'foam-backed') or any(k in lower for k in ('leather', 'suede', 'nubuck', 'vinyl', 'oilcloth', 'waxed', 'pul', 'cork', 'laminated'))
    is_satin_smooth = any(k in lower for k in ('satin', 'charmeuse', 'sateen', 'habotai', 'taffeta', 'mikado', 'cupro', 'bemberg', 'silk'))

    # 6. Needle family & size selection
    if any(k in lower for k in ('leather', 'suede', 'nubuck')) and 'faux' not in lower and 'microsuede' not in lower:
        needle_family = 'Leather wedge-point (90/14–100/16)'
    elif weave == 'knit' or stretch_band in ('moderate', 'high'):
        if stretch_band == 'high' or has_elastane or is_synthetic:
            size = '70/10–75/11' if weight_band in ('ultralight', 'light') else '75/11–80/12'
            needle_family = f'Stretch or Ballpoint ({size})'
        else:
            size = '75/11' if weight_band in ('ultralight', 'light') else '80/12–90/14'
            needle_family = f'Ballpoint ({size})'
    elif weight_band in ('heavy', 'extra_heavy'):
        size = '100/16–110/18' if weight_band == 'extra_heavy' else '90/14–100/16'
        needle_family = f'Jeans / Denim ({size})' if not is_hide_or_coated else f'Jeans or Microtex ({size})'
    elif is_sheer or is_satin_smooth or weave in ('lace', 'net') or weight_band == 'ultralight':
        size = '60/8–70/10' if weight_band == 'ultralight' else '70/10–80/12'
        needle_family = f'Microtex ({size})'
    else:
        size = '70/10–80/12' if weight_band == 'light' else '80/12–90/14'
        needle_family = f'Universal or Microtex ({size})' if is_synthetic else f'Universal ({size})'

    # 7. Tailored sewing tips, warnings, and best uses
    tips = []
    avoid = []

    if weave == 'knit' or stretch_band != 'none':
        tips.append('Use a narrow zigzag, lightning stitch, or stretch stitch with polyester thread so seams flex without popping.')
        if weight_band in ('ultralight', 'light') or any(k in lower for k in ('bamboo', 'rayon', 'modal', 'viscose')):
            tips.append('Stabilize shoulder and neckline seams with clear elastic or fusible stay tape, and let draped hems hang before trimming.')
        else:
            tips.append('Use a walking foot or slightly reduced presser foot pressure so layers feed evenly without waving.')
        avoid.append('Avoid sewing weight-bearing or fitted seams with a rigid straight stitch or pulling the fabric through the feed dogs.')
    elif is_hide_or_coated:
        tips.append('Use sewing clips instead of pins, a Teflon/nonstick or roller foot, and a longer 3.0–4.0 mm stitch length to prevent tearing.')
        if any(k in lower for k in ('gore-tex', 'goretex', 'hardshell', 'pul', 'waterproof')):
            tips.append('Seal stitched seams with iron-on waterproof seam tape or liquid seam sealer where moisture resistance matters.')
        avoid.append('Avoid direct hot iron contact, pins outside the seam allowance, or short dense stitches that perforate the surface.')
    elif is_sheer or weave in ('lace', 'net'):
        tips.append('Place tissue paper or wash-away stabilizer underneath seams to stop delicate threads from pulling into the throat plate.')
        tips.append('Finish translucent seam allowances cleanly with narrow French seams, rolled hems, or motif-matched zigzag joins.')
        avoid.append('Avoid blunt needles, heavy thread, or bulky enclosed seams that show through sheer layers.')
    elif weave == 'pile':
        tips.append('Cut all pattern pieces with the nap running in the same direction, and hand-baste or use a walking foot to prevent pile creep.')
        tips.append('Press gently from the wrong side over a fluffy towel or velvet needle board so raised fibers stay plush.')
        avoid.append('Avoid pressing the pile face flat or cutting paired pieces in opposite nap directions.')
    elif weight_band in ('heavy', 'extra_heavy'):
        tips.append('Lengthen stitches to 3.0–3.5 mm, grade bulky interior allowances, and use a hump jumper over thick seam intersections.')
        avoid.append('Avoid forcing thick multi-layer stacks with a thin 70/10–75/11 needle, which risks needle deflection.')
    else:
        tips.append('Test upper tension and stitch length (2.2–2.8 mm) on a two-layer scrap along both grain and cross-grain.')
        if is_satin_smooth:
            tips.append('Cut single-layer over tissue paper if slippery, and pin strictly inside seam allowances.')
        else:
            tips.append('Staystitch curved necklines and finish raw woven edges with pinking, French seams, or an overcast stitch.')
        avoid.append('Avoid skipping a scrap test for puckering or seam slippage before stitching visible seams.')

    if is_protein:
        tips.append('Press with a damp press cloth at wool/silk heat and avoid water spotting or heavy steam without testing first.')
        avoid.append('Avoid hot dry pressing directly on protein fibers, which causes scorch shine or felting.')
    elif is_cellulose and not is_hide_or_coated:
        tips.append('Prewash in the temperature you plan to launder the finished piece, as plant and regenerated cellulose fibers shrink noticeably.')
        if any(k in lower for k in ('rayon', 'viscose', 'cupro', 'bemberg')):
            avoid.append('Avoid wringing or stretching wet rayon/viscose, as regenerated fibers weaken when saturated.')
    elif is_synthetic and not is_hide_or_coated:
        avoid.append('Avoid high iron temperatures that can glaze or melt synthetic yarns.')

    if weave == 'knit' or stretch_band == 'high':
        uses = 'Fitted tops, T-shirts, activewear, loungewear and draped knit dresses'
    elif is_hide_or_coated:
        uses = 'Structured bags, outerwear, rain gear, wallets and rugged accessories'
    elif is_sheer or weave in ('lace', 'net'):
        uses = 'Overlays, sheer blouses, bridal details, trims and lined occasionwear'
    elif weave == 'pile':
        uses = 'Cozy outerwear, jackets, trousers, blankets and plush accessories'
    elif weight_band in ('heavy', 'extra_heavy'):
        uses = 'Coats, structured trousers, totes, upholstery and workwear'
    elif weight_band in ('ultralight', 'light'):
        uses = 'Blouses, fluid dresses, shirts, scarves and breathable linings'
    else:
        uses = 'Shirts, dresses, trousers, skirts and everyday home sewing'

    slug = re.sub(r'[^a-z0-9]+', '-', lower).strip('-') or 'custom-fabric'
    display_name = clean_name if any(c.isupper() for c in clean_name) else clean_name.title()
    return {
        'kind': 'fabric',
        'id': f'custom-{slug}',
        'name': display_name,
        'weave': weave,
        'needle_family': needle_family,
        'notes': tips[0],
        'sewing_tips': tips,
        'what_to_avoid': avoid,
        'best_uses': [uses],
        'source': 'local',
        'sources': [],
        'image_url': _swatch_url(display_name, weave),
        'image_is_placeholder': False,
        'image_source': f'caliper://custom/{slug}',
        'image_license': 'CC0',
        'image_license_url': '',
        'image_credit': 'Caliper Textile Studio',
    }


def _https(url):
    try:
        p = urlparse(url)
        return p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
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
    with httpx.Client(timeout=3.5, headers=HEADERS, follow_redirects=False) as client:
        r = client.get('https://html.duckduckgo.com/html/', params={'q': query + ' fabric sewing needle tips avoid uses'})
        r.raise_for_status()
    p = _SearchParser()
    p.feed(r.text[:700000])
    return [x for x in p.results if x['url']][:5]


def _lookup_photo(name):
    """Resolve a Commons thumbnail or deterministic studio macro swatch."""
    try:
        with httpx.Client(timeout=3.0, headers=HEADERS, follow_redirects=False) as c:
            r = c.get(
                'https://commons.wikimedia.org/w/api.php',
                params={
                    'action': 'query', 'generator': 'search',
                    'gsrsearch': f'filetype:bitmap {name} fabric texture',
                    'gsrnamespace': 6, 'gsrlimit': 4, 'prop': 'imageinfo',
                    'iiprop': 'url|extmetadata', 'iiurlwidth': 330, 'format': 'json',
                },
            )
            r.raise_for_status()
        words = set(re.findall(r'[a-z]+', name.lower())) - {'fabric', 'cloth'}
        for p in sorted(r.json().get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 999)):
            if not words or not words.issubset(set(re.findall(r'[a-z]+', p.get('title', '').lower()))):
                continue
            info = p['imageinfo'][0]
            url = info.get('thumburl', '')
            page = info.get('descriptionurl', '')
            meta = info.get('extmetadata', {})
            license = meta.get('LicenseShortName', {}).get('value', '')
            if urlparse(url).hostname not in ('upload.wikimedia.org', 'thumb.wikimedia.org') or not _https(url) or not _https(page) or not license:
                continue
            return {'image_url': url, 'image_is_placeholder': False, 'image_source': page, 'image_license': license}
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        pass
    analyzed = analyze_custom_fabric(name)
    return {
        'image_url': analyzed['image_url'],
        'image_is_placeholder': False,
        'image_source': analyzed['image_source'],
        'image_license': analyzed['image_license'],
        'image_credit': analyzed['image_credit'],
    }


_photo_slots = threading.BoundedSemaphore(2)


@lru_cache(maxsize=128)
def _photo_cached(name, bucket):
    with _photo_slots:
        return _lookup_photo(name)


def get_fabric_swatch_image(name):
    return _photo_cached(name.lower(), int(time.time() // 3600))


_slots = threading.BoundedSemaphore(3)


@lru_cache(maxsize=128)
def _cached(name, bucket):
    if not _slots.acquire(blocking=False):
        return None
    try:
        try:
            evidence = _search(name)
        except (httpx.HTTPError, ValueError):
            evidence = []
        terms = [w for w in re.findall(r'[a-z]+', name.lower()) if w not in ('fabric', 'cloth')]
        evidence = [e for e in evidence if terms and all(re.search(r'\b' + re.escape(w) + r'\b', e['text'], re.I) for w in terms)]
        if not evidence:
            return None

        def snippets(pattern):
            return [e['text'] for e in evidence if re.search(pattern, e['text'], re.I)][:2]

        base = analyze_custom_fabric(name)
        needle = snippets(r'needle|microtex|ballpoint')
        tips = snippets(r'\b(?:sew|stitch|press|wash|pin|cut|seam|thread)\w*\b')
        avoid = snippets(r'\b(?:avoid|never|do not|don.t|careful|prevent)\b')
        uses = snippets(r'\b(?:dress|shirt|skirt|jacket|garment|use[ds]?|ideal|suitable|lining)\w*\b')
        return {
            **base,
            'id': 'web-' + re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'),
            'needle_family': needle[0] if needle else base['needle_family'],
            'sewing_tips': tips or base['sewing_tips'],
            'what_to_avoid': avoid or base['what_to_avoid'],
            'best_uses': uses or base['best_uses'],
            'source': 'web',
            'sources': evidence,
            'image_url': _swatch_url(base['name'], base['weave']),
            'image_is_placeholder': False,
        }
    finally:
        _slots.release()


def validate_fabric_query(query):
    clean = ' '.join(query.strip().split())
    if not clean or len(clean) > 80 or not re.fullmatch(r"[\w\s%/.'’&+()\-]+", clean):
        raise ValueError('Enter a fabric name of up to 80 characters.')
    return clean


def search_fabric_web(query, *, include_web=True):
    query = validate_fabric_query(query)
    key = _normalize(query)
    exact = [local_profile(fabric_id) for fabric_id, names in _NAMES.items() if key in names]
    if exact:
        related = [item for item in search_local_catalog(query) if item['id'] != exact[0]['id']]
        return {'items': exact + related[:12], 'message': ''}

    local = search_local_catalog(query)
    web_item = _cached(query.lower(), int(time.time() // 900)) if include_web else None
    custom_item = web_item or analyze_custom_fabric(query)
    return {'items': [custom_item] + local, 'message': ''}

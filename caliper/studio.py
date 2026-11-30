"""Bounded, local sewing reference and parametric drafting tools."""
import json
import math
import re

try:
    import httpx
except ImportError:  # The local reference remains available without network extras.
    httpx = None

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

FABRICS = {
    'poplin': ('woven', 'Usually stable; prewash and test pressing.', 'Universal or Microtex'),
    'denim': ('woven', 'Use a scrap with the same layer count; avoid forcing thick seams.', 'Jeans'),
    'chiffon': ('woven', 'Handle gently; test fine thread and a narrow hem.', 'Microtex'),
    'jersey': ('knit', 'Measure stretch and recovery; use a stretch-compatible seam.', 'Ballpoint or Stretch'),
    'linen': ('woven', 'Prewash; test fraying and pressing.', 'Universal'),
    'muslin': ('woven', 'Useful for test garments; match drape to final fabric.', 'Universal'),
    'canvas': ('woven', 'Check machine capacity at folded seams.', 'Jeans or Universal'),
    'satin': ('woven', 'Use fine pins within allowances; test needle marks and seam slippage.', 'Microtex'),
    'organza': ('woven', 'Use fine thread and finish transparent seam allowances neatly.', 'Microtex'),
    'fleece': ('knit', 'Check thickness at seams and avoid stretching edges.', 'Ballpoint or Universal, depending on construction'),
    'corduroy': ('pile', 'Cut all pieces with the same nap; press from the wrong side with a soft support.', 'Universal or Jeans'),
    'twill': ('woven', 'Test topstitching and needle size on actual layer count.', 'Universal or Jeans'),
    'interlock': ('knit', 'Measure actual stretch and use stretch-compatible seams.', 'Ballpoint or Stretch'),
    'velvet': ('pile', 'Cut with consistent nap; test pressing on scraps.', 'Depends on backing'),
}

FABRIC_IMAGES = {
    'poplin':'TS-07','denim':'TS-04','chiffon':'TS-06','jersey':'TS-01',
    'linen':'TS-02','muslin':'TS-05','canvas':'TS-15','satin':'TS-11',
}

BEST_USES = {
    'poplin':['Shirts, blouses, dresses, linings, and lightweight home sewing.'],
    'denim':['Jeans, jackets, structured skirts, bags, and durable workwear.'],
    'chiffon':['Sheer overlays, scarves, sleeves, and softly gathered occasionwear.'],
    'jersey':['T-shirts, knit dresses, leggings, loungewear, and soft underwear.'],
    'linen':['Breathable shirts, dresses, trousers, aprons, and summer separates.'],
    'muslin':['Toiles, fitting samples, lightweight linings, and test projects.'],
    'canvas':['Bags, aprons, utility projects, cushions, and structured outer layers.'],
    'satin':['Occasionwear, bias skirts, lingerie, linings, and decorative details.'],
}


def _slug(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-') or 'fabric'


def _fabric_profile(key: str, display_name: str | None = None, image_url: str | None = None, source: str = 'local') -> dict:
    weave, notes, needle = FABRICS[key]
    avoid = {
        'denim':['Do not force bulky seam crossings; grade or hammer allowances first.'],
        'chiffon':['Avoid blunt needles, long stitches, and pulling the fabric while sewing.'],
        'jersey':['Avoid stretching the seam or using a blunt universal needle.'],
        'satin':['Avoid visible pinning, high heat, and repeated unpicking.'],
    }.get(key,['Avoid cutting before prewashing or testing a seam on matching scrap.'])
    return {'id':_slug(display_name or key),'name':(display_name or key).title(),
            'image_url':image_url or f'/static/redesign-art/{FABRIC_IMAGES.get(key,"TS-03")}.webp',
            'needle_family':needle,'sewing_tips':[notes,'Test stitch length, tension, and pressing on matching scrap.'],
            'what_to_avoid':avoid,'best_uses':BEST_USES.get(key,['Choose projects that suit the fabric’s weight, stretch, and drape.']),
            'source':source}


def list_fabric_profiles() -> list[dict]:
    """Return the eight curated, useful offline starting points."""
    return [_fabric_profile(k) for k in ('poplin','denim','chiffon','jersey','linen','muslin','canvas','satin')]


def get_fabric_swatch_image(fabric_name: str) -> str:
    """Resolve a representative textile image through Wikimedia, with a local fallback."""
    fallback=f'/static/redesign-art/{FABRIC_IMAGES.get(next((k for k in FABRIC_IMAGES if k in fabric_name.lower()),""),"TS-03")}.webp'
    if httpx is None: return fallback
    try:
        response=httpx.get('https://commons.wikimedia.org/w/api.php',params={
            'action':'query','generator':'search','gsrsearch':f'filetype:bitmap {fabric_name} fabric texture',
            'gsrnamespace':6,'gsrlimit':1,'prop':'imageinfo','iiprop':'url','format':'json'},
            headers={'User-Agent':'CaliperAtelier/2.0'},timeout=4.0,follow_redirects=True)
        response.raise_for_status()
        pages=response.json().get('query',{}).get('pages',{})
        for page in pages.values():
            url=(page.get('imageinfo') or [{}])[0].get('url')
            if isinstance(url,str) and url.startswith('https://'): return url
    except Exception:
        pass
    return fallback


def search_fabric_web(fabric_name: str, api_key: str | None = None) -> dict:
    """Build keyless fabric guidance from search snippets, with deterministic fallback.

    The optional key is accepted for API compatibility but is never persisted.  The
    current extraction stays deterministic so the Swatchbook works identically offline.
    """
    query=fabric_name.strip()[:80]
    if not query: raise ValueError('Enter a fabric name')
    local=next((k for k in FABRICS if k in query.lower()),None)
    if local: return _fabric_profile(local, query, source='local')
    snippets=[]
    if DDGS is not None:
        try:
            snippets=[str(r.get('body','')) for r in DDGS().text(
                f'{query} fabric sewing guide needle size tips best uses',max_results=5) if r.get('body')]
        except Exception:
            snippets=[]
    corpus=' '.join(snippets).lower()
    knit=any(word in corpus or word in query.lower() for word in ('knit','stretch','spandex','lycra','scuba'))
    delicate=any(word in corpus or word in query.lower() for word in ('silk','organza','voile','lace','sheer','delicate'))
    heavy=any(word in corpus or word in query.lower() for word in ('heavy','upholstery','coating','duck','denim'))
    needle='Ballpoint or Stretch 75/11–90/14' if knit else 'Microtex (Sharp) 60/8–70/10' if delicate else 'Jeans 90/14–110/18' if heavy else 'Universal 70/10–90/14'
    tips=['Prewash when appropriate and test a complete seam on matching scrap.',
          'Match stitch length, thread, and presser-foot pressure to the actual weight and stretch.']
    if delicate: tips=['Use a fresh fine needle and a short 1.5–2.0 mm stitch.','Support slippery layers with tissue or washable stabilizer while sewing.']
    if knit: tips=['Measure stretch and recovery before cutting.','Use a narrow zigzag or stretch stitch and avoid stretching the seam.']
    return {'id':_slug(query),'name':query.title(),'image_url':get_fabric_swatch_image(query),'needle_family':needle,
            'sewing_tips':tips,'what_to_avoid':['Avoid committing project fabric before checking needle marks, feeding, and pressing on scrap.'],
            'best_uses':['Choose garments whose structure and ease match this fabric’s weight, stretch, and drape.'],
            'source':'web' if snippets else 'generated fallback'}


def lookup_fabric(fabric: str) -> str:
    """Retrieve local fabric guidance. fabric: common fabric name, such as cotton poplin."""
    key = next((k for k in FABRICS if k in fabric.lower()), None)
    if not key:
        return json.dumps({'kind': 'fabric', 'name': fabric, 'notes': 'Not in the local reference. Ask for weave, weight and stretch.'})
    weave, notes, needle = FABRICS[key]
    profile=_fabric_profile(key)
    return json.dumps({'kind': 'fabric', 'name': key, 'weave': weave, 'notes': notes, 'needle_family': needle,
                       'caution': 'Confirm actual weight and stretch; this is general guidance.',
                       'sewing_tips':profile['sewing_tips'],'what_to_avoid':profile['what_to_avoid'],'best_uses':profile['best_uses'],'image_url':profile['image_url']})


def _number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('Measurement outside supported range')
    return float(value)


def draft_pattern(waist: float, length: float, fullness: str, ease: float, seam_allowance: float, hem_allowance: float, unit: str) -> str:
    """Draft a circle skirt in two equal panels with side seams and a zipper opening. All measurements use unit (cm or in). fullness: quarter, half, or full. waist and length are body waist and finished skirt length; ease, seam_allowance and hem_allowance are explicit."""
    if unit not in ('cm', 'in') or fullness not in ('quarter', 'half', 'full'):
        raise ValueError('Choose cm or in and quarter, half or full')
    factor = 2.54 if unit == 'in' else 1
    w = _number(waist*factor, 30, 250)
    l = _number(length*factor, 10, 150)
    e = _number(ease*factor, 0, 30)
    s = _number(seam_allowance*factor, 0, 5)
    h = _number(hem_allowance*factor, 0, 10)
    fraction = {'quarter': .25, 'half': .5, 'full': 1}[fullness]
    radius = (w+e)/(2*math.pi*fraction)
    if radius <= 2*s:
        raise ValueError('Waist radius must exceed twice the seam allowance')
    return json.dumps({'kind':'pattern','name':f'{fullness.title()} circle skirt','unit':'cm','waist':w,'length':l,'ease':e,'radius':radius,'outer_radius':radius+l,'cut_inner':radius-s,'cut_outer':radius+l+h,'seam_allowance':s,'hem_allowance':h,'panel_angle':math.pi*fraction,'panels':2,'notes':'Two equal panels; add the stated side seam allowance along both radial edges. Plan a zipper and separate waistband or facing. Print at actual size and verify the 5 cm square; use large-format printing or poster tiling in a separate print application. Check fit in a toile before cutting.'})


def estimate_yardage(pattern_width: float, pattern_height: float, fabric_width: float, pieces: int, unit: str) -> str:
    """Estimate conservative rectangular layout yardage for identical pattern pieces, without rotation. Dimensions must include allowances. unit: cm or in. pieces: integer count."""
    if unit not in ('cm','in') or type(pieces) is not int or not 1 <= pieces <= 20:
        raise ValueError('Invalid unit or piece count')
    f = 2.54 if unit == 'in' else 1
    w,h,fw = [_number(v*f,1,500) for v in (pattern_width,pattern_height,fabric_width)]
    across = int(fw//w)
    if not across:
        return json.dumps({'kind':'yardage','notes':'Piece does not fit the usable fabric width. Redraft panels or choose wider fabric.'})
    cm = math.ceil(pieces/across)*h
    return json.dumps({'kind':'yardage','meters':round(cm/100,3),'yards':round(cm/91.44,3),'notes':'Conservative rectangle layout only; excludes shrinkage, matching, waistband and additional pieces. Verify actual cutting layout.'})

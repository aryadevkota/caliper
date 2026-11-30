"""Bounded, local sewing reference and parametric drafting tools."""
import json
import math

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


def lookup_fabric(fabric: str) -> str:
    """Retrieve local fabric guidance. fabric: common fabric name, such as cotton poplin."""
    key = next((k for k in FABRICS if k in fabric.lower()), None)
    if not key:
        return json.dumps({'kind': 'fabric', 'name': fabric, 'notes': 'Try searching for this fabric in Swatchbook. Check its weave, weight and stretch.'})
    # Preserve the original tool name and fields while sharing the catalog guidance.
    from caliper.fabric_search import local_profile
    profile = local_profile(key)
    profile.update(name=key, caution='Check your actual fabric weight and stretch before sewing.')
    return json.dumps(profile)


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
    return json.dumps({'kind':'pattern','name':f'{fullness.title()} circle skirt','unit':'cm','waist':w,'length':l,'ease':e,'radius':radius,'outer_radius':radius+l,'cut_inner':radius-s,'cut_outer':radius+l+h,'seam_allowance':s,'hem_allowance':h,'panel_angle':math.pi*fraction,'panels':2,'notes':'Two equal panels; add the stated side seam allowance along both radial edges. Plan a zipper and separate waistband or facing. Print at actual size and verify the 5 cm square; use large-format printing or poster tiling in a separate print application. Make a practice skirt to check fit before cutting your final fabric.'})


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

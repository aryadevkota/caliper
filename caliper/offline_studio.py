"""Conservative explicit English measurement parsing for offline requests.

Missing fields deliberately fall through to a measurement form; no guessed values.
"""
import re

def parse_studio_request(goal):
    q = goal.lower()
    number = r'(\d+(?:\.\d+)?|\.\d+)'
    units = r'(cm|inches|inch|in)\b'
    def find(label):
        m = re.search(label + r'\s*(?:is|:|=|of)?\s*' + number + r'\s*' + units, q)
        if m:
            return float(m[1]), 'cm' if m[2]=='cm' else 'in'
    def normalized(values):
        if any(v is None for v in values): return None
        u = values[0][1]
        if any(v[1] != u for v in values): return None
        return [v[0] for v in values],u
    if 'yardage' in q:
        count = re.search(r'(\d+)\s+(?:identical\s+)?(?:rectangular\s+)?(?:pattern\s+)?pieces', q)
        dims = re.search(number+r'\s*'+units+r'\s+wide\s+and\s+'+number+r'\s*'+units+r'\s+long', q)
        width = find(r'(?:usable\s+)?(?:fabric\s+)?width')
        if count and dims and width and 'no rotation' in q and 'including allowances' in q:
            values = normalized([(float(dims[1]), 'cm' if dims[2]=='cm' else 'in'),(float(dims[3]),'cm' if dims[4]=='cm' else 'in'),width])
            if values:
                (w,h,fw),unit=values
                return 'estimate_yardage',dict(pattern_width=w,pattern_height=h,fabric_width=fw,pieces=int(count[1]),unit=unit)
        return None
    fullness = re.search(r'\b(quarter|half|full)[ -]circle\b',q)
    vals = normalized([find('(?:body )?waist'),find('(?:finished )?(?:skirt )?length'),find('(?:waist )?ease'),find('(?:side and waist )?seam allowance'),find('hem allowance')])
    if fullness and vals:
        (w,l,e,s,h),unit=vals
        return 'draft_pattern',dict(waist=w,length=l,fullness=fullness[1],ease=e,seam_allowance=s,hem_allowance=h,unit=unit)
    return None

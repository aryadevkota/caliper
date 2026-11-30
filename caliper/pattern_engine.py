"""Deterministic centimeter-based practice blocks, not a professional fit system.
Five shared block builders. Seam lines are Bézier curves; cutting offsets are
numerical approximations. Always sew a toile before cutting final fabric.
"""
from __future__ import annotations
from dataclasses import dataclass
from html import escape
import json
import math

SA=1.5
SIZE_CHART_CM={}
for size,b,w,h,s,t,i,a in [('XS',82,64,89,37,41,76,56),('S',87,69,94,38,42,77,57),('M',93,75,100,39,43,78,58),('L',100,82,107,41,44,78,59),('XL',108,90,115,42,45,79,60),('2XL',117,99,124,44,46,79,61),('3XL',126,109,134,45,47,80,62)]:
    SIZE_CHART_CM[size]=dict(bust=b,waist=w,hip=h,shoulder=s,torso_len=t,inseam=i,arm_len=a,upper_arm=round(b*.30),armhole_depth=round(b/6+4,1),neck=round(b*.38,1),hip_depth=20,rise=round(h*.25+3,1),thigh=round(h*.57,1),ankle=24,garment_length=60,skirt_length=60,shorts_length=20,brief_rise=round(h*.24,1))
FIELD_LABELS={'bust':'Bust / chest','waist':'Waist','hip':'Full hip','shoulder':'Shoulder width','torso_len':'Back neck to waist','arm_len':'Shoulder to wrist','upper_arm':'Upper arm circumference','armhole_depth':'Shoulder to underarm','neck':'Neck circumference','hip_depth':'Waist to full hip','rise':'Seated crotch depth','thigh':'Upper thigh circumference','inseam':'Inseam','ankle':'Ankle circumference','garment_length':'Finished length from shoulder','skirt_length':'Finished length from waist','shorts_length':'Finished inseam','brief_rise':'Waist to crotch depth'}
GARMENT_CATALOG={}
def add(id,label,cat,block,fields,**cfg):
    GARMENT_CATALOG[id]={'id':id,'label':label,'category':cat,'block':block,'required_fields':list(dict.fromkeys(fields.split())),**cfg}
# Tops and shirts; neckline and sleeve modifiers reuse the same fitted or loose block.
for id,label,neck,sleeve,fit in [
 ('classic_crew_tshirt','Classic crewneck T-shirt','crew','short','knit'),('vneck_tshirt','V-neck T-shirt','v','short','knit'),('scoop_tshirt','Scoop-neck T-shirt','scoop','short','knit'),('boat_tshirt','Boat-neck T-shirt','boat','short','knit'),('long_sleeve_tee','Long-sleeve T-shirt','crew','long','knit'),('cap_sleeve_tee','Relaxed cap-sleeve tee','crew','cap','loose'),('tank_top','Scoop-neck tank','scoop','none','knit'),('square_neck_top','Square-neck top','square','none','fitted'),('sweetheart_top','Sweetheart-neck top','sweetheart','none','fitted'),('fitted_vneck_shirt','Fitted V-neck shirt','v','long','fitted'),('fitted_peter_pan_blouse','Peter Pan collar blouse','peter_pan','long','fitted'),('mandarin_shirt','Mandarin collar shirt','mandarin','long','loose'),('classic_shirt','Classic collared shirt','shirt_collar','long','loose'),('short_sleeve_blouse','Short-sleeve blouse','crew','short','loose'),('puff_blouse','Puff-sleeve blouse','crew','puff','loose'),('three_quarter_blouse','Three-quarter sleeve blouse','boat','three_quarter','loose'),('boxy_top','Boxy woven top','boat','cap','loose')]:
    f='bust waist hip shoulder torso_len garment_length armhole_depth neck'+(' upper_arm arm_len' if sleeve!='none' else '')
    add(id,label,'Tops & shirts','bodice',f,neckline=neck,sleeve=sleeve,fit=fit)
for id,label,style in [('straight_skirt','Straight skirt','straight'),('a_line_skirt','A-line skirt','a_line'),('pencil_skirt','Pencil skirt','pencil'),('quarter_circle_skirt','Quarter-circle skirt','quarter'),('half_circle_skirt','Half-circle skirt','half'),('full_circle_skirt','Full-circle skirt','full'),('gathered_skirt','Gathered skirt','gathered'),('tiered_skirt','Two-tier gathered skirt','tiered'),('wrap_skirt','Wrap skirt','wrap')]:
    f='waist skirt_length'+(' hip hip_depth' if style in ('straight','a_line','pencil','wrap') else '')
    add(id,label,'Skirts','skirt',f,style=style)
for id,label,style in [('wide_leg_trousers','Wide-leg trousers','wide'),('straight_khaki','Straight-leg khakis','straight'),('tapered_trousers','Tapered trousers','tapered'),('relaxed_pants','Relaxed elastic-waist pants','relaxed'),('palazzo','Palazzo pants','palazzo'),('cropped_trousers','Cropped trousers','cropped'),('tailored_shorts','Tailored shorts','tailored_shorts'),('elastic_shorts','Elastic-waist shorts','elastic_shorts'),('bermuda_shorts','Bermuda shorts','bermuda'),('wide_shorts','Wide-leg shorts','wide_shorts')]:
    short='shorts' in style or style=='bermuda';add(id,label,'Shorts' if short else 'Pants & khakis','trouser','waist hip rise thigh '+('shorts_length' if short else 'inseam'+(' ankle' if style in ('straight','tapered','cropped','relaxed') else '')),style=style)
for id,label,neck,sleeve,fit in [('shift_dress','Shift dress','boat','none','loose'),('tshirt_dress','T-shirt dress','crew','short','knit'),('fitted_dress','Fitted sheath dress','crew','none','fitted'),('a_line_dress','A-line dress','scoop','none','aline'),('long_sleeve_dress','Long-sleeve knit dress','crew','long','knit'),('vneck_dress','V-neck day dress','v','short','aline'),('shirt_dress','Collared shirt dress','shirt_collar','long','loose'),('peter_pan_dress','Peter Pan day dress','peter_pan','cap','aline')]:
    add(id,label,'Dresses','bodice','bust waist hip shoulder torso_len garment_length armhole_depth neck hip_depth'+(' upper_arm arm_len' if sleeve!='none' else ''),neckline=neck,sleeve=sleeve,fit=fit,dress=True)
for id,label,style in [('bikini_brief','Bikini briefs','bikini'),('high_cut_brief','High-cut everyday briefs','high'),('full_brief','Full-coverage briefs','full'),('boyshort','Boyshort underwear','boyshort'),('boxer_brief','Boxer briefs (unisex block)','boxer')]:
    add(id,label,'Underwear','brief','waist hip brief_rise'+(' thigh' if style in ('boyshort','boxer') else ''),style=style)

Point=tuple[float,float]
def mix(a,b,t): return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
def dist(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
def fmt(p): return f'{p[0]:.4f} {p[1]:.4f}'
class Path:
    def __init__(self,p): self.start=p;self.end=p;self.segments=[]
    def L(self,p): self.segments.append(('L',self.end,p));self.end=p;return self
    def C(self,a,b,p): self.segments.append(('C',self.end,a,b,p));self.end=p;return self
    def Q(self,a,p): return self.C(mix(self.end,a,2/3),mix(p,a,2/3),p)
    def close(self):
        if dist(self.end,self.start)>1e-8:self.L(self.start)
        return self
    def svg(self): return 'M '+fmt(self.start)+' '+ ' '.join(s[0]+' '+' '.join(fmt(p) for p in s[2:]) for s in self.segments)+' Z'
    def samples(self):
        out=[self.start]
        for s in self.segments:
            if s[0]=='L':out.append(s[-1]);continue
            _,p,a,b,q=s
            n=max(12,min(64,math.ceil((dist(p,a)+dist(a,b)+dist(b,q))/1.1)))
            for k in range(1,n+1):
                t=k/n;out.append(mix(mix(mix(p,a,t),mix(a,b,t),t),mix(mix(a,b,t),mix(b,q,t),t),t))
        if dist(out[0],out[-1])<1e-8:out.pop()
        return out

def curve_length(p,a,b,q):
    pts=[p]
    for j in range(1,65):
        t=j/64;pts.append(mix(mix(mix(p,a,t),mix(a,b,t),t),mix(mix(a,b,t),mix(b,q,t),t),t))
    return sum(dist(a,b) for a,b in zip(pts,pts[1:]))

def allowance(path,fold=False,sa=SA):
    """Approximate parallel outline at sampled curve normals, with bounded miters.
    The fold edge is kept at x=0 (no seam allowance on a fold). Curves are
    represented by short cubic interpolants, never polylines for anatomy.
    """
    pts=path.samples(); pts=[p for i,p in enumerate(pts) if dist(p,pts[i-1])>1e-7]
    signed=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]));sign=1 if signed>0 else -1
    normals=[]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        d=dist(a,b); normals.append((sign*(b[1]-a[1])/d,-sign*(b[0]-a[0])/d))
    out=[]
    for i,p in enumerate(pts):
        a,b=normals[i-1],normals[i]; dot=1+a[0]*b[0]+a[1]*b[1]; scale=sa/max(.55,dot)
        x=p[0]+(a[0]+b[0])*scale;y=p[1]+(a[1]+b[1])*scale
        if fold:x=0 if abs(p[0])<1e-8 else max(0,x)
        out.append((x,y))
    # Interpolate the sampled offset with corner-aware cubic tangents. Fold
    # edges remain straight; sharp junctions retain their miter rather than
    # overshooting around corners. This is still a numerical cut-edge guide.
    def tangent(i, forward):
        a,b,c=out[i-1],out[i],out[(i+1)%len(out)]
        u=dist(a,b);v=dist(b,c)
        if min(u,v)<1e-8:return (0,0)
        incoming=((b[0]-a[0])/u,(b[1]-a[1])/u);outgoing=((c[0]-b[0])/v,(c[1]-b[1])/v)
        if incoming[0]*outgoing[0]+incoming[1]*outgoing[1]<.93:
            return outgoing if forward else incoming
        t=(incoming[0]+outgoing[0],incoming[1]+outgoing[1]);norm=math.hypot(*t)
        return (t[0]/norm,t[1]/norm) if norm>1e-8 else (0,0)
    cmds=[]
    for i,a in enumerate(out):
        j=(i+1)%len(out);b=out[j];length=dist(a,b)
        if length<1e-8:continue
        ta=tangent(i,True);tb=tangent(j,False)
        c1=(a[0]+ta[0]*length/3,a[1]+ta[1]*length/3);c2=(b[0]-tb[0]*length/3,b[1]-tb[1]*length/3)
        # Keep controls inside the segment box so packing bounds stay valid.
        def bound(p):return tuple(max(min(a[k],b[k]),min(max(a[k],b[k]),p[k])) for k in (0,1))
        cmds.append('C '+fmt(bound(c1))+' '+fmt(bound(c2))+' '+fmt(b))
    d='M '+fmt(out[0])+' '+' '.join(cmds)+' Z'
    return d,out

@dataclass
class Piece:
    name:str
    cut:str
    path:Path
    grain:tuple[Point,Point]
    fold:bool=False
    marks:tuple=()
    notes:str=''

def rectangle(name,w,h,cut='Cut 1',fold=False,notes=''):
    return Piece(name,cut,Path((0,0)).L((w,0)).L((w,h)).L((0,h)).close(),((w*.5,h*.15),(w*.5,h*.85)),fold,notes=notes)

def _build_bodice_block(m,cfg):
    fit=cfg['fit'];ease={'knit':2,'fitted':5,'loose':14,'aline':9}[fit]; b=(m['bust']+ease)/4; w=(m['waist']+ease)/4
    if fit=='loose':w=max(w,b*.94)
    hp=(m['hip']+ease)/4; sh=m['shoulder']/2; arm=m['armhole_depth']; torso=m['torso_len']; length=m['garment_length']; neck_w=min(sh*.62,m['neck']*.22); drop=2.2
    if not (neck_w+2<sh<b+5 and arm+4<torso and length>=torso+1):raise ValueError('Check shoulder, armhole and garment length measurements.')
    hem=hp if cfg.get('dress') else max(w,min(hp,b+4));hem+=9 if fit=='aline' else 0
    sleeve=cfg['sleeve']; neck=cfg['neckline']; open_front=neck in ('mandarin','shirt_collar'); pieces=[]; neck_len=0; arm_len=0
    for front in (True,False):
        nd=(neck_w+1.2 if front else 2.4)
        if front:nd={'v':neck_w+9,'scoop':neck_w+6,'boat':3.8,'square':neck_w+3,'sweetheart':neck_w+4}.get(neck,nd)
        nw=neck_w*(1.25 if neck=='boat' else 1)
        if nw>=sh-1 or nd>=arm-1:raise ValueError('Neckline does not fit these measurements.')
        # Centre front for button fronts, with a separate placket in cut list.
        p=Path((0,nd));n0=(0,nd);n1=(nw*.55,nd);n2=(nw,nd*.45);n3=(nw,0)
        if front and neck=='v':p.L(n3);neck_len+=dist(n0,n3)
        elif front and neck=='square':p.L((nw,nd)).L(n3);neck_len+=nw+nd
        elif front and neck=='sweetheart':p.C((nw*.25,nd-4),(nw*.65,nd+2),n3);neck_len+=curve_length(n0,(nw*.25,nd-4),(nw*.65,nd+2),n3)
        else:p.C(n1,n2,n3);neck_len+=curve_length(n0,n1,n2,n3)
        p.L((sh,drop));a=(sh-1.8,arm*.65);bb=(b-4,arm);q=(b,arm);p.C(a,bb,q);arm_len+=curve_length((sh,drop),a,bb,q)
        # Identical side seam on front and back. Waist shaping is symmetrical.
        p.C((b,arm+(torso-arm)*.45),(w,torso-3),(w,torso))
        if cfg.get('dress'):
            hip_y=torso+m['hip_depth']
            if hip_y+4>length:raise ValueError('Dress length must reach below your full hip.')
            p.C((w,torso+m['hip_depth']*.4),(hp,hip_y-4),(hp,hip_y)).Q((hp,length*.85),(hem,length))
        else:p.C((w,torso+min(7,(length-torso)*.5)),(hem,length-4),(hem,length))
        p.L((0,length)).close()
        fold=not(front and open_front);name='Front' if front else 'Back';pieces.append(Piece(name+(' dress' if cfg.get('dress') else ' bodice'),'Cut 1 on fold' if fold else 'Cut 2 mirrored',p,((max(2,nw*.35),nd+3),(max(2,nw*.35),length-4)),fold,marks=(((b,arm),(b-1,arm)),),notes='Join shoulder and side seams.'))
    # Collar length is derived from the actual neckline, not a fixed neck size.
    full_neck=2*neck_len
    if neck in ('peter_pan','mandarin','shirt_collar'):
        height={'peter_pan':6,'mandarin':3.5,'shirt_collar':7}[neck]
        half=full_neck/2; p=Path((0,0)).Q((half*.55,-1.0),(half,0)).Q((half+1,height*.65),(half-1,height)).Q((half*.55,height+1),(0,height)).close()
        pieces.append(Piece('Collar','Cut 2 on fold (upper and under)',p,((2,height*.25),(2,height*.75)),True,notes='Walk collar against neckline; adjust ends before attaching.'))
        if neck=='shirt_collar':pieces.append(rectangle('Collar stand',full_neck,3.5,'Cut 2',notes='Match neckline and collar length.'))
    else:pieces.append(rectangle('Neck finish',full_neck*(.88 if fit=='knit' else 1),3.5,'Cut 1',notes='Knit neckband length depends on stretch; woven neck finish may be bias binding.'))
    if open_front:pieces.append(rectangle('Front placket',4,length,'Cut 2',notes='Fit and mark button placement.'))
    if sleeve!='none':pieces+=_build_sleeve_block(m,cfg,arm_len)
    else:pieces.append(rectangle('Armhole binding',arm_len,3.5,'Cut 2',notes='Adjust binding length to fabric stretch.'))
    return pieces

def _build_sleeve_block(m,cfg,target):
    style=cfg['sleeve']; width=(m['upper_arm']+(8 if style=='puff' else 4))/2
    length=m['arm_len']*{'cap':.45,'short':.38,'three_quarter':.75,'long':1,'puff':.43}[style]
    if length<8 or width<4:raise ValueError('Check sleeve measurements.')
    # Match the sleeve cap length to the complete front/back armhole by bisection.
    target*=1.12 if style=='puff' else 1.01
    def cap(h):return 2*curve_length((0,h),(width*.38,h*.75),(width*.47,0),(width,0))
    if cap(0)>target:raise ValueError('Upper arm is too wide for this armhole; check measurements.')
    lo=0;hi=min(length*.82,target)
    if cap(hi)<target:raise ValueError('Sleeve is too short for this armhole; check measurements.')
    for _ in range(28):
        mid=(lo+hi)/2
        if cap(mid)<target:lo=mid
        else:hi=mid
    h=(lo+hi)/2; cuff=width*(.7 if style in ('long','three_quarter') else .95)
    p=Path((0,h)).C((width*.38,h*.75),(width*.47,0),(width,0)).C((width*1.53,0),(width*1.62,h*.75),(2*width,h)).L((width+cuff,length)).L((width-cuff,length)).close()
    return [Piece('Sleeve','Cut 2 mirrored',p,((width,4),(width,length-2)),marks=(((width,0),(width,1)),),notes='Match cap to armhole; ease or gather the cap as needed.')]

def _build_skirt_block(m,cfg):
    style=cfg['style'];w=m['waist'];length=m['skirt_length'];pieces=[]
    if style in ('quarter','half','full'):
        frac={'quarter':.25,'half':.5,'full':1}[style]; r=(w+2)/(2*math.pi*frac);R=r+length;theta=math.pi*frac
        # Two equal sectors. Exact circular arcs approximated by cubic arcs <= 90 degrees.
        def pt(rad,a):return (rad*math.cos(a),rad*math.sin(a))
        p=Path(pt(r,0)).L(pt(R,0))
        def arc(rad,a,b):
            n=math.ceil(abs(b-a)/(math.pi/2))
            for i in range(n):
                t=a+(b-a)*i/n;u=a+(b-a)*(i+1)/n;k=4/3*math.tan((u-t)/4);s=pt(rad,t);e=pt(rad,u)
                p.C((s[0]-k*rad*math.sin(t),s[1]+k*rad*math.cos(t)),(e[0]+k*rad*math.sin(u),e[1]-k*rad*math.cos(u)),e)
        arc(R,0,theta);p.L(pt(r,theta));arc(r,theta,0);p.close()
        pieces=[Piece('Skirt sector','Cut 2',p,(pt(r+5,theta/2),pt(R-5,theta/2)),notes='Join radial seams; leave opening for zipper.')]
    elif style in ('gathered','tiered'):
        h=length if style=='gathered' else length*.48;pieces=[rectangle('Gathered panel',w*.8,h,'Cut 2',notes='Gather top to waist measurement.')]
        if style=='tiered':pieces.append(rectangle('Lower tier',w*1.25,length-h,'Cut 2',notes='Gather to upper tier.'))
    else:
        h=(m['hip']+5)/4;wa=(w+2)/4;hd=m['hip_depth']
        if length<=hd+4:raise ValueError('Skirt length must extend below hip depth.')
        hem=h+{'straight':0,'a_line':9,'pencil':-2,'wrap':6}[style]
        for front in (True,False):
            extra=wa*.65 if style=='wrap' and front else 0
            # Darts absorb the excess at the waist; side curve remains smooth.
            dart=max(0,min(2.5,(h-wa)*.45));top=wa+dart
            p=Path((0,0)).Q((top*.5,1),(top,0)).C((top+1,hd*.3),(h,hd*.75),(h,hd)).Q((h,length*.7),(hem,length)).L((-extra,length)).L((-extra,0)).close()
            marks=(((top*.52-dart/2,0),(top*.52,hd*.6),(top*.52+dart/2,0)),) if dart>.1 else ()
            pieces.append(Piece('Front skirt' if front else 'Back skirt','Cut 2 mirrored' if extra else 'Cut 1 on fold',p,((max(2,wa*.25),4),(max(2,wa*.25),length-4)),not extra,marks,notes='Sew waist darts; allow an opening or wrap overlap.'))
    pieces.append(rectangle('Waistband',w+2+(w*.3 if style=='wrap' else 0),7,'Cut 1',notes='Fold lengthwise; fit closure or elastic to waist.'))
    return pieces

def _build_trouser_block(m,cfg):
    s=cfg['style'];hip=m['hip'];waist=m['waist'];rise=m['rise'];length=m.get('shorts_length',m.get('inseam',0));thigh=m['thigh'];ankle=m.get('ankle',24)
    ease=12 if s in ('wide','relaxed','palazzo','elastic_shorts','wide_shorts') else 6
    w=max((hip+ease)/4,(thigh+ease*.5)/2-hip*.045); elastic=s in ('elastic_shorts','relaxed');top=w if elastic else (waist+4)/4
    leg=length;total=rise+leg;hem={'wide':max(thigh*.49,22),'palazzo':max(thigh*.62,29),'tapered':max(ankle*.55,13),'straight':max(ankle*.66,18),'cropped':max(ankle*.65,18),'relaxed':max(ankle*.7,19),'tailored_shorts':thigh*.48,'elastic_shorts':thigh*.55,'bermuda':thigh*.49,'wide_shorts':thigh*.61}[s]
    if s=='cropped':total=rise+leg*.8
    if total<=rise+3 or top< w*.45:raise ValueError('Check hip, waist and leg length.')
    pieces=[]
    for back in (False,True):
        # Straight outer leg at x=0; front and back inseams share length endpoints.
        ext=hip*(.065 if back else .045); crotch=w+ext;outer=0;inside=hem*2*.5
        p=Path((max(0,(w-top)*.45),0)).L((w-(w-top)*.55,0)).C((w-1,rise*.42),(w,rise*.82),(crotch,rise)).Q((w+ext*.3,rise+leg*.24),(inside,total)).L((0,total)).C((0,total*.65),(0,rise*.35),(max(0,(w-top)*.45),0)).close()
        pieces.append(Piece('Back leg' if back else 'Front leg','Cut 2 mirrored',p,((w*.35,5),(w*.35,total-4)),marks=(((crotch,rise),(crotch-1,rise)),),notes='Walk inseams and crotch curves, then fit rise and seat in a toile.'))
    pieces.append(rectangle('Waistband',hip+ease if elastic else waist+4,8,'Cut 1',notes='Use elastic casing or fit a zipper closure.'))
    if elastic:pieces.append(rectangle('Waist elastic guide',waist,2.5,'Cut 1 elastic',notes='Fit elastic to your waist before cutting.'))
    if not elastic:pieces.append(rectangle('Fly facing',5,rise*.7,'Cut 2',notes='Fit to front opening.'))
    return pieces

def _build_brief_block(m,cfg):
    s=cfg['style'];hip=m['hip'];waist=m['waist'];rise=m['brief_rise'];w=hip*.90/4;top=waist*.90/4;gusset=3.5 if s!='boxer' else 4.5
    height=rise*{'bikini':.76,'high':.88,'full':1,'boyshort':1,'boxer':1.13}[s]
    pieces=[]
    for back in (False,True):
        side_h=height*({'high':.39,'bikini':.42,'full':.69,'boyshort':.88,'boxer':.96}[s]);curve=height*(.76 if back else .58)
        if s in ('boyshort','boxer'):w=max(w,m['thigh']*.90/4+gusset)
        p=Path((0,0)).Q((top*.55,1),(top,0)).Q((w,side_h*.4),(w,side_h)).C((w*.65,curve),(gusset*1.6,height),(gusset,height)).L((0,height)).close()
        pieces.append(Piece('Back briefs' if back else 'Front briefs','Cut 1 on fold',p,((2,3),(2,height-2)),True,notes='For stretch knits; adjust elastic and leg opening to actual stretch.'))
    pieces.append(rectangle('Gusset',gusset*2,9,'Cut 2 (outer and lining)',notes='Fit gusset between front and back crotch edges.'))
    pieces.append(rectangle('Waist elastic guide',waist*.90,2,'Cut 1 elastic',notes='Test elastic tension; do not use this length without fitting.'))
    return pieces

BUILDERS={'bodice':_build_bodice_block,'skirt':_build_skirt_block,'trouser':_build_trouser_block,'brief':_build_brief_block}

def render_atelier_svg(pieces):
    # Physical units: one viewBox unit = 1 cm. All pieces laid out in non-overlapping rows.
    prepared=[]
    for p in pieces:
        d,pts=allowance(p.path,p.fold);xs=[x for x,y in pts];ys=[y for x,y in pts]
        prepared.append((p,d,min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)))
    # Width accommodates large circle sectors. Use an extra 5cm around each piece.
    width=max(100,max(p[4]+10 for p in prepared));x=3;y=5;row=0;out=[];cut_list=[]
    for i,(p,d,left,top,w,h) in enumerate(prepared):
        if x+w+3>width and x>3:x=3;y+=row+7;row=0
        tx=x-left;ty=y-top
        out.append(f'<g transform="translate({tx:.4f} {ty:.4f})"><path d="{d}" fill="#f0f4f8" stroke="#243450" stroke-width=".08"/><path d="{p.path.svg()}" fill="none" stroke="#344c85" stroke-width=".055" stroke-dasharray=".4 .25"/>')
        a,b=p.grain;out.append(f'<path d="M {fmt(a)} L {fmt(b)}" fill="none" stroke="#243450" stroke-width=".08" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
        if p.fold:
            fold_points=[pt for pt in p.path.samples() if abs(pt[0])<1e-8]
            if len(fold_points)>1:
                lo=min(q[1] for q in fold_points);hi=max(q[1] for q in fold_points)
                out.append(f'<path d="M .3 {lo+.5:.4f} h -.3 V {hi-.5:.4f} h .3" stroke="#b94f45" stroke-width=".12" fill="none"/><text x=".65" y="{(lo+hi)/2:.4f}" font-size=".55" transform="rotate(-90 .65 {(lo+hi)/2:.4f})">CUT ON FOLD</text>')
        for mark in p.marks:out.append('<path d="M '+' L '.join(fmt(pt) for pt in mark)+'" fill="none" stroke="#b94f45" stroke-width=".09"/>')
        out.append(f'<text x="{left:.4f}" y="{top+h+1.5:.4f}" font-size=".8">{i+1}. {escape(p.name)}</text><text x="{left:.4f}" y="{top+h+2.6:.4f}" font-size=".65">{escape(p.cut)}</text></g>')
        cut_list.append({'name':p.name,'cut':p.cut,'width_cm':round(w,2),'height_cm':round(h,2),'notes':p.notes});x+=w+5;row=max(row,h+3)
    height=y+row+8
    out.append(f'<rect x="3" y="{height-4:.4f}" width="2.54" height="2.54" fill="none" stroke="#243450" stroke-width=".055"/><text x="6" y="{height-2.2:.4f}" font-size=".7">1 inch scale check (2.54 cm)</text>')
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.4f}cm" height="{height:.4f}cm" viewBox="0 0 {width:.4f} {height:.4f}"><defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 Z" fill="#243450"/></marker></defs><g font-family="serif" fill="#243450"><text x="3" y="2" font-size=".85">Caliper practice draft · solid: cut edge · dashed: stitch line · 1.5 cm seam allowance</text>{"".join(out)}</g></svg>'
    return svg,cut_list

def preset_values(g,size):
    vals={k:SIZE_CHART_CM[size][k] for k in g['required_fields']}
    if g.get('dress'): vals['garment_length']=100
    return vals

def catalog_data():return {'sizes':SIZE_CHART_CM,'garments':[{**{k:v for k,v in g.items() if k in ('id','label','category','required_fields')},'presets':{size:preset_values(g,size) for size in SIZE_CHART_CM}} for g in GARMENT_CATALOG.values()],'measurement_labels':FIELD_LABELS}

def draft_garment_pattern(garment_id:str,size_preset:str='M',custom_measurements_cm:dict|None=None):
    cfg=GARMENT_CATALOG.get(garment_id)
    if not cfg or size_preset not in (*SIZE_CHART_CM,'Custom'):raise ValueError('Choose a garment and size.')
    required=cfg['required_fields'];custom=custom_measurements_cm or {}
    if set(custom)-set(required):raise ValueError('Only measurements required for this garment are accepted.')
    m={} if size_preset=='Custom' else preset_values(cfg,size_preset)
    m.update(custom)
    if set(m)!=set(required):raise ValueError('Enter every measurement for this garment.')
    limits={'bust':(45,200),'waist':(35,200),'hip':(45,220),'shoulder':(24,65),'torso_len':(25,75),'arm_len':(30,95),'upper_arm':(16,80),'armhole_depth':(12,48),'neck':(23,65),'hip_depth':(10,40),'rise':(15,60),'thigh':(25,110),'inseam':(35,125),'ankle':(15,55),'garment_length':(30,160),'skirt_length':(15,150),'shorts_length':(5,60),'brief_rise':(12,55)}
    for k,v in m.items():
        lo,hi=limits[k]
        if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(f'Check {FIELD_LABELS[k].lower()}: enter {lo}–{hi} cm.')
    if 'hip' in m and 'waist' in m and not .45<=m['waist']/m['hip']<=1.45:raise ValueError('Check waist and hip measurements together.')
    if 'thigh' in m and 'hip' in m and not .30<=m['thigh']/m['hip']<=.85:raise ValueError('Check thigh and hip measurements together.')
    pieces=BUILDERS[cfg['block']](m,cfg);svg,cut_list=render_atelier_svg(pieces)
    return {'kind':'garment','name':cfg['label'],'garment_id':garment_id,'size_preset':size_preset,'measurements_used_cm':m,'svg':svg,'cut_list':cut_list,'notes':'This is a starting pattern, not a fitted commercial pattern. Print at 100%, check the 1-inch square and measure matching seams. Make a practice garment and adjust fit, closures, hems and seam allowances before cutting your chosen fabric.'}

def draft_garment_tool(garment_id:str,measurements_json:str)->str:
    """Draft a practice pattern using a catalog garment ID and all required body measurements as a JSON object in centimeters. Never guess measurements."""
    m=json.loads(measurements_json)
    if not isinstance(m,dict):raise ValueError('Measurements must be an object.')
    return json.dumps(draft_garment_pattern(garment_id,'Custom',m))

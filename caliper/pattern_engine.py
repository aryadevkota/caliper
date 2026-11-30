"""Deterministic parametric garment pattern drafting for Caliper.

The engine intentionally uses a small family of reusable blocks.  Garment
presets change ease, length and style modifiers; they do not carry bespoke SVG
coordinate scripts.  Dimensions are centimetres and SVG output is scalable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
import math
from typing import Dict, List, Tuple

SCALE = 8.0
SEAM_ALLOWANCE_CM = 1.5

SIZE_CHART_CM: Dict[str, Dict[str, float]] = {
    "XS": {"bust": 82, "waist": 64, "hip": 89, "shoulder": 37, "torso_len": 41, "inseam": 76, "arm_len": 57},
    "S": {"bust": 87, "waist": 69, "hip": 94, "shoulder": 38, "torso_len": 42, "inseam": 77, "arm_len": 58},
    "M": {"bust": 93, "waist": 75, "hip": 100, "shoulder": 39, "torso_len": 43, "inseam": 78, "arm_len": 59},
    "L": {"bust": 100, "waist": 82, "hip": 107, "shoulder": 41, "torso_len": 44, "inseam": 78, "arm_len": 60},
    "XL": {"bust": 108, "waist": 90, "hip": 115, "shoulder": 42, "torso_len": 45, "inseam": 79, "arm_len": 61},
    "2XL": {"bust": 117, "waist": 99, "hip": 124, "shoulder": 44, "torso_len": 46, "inseam": 79, "arm_len": 62},
    "3XL": {"bust": 126, "waist": 109, "hip": 134, "shoulder": 45, "torso_len": 47, "inseam": 80, "arm_len": 63},
}


@dataclass
class PatternPiece:
    name: str
    cut_instruction: str
    stitch_path: str
    seam_path: str
    width_cm: float
    height_cm: float
    grainline: Tuple[Tuple[float, float], Tuple[float, float]]
    fold_edge: str = "none"
    notches: List[Tuple[float, float]] = field(default_factory=list)


def _entry(label, category, required, blocks):
    return {"label": label, "category": category, "required_fields": required, "blocks": blocks}


BODY = ["bust", "waist", "shoulder", "torso_len"]
FITTED = ["bust", "waist", "hip", "shoulder", "torso_len"]
LOWER = ["waist", "hip"]
LEGS = ["waist", "hip", "inseam"]
GARMENT_CATALOG: Dict[str, dict] = {
    # Underwear (6)
    "bikini_brief": _entry("Bikini Brief", "Underwear", LOWER, [{"type":"brief","style":"bikini"}]),
    "high_cut_brief": _entry("High-Cut Everyday Brief", "Underwear", LOWER, [{"type":"brief","style":"high_cut"}]),
    "high_waist_brief": _entry("High-Waist Brief", "Underwear", LOWER, [{"type":"brief","style":"high_waist"}]),
    "boyshort": _entry("Boyshort", "Underwear", LOWER, [{"type":"brief","style":"boyshort"}]),
    "boxer_brief": _entry("Boxer Brief", "Underwear", LOWER, [{"type":"brief","style":"boxer_brief"}]),
    "sleep_shorts": _entry("Woven Sleep Shorts", "Underwear", LEGS, [{"type":"trouser","style":"elastic_shorts","length":.2}]),
    # Tops and shirts (14)
    "crew_tshirt": _entry("Classic Crewneck T-Shirt", "Tops & Shirts", BODY, [{"type":"bodice","neckline":"crew","ease":6,"length":1.25},{"type":"sleeve","style":"short"}]),
    "vneck_tshirt": _entry("V-Neck T-Shirt", "Tops & Shirts", BODY, [{"type":"bodice","neckline":"v_neck","ease":6,"length":1.25},{"type":"sleeve","style":"short"}]),
    "scoop_tee": _entry("Scoop-Neck T-Shirt", "Tops & Shirts", BODY, [{"type":"bodice","neckline":"scoop","ease":6,"length":1.25},{"type":"sleeve","style":"short"}]),
    "boatneck_top": _entry("Boatneck Top", "Tops & Shirts", BODY, [{"type":"bodice","neckline":"boat","ease":5,"length":1.2},{"type":"sleeve","style":"three_quarter"}]),
    "square_neck_top": _entry("Square-Neck Top", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"square","ease":3,"length":1.25},{"type":"sleeve","style":"short"}]),
    "sweetheart_top": _entry("Sweetheart-Neck Top", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"sweetheart","ease":3,"length":1.2},{"type":"sleeve","style":"cap"}]),
    "tank_top": _entry("Everyday Tank Top", "Tops & Shirts", BODY, [{"type":"bodice","neckline":"scoop","ease":4,"length":1.2}]),
    "fitted_crew": _entry("Fitted Crewneck Shirt", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"crew","ease":2,"length":1.3},{"type":"sleeve","style":"long"}]),
    "fitted_vneck": _entry("Fitted V-Neck Shirt", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"v_neck","ease":2,"length":1.3},{"type":"sleeve","style":"long"}]),
    "peter_pan_blouse": _entry("Peter Pan Collar Blouse", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"peter_pan","ease":4,"length":1.35},{"type":"sleeve","style":"puff"},{"type":"collar","style":"peter_pan"}]),
    "mandarin_shirt": _entry("Mandarin Collar Shirt", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"crew","ease":5,"length":1.4},{"type":"sleeve","style":"long"},{"type":"collar","style":"mandarin"}]),
    "button_up_shirt": _entry("Classic Button-Up Shirt", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"shirt","ease":7,"length":1.45},{"type":"sleeve","style":"long"},{"type":"collar","style":"shirt"}]),
    "camp_collar_shirt": _entry("Camp Collar Shirt", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"v_neck","ease":9,"length":1.35},{"type":"sleeve","style":"short"},{"type":"collar","style":"camp"}]),
    "puff_sleeve_blouse": _entry("Puff-Sleeve Blouse", "Tops & Shirts", FITTED, [{"type":"bodice","neckline":"scoop","ease":5,"length":1.3},{"type":"sleeve","style":"puff"}]),
    # Skirts (8)
    "straight_skirt": _entry("Straight Skirt", "Skirts", LOWER, [{"type":"skirt","style":"straight","length":.62}]),
    "aline_skirt": _entry("A-Line Skirt", "Skirts", LOWER, [{"type":"skirt","style":"a_line","length":.65}]),
    "pencil_skirt": _entry("Pencil Skirt", "Skirts", LOWER, [{"type":"skirt","style":"pencil","length":.62}]),
    "half_circle_skirt": _entry("Half-Circle Skirt", "Skirts", LOWER, [{"type":"skirt","style":"half_circle","length":.68}]),
    "full_circle_skirt": _entry("Full-Circle Skirt", "Skirts", LOWER, [{"type":"skirt","style":"circle","length":.68}]),
    "wrap_skirt": _entry("Wrap Skirt", "Skirts", LOWER, [{"type":"skirt","style":"wrap","length":.65}]),
    "tiered_skirt": _entry("Tiered Gathered Skirt", "Skirts", LOWER, [{"type":"skirt","style":"tiered","length":.75}]),
    "maxi_skirt": _entry("A-Line Maxi Skirt", "Skirts", LOWER, [{"type":"skirt","style":"a_line","length":.95}]),
    # Pants and shorts (9)
    "straight_trouser": _entry("Straight-Leg Trousers", "Pants & Khakis", LEGS, [{"type":"trouser","style":"straight","length":1}]),
    "wide_leg_trouser": _entry("Wide-Leg Trousers", "Pants & Khakis", LEGS, [{"type":"trouser","style":"wide_leg","length":1}]),
    "tapered_trouser": _entry("Tapered Trousers", "Pants & Khakis", LEGS, [{"type":"trouser","style":"tapered","length":1}]),
    "khaki_trouser": _entry("Straight-Leg Khaki Trousers", "Pants & Khakis", LEGS, [{"type":"trouser","style":"khaki","length":1}]),
    "cropped_pants": _entry("Cropped Pants", "Pants & Khakis", LEGS, [{"type":"trouser","style":"straight","length":.78}]),
    "culottes": _entry("Culottes", "Pants & Khakis", LEGS, [{"type":"trouser","style":"wide_leg","length":.62}]),
    "tailored_shorts": _entry("Tailored Shorts", "Shorts", LEGS, [{"type":"trouser","style":"tailored_shorts","length":.25}]),
    "elastic_shorts": _entry("Elastic-Waist Shorts", "Shorts", LEGS, [{"type":"trouser","style":"elastic_shorts","length":.28}]),
    "bermuda_shorts": _entry("Bermuda Shorts", "Shorts", LEGS, [{"type":"trouser","style":"straight","length":.42}]),
    # Dresses (8)
    "shift_dress": _entry("Shift Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"boat","ease":8,"length":2.25}]),
    "sheath_dress": _entry("Fitted Sheath Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"square","ease":3,"length":2.25}]),
    "tshirt_dress": _entry("T-Shirt Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"crew","ease":8,"length":2.15},{"type":"sleeve","style":"short"}]),
    "wrap_dress": _entry("Wrap Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"v_neck","ease":5,"length":1.05},{"type":"sleeve","style":"three_quarter"},{"type":"skirt","style":"wrap","length":.7}]),
    "fit_flare_dress": _entry("Fit-and-Flare Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"scoop","ease":3,"length":1},{"type":"sleeve","style":"cap"},{"type":"skirt","style":"a_line","length":.72}]),
    "shirt_dress": _entry("Shirt Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"shirt","ease":7,"length":1},{"type":"sleeve","style":"long"},{"type":"collar","style":"shirt"},{"type":"skirt","style":"straight","length":.75}]),
    "maxi_dress": _entry("Scoop-Neck Maxi Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"scoop","ease":5,"length":1},{"type":"skirt","style":"a_line","length":1.05}]),
    "sweetheart_dress": _entry("Sweetheart Party Dress", "Dresses", FITTED, [{"type":"bodice","neckline":"sweetheart","ease":2,"length":1},{"type":"skirt","style":"circle","length":.68}]),
}


def _validate_measurements(values: Dict[str, float], fields: List[str]) -> Dict[str, float]:
    result = {}
    for key in fields:
        value = values.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 20 <= value <= 250:
            raise ValueError(f"Invalid {key} measurement")
        result[key] = float(value)
    return result


def _build_bodice_block(m, cfg, side="FRONT"):
    ease = float(cfg.get("ease", 4)); length = m["torso_len"] * float(cfg.get("length", 1.3))
    width = max((m["bust"] + ease) / 4, (m.get("hip", m["waist"]) + ease) / 4)
    neck_w = m["bust"] / 13 + 1; neck = cfg.get("neckline", "crew")
    neck_d = {"boat":2.2,"v_neck":15,"scoop":10,"square":9,"sweetheart":12,"shirt":7,"peter_pan":7}.get(neck, 7)
    shoulder = m["shoulder"] / 2; arm = m["bust"] / 6 + 4
    if neck == "v_neck": neck_cmd=f"L {neck_w:.2f} 0"
    elif neck == "square": neck_cmd=f"L 0 {neck_d:.2f} L {neck_w:.2f} {neck_d:.2f} L {neck_w:.2f} 0"
    elif neck == "sweetheart": neck_cmd=f"C {neck_w*.25:.2f} {neck_d*.6:.2f} {neck_w*.45:.2f} {neck_d:.2f} {neck_w*.62:.2f} {neck_d*.72:.2f} Q {neck_w*.78:.2f} {neck_d*.25:.2f} {neck_w:.2f} 0"
    else: neck_cmd=f"C {neck_w*.35:.2f} {neck_d:.2f} {neck_w:.2f} {neck_d*.55:.2f} {neck_w:.2f} 0"
    stitch=f"M 0 {neck_d:.2f} {neck_cmd} L {shoulder:.2f} 2.5 C {shoulder+.5:.2f} {arm*.52:.2f} {width-.5:.2f} {arm*.72:.2f} {width:.2f} {arm:.2f} Q {width-1:.2f} {length*.58:.2f} {width:.2f} {length:.2f} L 0 {length:.2f} Z"
    seam=f"M 0 {max(0,neck_d-SEAM_ALLOWANCE_CM):.2f} C {neck_w:.2f} {max(0,neck_d-SEAM_ALLOWANCE_CM):.2f} {neck_w+SEAM_ALLOWANCE_CM:.2f} {-SEAM_ALLOWANCE_CM:.2f} {shoulder+SEAM_ALLOWANCE_CM:.2f} 1.5 C {shoulder+2:.2f} {arm*.5:.2f} {width+SEAM_ALLOWANCE_CM:.2f} {arm*.7:.2f} {width+SEAM_ALLOWANCE_CM:.2f} {arm:.2f} Q {width:.2f} {length*.58:.2f} {width+SEAM_ALLOWANCE_CM:.2f} {length+SEAM_ALLOWANCE_CM:.2f} L 0 {length+SEAM_ALLOWANCE_CM:.2f} Z"
    return PatternPiece(f"{side} BODICE", "CUT 1 ON FOLD", stitch, seam, width+3, length+3, ((3,neck_d+5),(3,length-4)), "left", [(width,arm)])


def _build_sleeve_block(m, cfg):
    style=cfg.get("style","short"); ratio={"cap":.22,"short":.36,"three_quarter":.72,"long":1,"puff":.45}.get(style,.36)
    length=m.get("arm_len", m["torso_len"]*1.35)*ratio; width=(m["bust"]/6+5)*(1.25 if style=="puff" else 1)
    stitch=f"M 0 8 C {width*.22:.2f} 1 {width*.78:.2f} 1 {width:.2f} 8 Q {width*.88:.2f} {length*.55:.2f} {width*.72:.2f} {length:.2f} L {width*.28:.2f} {length:.2f} Q {width*.12:.2f} {length*.55:.2f} 0 8 Z"
    seam=f"M {-SEAM_ALLOWANCE_CM:.2f} 8 C {width*.2:.2f} {-SEAM_ALLOWANCE_CM:.2f} {width*.8:.2f} {-SEAM_ALLOWANCE_CM:.2f} {width+SEAM_ALLOWANCE_CM:.2f} 8 Q {width+1:.2f} {length*.55:.2f} {width*.72+1:.2f} {length+1.5:.2f} L {width*.28-1:.2f} {length+1.5:.2f} Q -1 {length*.55:.2f} {-SEAM_ALLOWANCE_CM:.2f} 8 Z"
    return PatternPiece(f"{style.replace('_',' ').upper()} SLEEVE", "CUT 2 MIRRORED", stitch, seam, width+4, length+4, ((width/2,11),(width/2,max(12,length-3))), "none", [(0,8),(width,8)])


def _build_skirt_block(m,cfg):
    style=cfg.get("style","a_line"); length=max(35,m["hip"]*float(cfg.get("length",.65)))
    waist=m["waist"]/4+1; hip=m["hip"]/4+2; hem=hip+({"pencil":-2,"straight":0,"a_line":10,"wrap":14,"tiered":18}.get(style,8))
    if style in ("circle","half_circle"):
        fraction=1 if style=="circle" else .5; radius=(m["waist"]+2)/(2*math.pi*fraction); outer=radius+length; angle=math.pi/2
        stitch=f"M {radius:.2f} 0 A {radius:.2f} {radius:.2f} 0 0 1 0 {radius:.2f} L 0 {outer:.2f} A {outer:.2f} {outer:.2f} 0 0 0 {outer:.2f} 0 Z"
        seam=f"M {max(1,radius-1.5):.2f} 0 A {max(1,radius-1.5):.2f} {max(1,radius-1.5):.2f} 0 0 1 0 {max(1,radius-1.5):.2f} L 0 {outer+1.5:.2f} A {outer+1.5:.2f} {outer+1.5:.2f} 0 0 0 {outer+1.5:.2f} 0 Z"
        return PatternPiece(style.replace('_',' ').upper()+" PANEL","CUT 2",stitch,seam,outer+3,outer+3,((outer*.45,outer*.2),(outer*.45,outer*.8)),"none",[(0,radius),(radius,0)])
    stitch=f"M 0 0 L {waist:.2f} 0 C {waist+1:.2f} 8 {hip:.2f} 12 {hip:.2f} 20 Q {hip+1:.2f} {length*.55:.2f} {hem:.2f} {length:.2f} L 0 {length:.2f} Z"
    seam=f"M 0 -1.5 L {waist+1.5:.2f} -1.5 C {waist+2:.2f} 8 {hip+1.5:.2f} 12 {hip+1.5:.2f} 20 Q {hip+2:.2f} {length*.55:.2f} {hem+1.5:.2f} {length+1.5:.2f} L 0 {length+1.5:.2f} Z"
    cut="CUT 2" if style=="wrap" else "CUT 1 ON FOLD"
    return PatternPiece(style.replace('_',' ').upper()+" SKIRT",cut,stitch,seam,hem+4,length+4,((4,6),(4,length-4)),"left" if style!="wrap" else "none",[(hip,20)])


def _build_trouser_block(m,cfg,side="FRONT"):
    style=cfg.get("style","straight"); length=m["inseam"]*float(cfg.get("length",1))+25; hip=m["hip"]/4+3
    hem={"wide_leg":hip*.8,"tapered":11,"tailored_shorts":hip*.72,"elastic_shorts":hip*.8}.get(style,15)
    crotch=hip+ (3 if side=="BACK" else 1.5); rise=24+m["hip"]/20
    stitch=f"M 0 0 L {hip:.2f} 0 Q {crotch:.2f} {rise*.42:.2f} {crotch:.2f} {rise:.2f} C {hip*.88:.2f} {rise+7:.2f} {hem+2:.2f} {length*.62:.2f} {hem:.2f} {length:.2f} L 2 {length:.2f} Q 0 {length*.5:.2f} 0 0 Z"
    seam=f"M -1.5 -1.5 L {hip+1.5:.2f} -1.5 Q {crotch+1.5:.2f} {rise*.42:.2f} {crotch+1.5:.2f} {rise:.2f} C {hip+1:.2f} {rise+8:.2f} {hem+3:.2f} {length*.62:.2f} {hem+1.5:.2f} {length+1.5:.2f} L .5 {length+1.5:.2f} Q -1.5 {length*.5:.2f} -1.5 -1.5 Z"
    return PatternPiece(f"{side} {style.replace('_',' ').upper()}","CUT 2 MIRRORED",stitch,seam,crotch+4,length+4,((hip*.45,5),(hip*.45,length-4)),"none",[(crotch,rise)])


def _build_brief_block(m,cfg,side="FRONT"):
    style=cfg.get("style","bikini"); width=m["hip"]/4+1; rise={"bikini":20,"high_cut":24,"high_waist":32,"boyshort":25,"boxer_brief":30}.get(style,24)
    leg=9 if style=="high_cut" else 5
    stitch=f"M 0 0 L {width:.2f} 0 Q {width+1:.2f} {rise*.45:.2f} {width-leg*.25:.2f} {rise:.2f} Q {width*.5:.2f} {rise-leg:.2f} {width*.28:.2f} {rise:.2f} Q 0 {rise*.6:.2f} 0 0 Z"
    seam=f"M -1.2 -1.2 L {width+1.2:.2f} -1.2 Q {width+2:.2f} {rise*.45:.2f} {width-leg*.25+1.2:.2f} {rise+1.2:.2f} Q {width*.5:.2f} {rise-leg+1.2:.2f} {width*.28-1.2:.2f} {rise+1.2:.2f} Q -1.2 {rise*.6:.2f} -1.2 -1.2 Z"
    return PatternPiece(f"{side} {style.replace('_',' ').upper()}","CUT 1 ON FOLD",stitch,seam,width+4,rise+4,((3,4),(3,rise-3)),"left",[(width-leg*.25,rise)])


def _build_collar_block(m,cfg):
    style=cfg.get("style","shirt"); length=m["bust"]/6+8; depth={"mandarin":4,"peter_pan":8,"camp":9}.get(style,7)
    stitch=f"M 0 0 L {length:.2f} 0 Q {length+2:.2f} {depth*.6:.2f} {length-1:.2f} {depth:.2f} Q {length*.48:.2f} {depth+2:.2f} 0 {depth:.2f} Z"
    seam=f"M -1.5 -1.5 L {length+1.5:.2f} -1.5 Q {length+3:.2f} {depth*.6:.2f} {length:.2f} {depth+1.5:.2f} Q {length*.48:.2f} {depth+3.5:.2f} -1.5 {depth+1.5:.2f} Z"
    return PatternPiece(style.replace('_',' ').upper()+" COLLAR","CUT 2",stitch,seam,length+5,depth+5,((2,depth/2),(length-2,depth/2)),"none",[])


def _pieces_for(meta,m):
    pieces=[]
    for cfg in meta["blocks"]:
        kind=cfg["type"]
        if kind=="bodice": pieces.extend([_build_bodice_block(m,cfg,"FRONT"),_build_bodice_block(m,{**cfg,"neckline":"crew"},"BACK")])
        elif kind=="sleeve": pieces.append(_build_sleeve_block(m,cfg))
        elif kind=="skirt": pieces.append(_build_skirt_block(m,cfg))
        elif kind=="trouser": pieces.extend([_build_trouser_block(m,cfg,"FRONT"),_build_trouser_block(m,cfg,"BACK")])
        elif kind=="brief": pieces.extend([_build_brief_block(m,cfg,"FRONT"),_build_brief_block(m,cfg,"BACK"),PatternPiece("GUSSET","CUT 2", "M 0 0 Q 4 2 8 0 L 8 14 Q 4 12 0 14 Z","M -1 -1 Q 4 1 9 -1 L 9 15 Q 4 13 -1 15 Z",11,17,((4,2),(4,12)))])
        elif kind=="collar": pieces.append(_build_collar_block(m,cfg))
    return pieces


def render_atelier_svg(pieces: List[PatternPiece], title: str) -> str:
    margin=4; x=margin; y=13; row_h=0; max_w=170; placements=[]
    for p in pieces:
        if x+p.width_cm>max_w and x>margin:
            x=margin; y+=row_h+8; row_h=0
        placements.append((p,x,y)); x+=p.width_cm+7; row_h=max(row_h,p.height_cm)
    total_h=y+row_h+8
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {max_w*SCALE:.0f} {total_h*SCALE:.0f}" role="img" aria-label="{escape(title)} sewing pattern">',
         '<defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#243450"/></marker></defs>',
         '<rect width="100%" height="100%" fill="#fffdf7"/>',f'<text x="{margin*SCALE}" y="{7*SCALE}" font-family="serif" font-size="{3.4*SCALE}" fill="#243450">{escape(title)}</text>']
    for p,px,py in placements:
        tx=px*SCALE; ty=py*SCALE
        out.append(f'<g transform="translate({tx:.1f} {ty:.1f}) scale({SCALE})">')
        out.append(f'<path d="{p.seam_path}" fill="#e9eff5" fill-opacity=".45" stroke="#8b2535" stroke-width=".18" stroke-dasharray=".8 .55"/>')
        out.append(f'<path d="{p.stitch_path}" fill="none" stroke="#243450" stroke-width=".24"/>')
        (gx1,gy1),(gx2,gy2)=p.grainline
        out.append(f'<path d="M {gx1} {gy1} L {gx2} {gy2}" stroke="#344c85" stroke-width=".2" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
        for nx,ny in p.notches: out.append(f'<path d="M {nx-.8} {ny-.8} L {nx} {ny} L {nx+.8} {ny-.8}" fill="none" stroke="#243450" stroke-width=".2"/>')
        if p.fold_edge!="none": out.append(f'<path d="M -1 3 L -1 {max(5,p.height_cm-3):.2f}" stroke="#8b2535" stroke-width=".2"/><text x="-2" y="{p.height_cm/2:.2f}" transform="rotate(-90 -2 {p.height_cm/2:.2f})" font-size="1.55" text-anchor="middle" fill="#8b2535">CUT ON FOLD</text>')
        out.append(f'<text x="{p.width_cm/2:.2f}" y="{p.height_cm/2:.2f}" font-size="1.8" text-anchor="middle" fill="#243450">{escape(p.name)}</text><text x="{p.width_cm/2:.2f}" y="{p.height_cm/2+2.6:.2f}" font-size="1.35" text-anchor="middle" fill="#243450">{escape(p.cut_instruction)}</text></g>')
    # A true one-inch square, since viewBox units are cm before scaling.
    sq=2.54*SCALE; sx=(max_w-8)*SCALE; sy=4*SCALE
    out.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{sq:.1f}" height="{sq:.1f}" fill="none" stroke="#243450" stroke-width="1.4"/><text x="{sx+sq/2:.1f}" y="{sy+sq+14:.1f}" text-anchor="middle" font-family="sans-serif" font-size="11">1 inch test square</text></svg>')
    return ''.join(out)


def draft_garment_pattern(garment_id: str, size_preset: str = "M", custom_measurements_cm=None):
    if garment_id not in GARMENT_CATALOG: raise ValueError("Unknown garment")
    if size_preset not in SIZE_CHART_CM and size_preset != "Custom": raise ValueError("Unknown size")
    meta=GARMENT_CATALOG[garment_id]
    base=dict(SIZE_CHART_CM.get(size_preset, SIZE_CHART_CM["M"]))
    if custom_measurements_cm: base.update(custom_measurements_cm)
    used=_validate_measurements(base,meta["required_fields"])
    # Builders may use related preset fields that are not user-facing inputs.
    measurements={**SIZE_CHART_CM.get(size_preset, SIZE_CHART_CM["M"]),**base,**used}
    pieces=_pieces_for(meta,measurements)
    return {"svg":render_atelier_svg(pieces,meta["label"]),"cut_list":[{"piece":p.name.title(),"instruction":p.cut_instruction.title()} for p in pieces],"measurements_used_cm":{k:measurements[k] for k in meta["required_fields"]},"garment_id":garment_id,"label":meta["label"]}

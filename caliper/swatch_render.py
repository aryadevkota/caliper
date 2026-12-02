"""Procedural macro fabric swatch renderer (pure stdlib SVG for dynamic custom fabrics)."""
from __future__ import annotations
import hashlib
import html
import re


def _palette_for_fabric(name: str, weave: str) -> tuple[str, str, str]:
    """Return (primary_hex, secondary_hex, highlight_hex) tuned to fabric keywords or deterministic hash."""
    lower = name.lower()
    keyword_colors = [
        (('indigo', 'denim', 'chambray', 'navy', 'cobalt'), ('#2d4669', '#4a678f', '#89a3c4')),
        (('crimson', 'red', 'ruby', 'burgundy', 'wine', 'maroon', 'garnet'), ('#8d2c36', '#691c25', '#c46c74')),
        (('emerald', 'forest', 'sage', 'olive', 'moss', 'mint', 'green', 'loden'), ('#3c6652', '#29483a', '#7da38e')),
        (('mustard', 'gold', 'ochre', 'yellow', 'amber', 'camel', 'tan', 'khaki', 'beige', 'sand'), ('#b89152', '#8c6b35', '#ddc18f')),
        (('blush', 'rose', 'pink', 'coral', 'salmon', 'mauve', 'plum', 'lavender', 'lilac'), ('#b87385', '#8f4f61', '#e0aab8')),
        (('charcoal', 'black', 'ebony', 'graphite', 'slate', 'onyx'), ('#2f333b', '#1c1f24', '#636975')),
        (('ivory', 'cream', 'ecru', 'white', 'natural', 'oat', 'pearl', 'linen', 'muslin', 'silk'), ('#dfd7c8', '#c6bcab', '#f5f0e6')),
        (('brown', 'chocolate', 'espresso', 'walnut', 'cocoa', 'chestnut', 'suede', 'leather', 'cork'), ('#734c36', '#523424', '#a67a60')),
        (('teal', 'turquoise', 'aqua', 'cyan', 'cerulean', 'slate blue'), ('#2e6a73', '#1d4c54', '#6ea6af')),
    ]
    for keys, colors in keyword_colors:
        if any(k in lower for k in keys):
            return colors

    defaults_by_weave = [
        ('#3b5573', '#273b52', '#7a96b5'),
        ('#7d4e57', '#59333b', '#b3828b'),
        ('#4c6b58', '#334b3c', '#82a38f'),
        ('#8a6f4e', '#634d33', '#bf9f7a'),
        ('#5e5473', '#413952', '#958aad'),
        ('#7a5948', '#573c2f', '#b08b78'),
    ]
    digest = hashlib.sha256(f'{lower}:{weave}'.encode('utf-8')).digest()
    return defaults_by_weave[digest[0] % len(defaults_by_weave)]


def _pattern_kind(name: str, weave: str) -> str:
    lower = f'{name} {weave}'.lower()
    if any(k in lower for k in ('lace', 'guipure', 'eyelet', 'crochet', 'broderie')):
        return 'lace'
    if any(k in lower for k in ('tulle', 'mesh', 'net', 'bobbinet', 'marquisette', 'crinoline')):
        return 'mesh'
    if any(k in lower for k in ('leather', 'vinyl', 'pvc', 'pu ', 'patent', 'cork', 'neoprene', 'coated', 'pul', 'oilcloth', 'waxed')):
        return 'coated'
    if any(k in lower for k in ('knit', 'jersey', 'interlock', 'ponte', 'scuba', 'rib', 'terry', 'lycra', 'spandex', 'stretch', 'tricot', 'hacci', 'milano')):
        return 'knit'
    if any(k in lower for k in ('velvet', 'velour', 'fleece', 'sherpa', 'minky', 'fur', 'pile', 'corduroy', 'suede', 'chenille', 'boucle', 'bouclé', 'felt', 'flannel')):
        return 'pile'
    if any(k in lower for k in ('twill', 'denim', 'gabardine', 'chino', 'drill', 'herringbone', 'tweed', 'serge')):
        return 'twill'
    if any(k in lower for k in ('ripstop', 'cordura', 'ballistic', 'waffle', 'pique', 'piqué', 'aida')):
        return 'grid'
    if any(k in lower for k in ('satin', 'charmeuse', 'habotai', 'taffeta', 'mikado', 'silk')):
        return 'satin'
    return 'woven'


def render_swatch_svg(name: str, weave: str = 'woven') -> str:
    """Return a clean, square macro textile swatch SVG string."""
    c1, c2, c3 = _palette_for_fabric(name, weave)
    kind = _pattern_kind(name, weave)
    safe_title = html.escape(name or 'Fabric swatch')
    uid = hashlib.md5(f'{name}:{weave}'.encode('utf-8')).hexdigest()[:8]

    if kind == 'knit':
        pattern = (
            f'<pattern id="p-{uid}" width="18" height="16" patternUnits="userSpaceOnUse">'
            f'<rect width="18" height="16" fill="{c1}"/>'
            f'<path d="M2 1 L8.5 14 M16 1 L9.5 14" stroke="{c3}" stroke-width="2.6" stroke-linecap="round" opacity="0.55"/>'
            f'<path d="M1 1 L7.5 14 M17 1 L10.5 14" stroke="{c2}" stroke-width="1.6" stroke-linecap="round" opacity="0.65"/>'
            f'</pattern>'
        )
    elif kind == 'twill':
        pattern = (
            f'<pattern id="p-{uid}" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
            f'<rect width="16" height="16" fill="{c1}"/>'
            f'<rect x="0" y="0" width="8" height="16" fill="{c2}" opacity="0.55"/>'
            f'<line x1="0" y1="0" x2="0" y2="16" stroke="{c3}" stroke-width="2" opacity="0.45"/>'
            f'<line x1="0" y1="4" x2="16" y2="4" stroke="{c2}" stroke-width="1" opacity="0.35"/>'
            f'<line x1="0" y1="12" x2="16" y2="12" stroke="{c3}" stroke-width="1" opacity="0.3"/>'
            f'</pattern>'
        )
    elif kind == 'grid':
        pattern = (
            f'<pattern id="p-{uid}" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<rect width="22" height="22" fill="{c1}"/>'
            f'<rect x="2" y="2" width="18" height="18" fill="{c2}" opacity="0.35"/>'
            f'<path d="M0 0 H22 M0 0 V22" stroke="{c3}" stroke-width="2.2" opacity="0.55"/>'
            f'<path d="M11 0 V22 M0 11 H22" stroke="{c2}" stroke-width="0.9" opacity="0.45"/>'
            f'</pattern>'
        )
    elif kind == 'mesh':
        pattern = (
            f'<pattern id="p-{uid}" width="20" height="24" patternUnits="userSpaceOnUse">'
            f'<rect width="20" height="24" fill="#f3ede2"/>'
            f'<polygon points="10,1 19,6 19,18 10,23 1,18 1,6" fill="none" stroke="{c2}" stroke-width="2.4" opacity="0.8"/>'
            f'<polygon points="10,1 19,6 19,18 10,23 1,18 1,6" fill="none" stroke="{c3}" stroke-width="1" opacity="0.55"/>'
            f'</pattern>'
        )
    elif kind == 'lace':
        pattern = (
            f'<pattern id="p-{uid}" width="36" height="36" patternUnits="userSpaceOnUse">'
            f'<rect width="36" height="36" fill="#f4efe6"/>'
            f'<circle cx="18" cy="18" r="13" fill="none" stroke="{c2}" stroke-width="2.2" opacity="0.78"/>'
            f'<circle cx="18" cy="18" r="6" fill="none" stroke="{c1}" stroke-width="1.8" opacity="0.85"/>'
            f'<path d="M0 18 H36 M18 0 V36 M5 5 L31 31 M31 5 L5 31" stroke="{c3}" stroke-width="1.3" opacity="0.65"/>'
            f'</pattern>'
        )
    elif kind == 'coated':
        pattern = (
            f'<pattern id="p-{uid}" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<rect width="24" height="24" fill="{c1}"/>'
            f'<circle cx="6" cy="7" r="4.5" fill="{c2}" opacity="0.32"/>'
            f'<circle cx="18" cy="6" r="4" fill="{c3}" opacity="0.16"/>'
            f'<circle cx="13" cy="18" r="5" fill="{c2}" opacity="0.28"/>'
            f'<circle cx="4" cy="19" r="3.5" fill="{c3}" opacity="0.14"/>'
            f'</pattern>'
        )
    elif kind == 'pile':
        pattern = (
            f'<pattern id="p-{uid}" width="18" height="18" patternUnits="userSpaceOnUse">'
            f'<rect width="18" height="18" fill="{c1}"/>'
            f'<path d="M2 16 Q5 8 3 2 M9 17 Q12 9 10 1 M15 16 Q17 8 14 3" stroke="{c3}" stroke-width="1.8" fill="none" opacity="0.45"/>'
            f'<path d="M6 17 Q8 10 7 3 M12 16 Q14 9 13 2" stroke="{c2}" stroke-width="1.8" fill="none" opacity="0.5"/>'
            f'</pattern>'
        )
    elif kind == 'satin':
        pattern = (
            f'<linearGradient id="p-{uid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{c2}"/>'
            f'<stop offset="32%" stop-color="{c1}"/>'
            f'<stop offset="52%" stop-color="{c3}"/>'
            f'<stop offset="76%" stop-color="{c1}"/>'
            f'<stop offset="100%" stop-color="{c2}"/>'
            f'</linearGradient>'
        )
    else:  # woven
        pattern = (
            f'<pattern id="p-{uid}" width="14" height="14" patternUnits="userSpaceOnUse">'
            f'<rect width="14" height="14" fill="{c1}"/>'
            f'<rect x="0" y="0" width="7" height="7" fill="{c3}" opacity="0.32"/>'
            f'<rect x="7" y="7" width="7" height="7" fill="{c3}" opacity="0.32"/>'
            f'<rect x="7" y="0" width="7" height="7" fill="{c2}" opacity="0.35"/>'
            f'<rect x="0" y="7" width="7" height="7" fill="{c2}" opacity="0.35"/>'
            f'<line x1="0" y1="3.5" x2="14" y2="3.5" stroke="{c3}" stroke-width="0.9" opacity="0.3"/>'
            f'<line x1="3.5" y1="0" x2="3.5" y2="14" stroke="{c2}" stroke-width="0.9" opacity="0.3"/>'
            f'</pattern>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 330 330" role="img" aria-label="{safe_title}">'
        f'<defs>{pattern}'
        f'<radialGradient id="v-{uid}" cx="40%" cy="35%" r="75%">'
        f'<stop offset="0%" stop-color="#ffffff" stop-opacity="0.14"/>'
        f'<stop offset="100%" stop-color="#000000" stop-opacity="0.18"/>'
        f'</radialGradient>'
        f'</defs>'
        f'<rect width="330" height="330" fill="url(#p-{uid})"/>'
        f'<rect width="330" height="330" fill="url(#v-{uid})"/>'
        f'</svg>'
    )

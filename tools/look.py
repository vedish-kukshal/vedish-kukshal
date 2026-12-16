"""The theme, shared by tools/build.py and tools/contrib.py. Standard library only.

Light: warm paper, ink black, one vermilion, ink-lined comic panels.
Dark: pure black, white words with a soft glow, white cumulus clouds.
Every image is 830 units wide when full width (GitHub's README column), 415 for half, 207.5 for a quarter, with a
5-unit transparent margin at the sides so neighbouring panels get a 10-unit gutter.
"""
import random
from xml.sax.saxutils import escape

W = 830
M = 5
VERM = '#c2361f'

THEMES = {
    'light': dict(name='light', bg='#f2ebdd', strong='#191612', soft=('#191612', .56), muted=('#191612', .66),
                  rule=('#191612', .18), border='#191612', bw=2, glow=False, card='#fbf8f1', chip='#ffffff'),
    'dark': dict(name='dark', bg='#050505', strong='#ffffff', soft=('#ffffff', .55), muted=('#ffffff', .62),
                 rule=('#ffffff', .2), border='rgba(255,255,255,.16)', bw=1, glow=True, card='#0b0b0b', chip='#f4f4f6'),
}


def fill(theme, key):
    v = theme[key]
    if isinstance(v, tuple):
        return f'fill="{v[0]}" fill-opacity="{v[1]}"'
    return f'fill="{v}"'


def defs(theme, paper=True, glow=True):
    out = []
    if theme['name'] == 'light' and paper:
        out.append(
            '<filter id="grain" x="0" y="0" width="100%" height="100%" filterUnits="objectBoundingBox">'
            '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="11" stitchTiles="stitch"/>'
            '<feColorMatrix values="0 0 0 0 .1 0 0 0 0 .086 0 0 0 0 .07 .42 0 0 0 -.16"/></filter>'
            '<filter id="mottle" x="0" y="0" width="100%" height="100%" filterUnits="objectBoundingBox">'
            '<feTurbulence type="fractalNoise" baseFrequency=".011 .018" numOctaves="3" seed="4"/>'
            '<feColorMatrix values="0 0 0 0 .45 0 0 0 0 .33 0 0 0 0 .16 .16 0 0 0 -.03"/></filter>')
    if theme['glow'] and glow:
        out.append(
            '<filter id="glow" x="-10%" y="-60%" width="120%" height="220%">'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="2.6" result="a"/><feFlood flood-color="#fff" flood-opacity=".5"/>'
            '<feComposite in2="a" operator="in" result="g1"/>'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="8" result="b"/><feFlood flood-color="#fff" flood-opacity=".2"/>'
            '<feComposite in2="b" operator="in" result="g2"/>'
            '<feMerge><feMergeNode in="g2"/><feMergeNode in="g1"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    return ''.join(out)


def doc(w, h, body, label, extra_defs=''):
    w_s = f'{w:g}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w_s} {h:g}" '
            f'width="{w_s}" height="{h:g}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">'
            f'<title>{escape(label)}</title><defs>{extra_defs}</defs>{body}</svg>\n')


def panel_rect(x, y, w, h, r=10):
    return x, y, w, h, r


def panel(theme, x, y, w, h, r=10, clip_id='pc', paper=True, corners=(1, 1, 1, 1)):
    """Background, paper texture and frame of one panel. Returns (background svg, frame svg, clipPath def).
    corners: which corners are rounded (tl, tr, br, bl)."""
    b = theme['bw']
    ix, iy, iw, ih = x + b / 2, y + b / 2, w - b, h - b
    d = rounded(ix, iy, iw, ih, r, corners)
    clip = f'<clipPath id="{clip_id}"><path d="{d}"/></clipPath>'
    bg = f'<path d="{d}" fill="{theme["bg"]}"/>'
    if theme['name'] == 'light' and paper:
        bg += (f'<g clip-path="url(#{clip_id})"><rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#mottle)"/>'
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#grain)"/></g>')
    frame = f'<path d="{d}" fill="none" stroke="{theme["border"]}" stroke-width="{b}"/>'
    return bg, frame, clip


def rounded(x, y, w, h, r, corners=(1, 1, 1, 1)):
    tl, tr, br, bl = (r if c else 0 for c in corners)
    return (f'M{x + tl:g} {y:g}H{x + w - tr:g}' + (f'A{tr} {tr} 0 0 1 {x + w:g} {y + tr:g}' if tr else '') +
            f'V{y + h - br:g}' + (f'A{br} {br} 0 0 1 {x + w - br:g} {y + h:g}' if br else '') +
            f'H{x + bl:g}' + (f'A{bl} {bl} 0 0 1 {x:g} {y + h - bl:g}' if bl else '') +
            f'V{y + tl:g}' + (f'A{tl} {tl} 0 0 1 {x + tl:g} {y:g}' if tl else '') + 'Z')


def wave(x0, x1, y, amp=2.6, period=17, seed=3):
    """A hand-drawn wavy underline from x0 to x1."""
    rnd = random.Random(seed)
    n = max(2, int((x1 - x0) / period))
    step = (x1 - x0) / n
    d = f'M{x0:.1f} {y + rnd.uniform(-.6, .6):.1f}'
    for i in range(n):
        cx = x0 + step * (i + .5)
        ex = x0 + step * (i + 1)
        a = amp * (1 if i % 2 == 0 else -1) * rnd.uniform(.75, 1.15)
        d += f'Q{cx:.1f} {y - a * 2:.1f} {ex:.1f} {y + rnd.uniform(-.5, .5):.1f}'
    return d


def clouds(theme, x0, x1, base, bottom, seed=1, rmin=26, rmax=58, clip_id='pc', layers=2):
    """Cumulus clouds along the bottom of a panel: white with a soft glow on black, ink-lined paper cut-outs on paper."""
    out = [f'<g clip-path="url(#{clip_id})">']
    if theme['name'] == 'dark':
        out.insert(0, f'<linearGradient id="cg{seed}" x1="0" y1="{base - rmax * 1.2:.0f}" x2="0" y2="{bottom:.0f}" '
                      'gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#f3f3f5"/>'
                      '<stop offset="1" stop-color="#8f8f95"/></linearGradient>'
                      f'<filter id="cglow{seed}" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur in="SourceAlpha" stdDeviation="7" result="b"/>'
                      '<feFlood flood-color="#fff" flood-opacity=".35"/><feComposite in2="b" operator="in" result="g"/>'
                      '<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    for layer in range(layers):
        rnd = random.Random(seed * 31 + layer)
        back = layer < layers - 1
        lift = (rmax * .38) if back else 0
        circles = []
        x = x0 - rmax * (.6 if back else .2)
        while x < x1 + rmax:
            r = rnd.uniform(rmin, rmax) * (1.08 if back else 1)
            circles.append((x, base - lift - r * rnd.uniform(.12, .5), r))
            x += r * rnd.uniform(.95, 1.45)
        rect = (x0 - 50, base - lift, x1 - x0 + 100, bottom - base + lift + 60)
        if theme['name'] == 'dark':
            col = f'url(#cg{seed})'
            op = ' opacity=".92"' if back else ''
            out.append(f'<g fill="{col}"{op} filter="url(#cglow{seed})">')
            out += [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"/>' for cx, cy, r in circles]
            out.append(f'<rect x="{rect[0]:.1f}" y="{rect[1]:.1f}" width="{rect[2]:.1f}" height="{rect[3]:.1f}"/></g>')
        else:
            col = '#e4d8c1' if back else '#fbf7ee'
            sw = 2.6 if back else 3.2
            shapes = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"/>' for cx, cy, r in circles]
            shapes.append(f'<rect x="{rect[0]:.1f}" y="{rect[1]:.1f}" width="{rect[2]:.1f}" height="{rect[3]:.1f}"/>')
            out.append(f'<g fill="none" stroke="#191612" stroke-width="{sw}">' + ''.join(shapes) + '</g>')
            out.append(f'<g fill="{col}">' + ''.join(shapes) + '</g>')
    out.append('</g>')
    return ''.join(out)

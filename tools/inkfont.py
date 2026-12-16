"""Text as outlined paths, so the SVGs look the same in any <img> (GitHub cannot load web fonts there).

Two halves:
  * export(): reads fonts/Manrope-Variable.woff2 with fontTools, makes static instances at the weights we use and writes
    tools/glyphs.json (outlines, advances and kerning pairs). Only needed when the copy needs a new character.
  * Ink: the runtime. Standard library only, so the daily GitHub Action can draw text without installing anything.

Manrope is by The Manrope Project Authors, under the SIL Open Font License 1.1 (fonts/OFL.txt).
"""
import json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
GLYPHS = os.path.join(HERE, 'glyphs.json')
WEIGHTS = (500, 600, 700, 800)
CHARS = ''.join(chr(c) for c in range(32, 127)) + '→’“”—–…·'


def export(font_path=os.path.join(HERE, '..', 'fonts', 'Manrope-Variable.woff2')):
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen

    out = {}
    for w in WEIGHTS:
        f = instancer.instantiateVariableFont(TTFont(font_path), {'wght': w})
        cmap, gs, hmtx = f.getBestCmap(), f.getGlyphSet(), f['hmtx']
        names, glyphs = {}, {}
        for ch in CHARS:
            gn = cmap.get(ord(ch))
            if not gn:
                continue
            names[ch] = gn
            pen = SVGPathPen(gs)
            gs[gn].draw(pen)
            glyphs[ch] = [hmtx[gn][0], pen.getCommands()]
        # the north-east arrow is not in Manrope: turn its east arrow 45 degrees about its middle
        if '→' in names:
            gn = names['→']
            adv = hmtx[gn][0]
            cx, cy = adv / 2, f['OS/2'].sxHeight * 0.5
            a = math.radians(45)
            ca, sa = math.cos(a), math.sin(a)
            pen = SVGPathPen(gs)
            tp = TransformPen(pen, (ca, sa, -sa, ca, cx - ca * cx + sa * cy, cy - sa * cx - ca * cy))
            gs[gn].draw(tp)
            glyphs['↗'] = [adv, pen.getCommands()]
        kern = _kerning(f, names)
        out[str(w)] = {'upm': f['head'].unitsPerEm, 'cap': f['OS/2'].sCapHeight, 'x': f['OS/2'].sxHeight,
                       'glyphs': glyphs, 'kern': kern}
    with open(GLYPHS, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    return out


def _kerning(f, names):
    """Flatten GPOS pair adjustments (formats 1 and 2) for the characters we use into {'AV': -40, ...}."""
    if 'GPOS' not in f:
        return {}
    gpos = f['GPOS'].table
    inv = {}
    for ch, gn in names.items():
        inv.setdefault(gn, []).append(ch)
    kern = {}
    for lk in gpos.LookupList.Lookup:
        subs = []
        for st in lk.SubTable:
            if lk.LookupType == 9:
                st = st.ExtSubTable
            if getattr(st, 'LookupType', 2) == 2 or lk.LookupType == 2:
                subs.append(st)
        for a_ch, a_gn in names.items():
            for b_ch, b_gn in names.items():
                key = a_ch + b_ch
                for st in subs:
                    cov = st.Coverage.glyphs
                    if a_gn not in cov:
                        continue
                    val = None
                    if st.Format == 1:
                        ps = st.PairSet[cov.index(a_gn)]
                        for rec in ps.PairValueRecord:
                            if rec.SecondGlyph == b_gn:
                                val = getattr(rec.Value1, 'XAdvance', 0) if rec.Value1 else 0
                                break
                    elif st.Format == 2:
                        c1 = st.ClassDef1.classDefs.get(a_gn, 0)
                        c2 = st.ClassDef2.classDefs.get(b_gn, 0)
                        rec = st.Class1Record[c1].Class2Record[c2]
                        val = getattr(rec.Value1, 'XAdvance', 0) if rec.Value1 else 0
                    if val is not None:
                        if val:
                            kern[key] = kern.get(key, 0) + val
                        break
    return kern


_NUM = re.compile(r'[MLQCZHVz]|-?\d*\.?\d+(?:e-?\d+)?')


def _place(d, s, x0, y0):
    """Scale a font-unit path by s (flipping y) and move it to (x0, y0) on the baseline."""
    out, cmd, buf = [], None, []
    r = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.') or '0'
    for tok in _NUM.findall(d):
        if tok in 'MLQCZHVz':
            cmd = tok
            out.append(tok)
            buf = []
            continue
        v = float(tok)
        if cmd == 'H':
            out.append(r(x0 + v * s))
        elif cmd == 'V':
            out.append(r(y0 - v * s))
        else:
            buf.append(v)
            if len(buf) == 2:
                out.append(r(x0 + buf[0] * s) + ' ' + r(y0 - buf[1] * s))
                buf = []
    return ' '.join(out)


class Ink:
    def __init__(self, path=GLYPHS):
        with open(path, encoding='utf-8') as fh:
            self.f = json.load(fh)

    def _font(self, weight):
        return self.f[str(weight)]

    def width(self, text, size, weight=500, track=0.0):
        f = self._font(weight)
        s = size / f['upm']
        g, k = f['glyphs'], f['kern']
        w = 0.0
        for i, ch in enumerate(text):
            w += g.get(ch, g['?'])[0] * s + track * size
            if i + 1 < len(text):
                w += k.get(ch + text[i + 1], 0) * s
        return w - (track * size if text else 0)

    def path(self, text, x, y, size, weight=500, anchor='start', track=0.0):
        """One path d string for a run of text with its baseline at y."""
        f = self._font(weight)
        s = size / f['upm']
        g, k = f['glyphs'], f['kern']
        if anchor != 'start':
            w = self.width(text, size, weight, track)
            x -= w / 2 if anchor == 'middle' else w
        parts, cx = [], x
        for i, ch in enumerate(text):
            adv, d = g.get(ch, g['?'])
            if d:
                parts.append(_place(d, s, cx, y))
            cx += adv * s + track * size
            if i + 1 < len(text):
                cx += k.get(ch + text[i + 1], 0) * s
        return ' '.join(parts)

    def wrap(self, text, size, maxw, weight=500):
        words, lines, cur = text.split(' '), [], ''
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if cur and self.width(t, size, weight) > maxw:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines

    def balance(self, text, size, maxw, weight=500):
        """Like CSS text-wrap: balance: the fewest lines, then the narrowest width that keeps that count."""
        n = len(self.wrap(text, size, maxw, weight))
        lo, hi = maxw * 0.4, maxw
        for _ in range(24):
            mid = (lo + hi) / 2
            if len(self.wrap(text, size, mid, weight)) > n:
                lo = mid
            else:
                hi = mid
        return self.wrap(text, size, hi, weight)


if __name__ == '__main__':
    o = export()
    print('wrote', GLYPHS, {w: len(v['glyphs']) for w, v in o.items()}, {w: len(v['kern']) for w, v in o.items()})

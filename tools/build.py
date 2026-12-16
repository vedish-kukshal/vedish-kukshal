"""Builds every static image in assets/ and the README. Run from anywhere: python tools/build.py
Needs Pillow (for the photos and banners). The text is drawn from tools/glyphs.json (python tools/inkfont.py rebuilds it).
The contribution graph is not built here: tools/contrib.py draws it, daily, from the GitHub Action.

Sources (Vedish's site prototype, read only): site/prototype/v7/img/... and site/img/me.jpg.
"""
import base64, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from inkfont import Ink
from look import W, M, VERM, THEMES, fill, defs, doc, panel, rounded, wave, clouds

from PIL import Image, ImageDraw

SITE = os.environ.get('SITE_DIR', os.path.join(ROOT, '..', 'site'))
V7 = os.path.join(SITE, 'prototype', 'v7')
ASSETS = os.path.join(ROOT, 'assets')
ink = Ink()

USER = 'vedish-kukshal'
LINKS = {
    'linkedin': 'https://www.linkedin.com/in/vedish/',
    'call': 'https://cal.com/vedishkukshal/lets-talk',
    'site': 'https://vedishkukshal.com',
}
BUTTONS = [('linkedin', 'LinkedIn \u2197', False), ('call', 'Book a call', True), ('site', 'Site \u2197', False)]
SNOWBALL_URL = 'https://snowballgtm.com'
PHOS_URL = 'https://phoslabs.pages.dev/'
PHOTON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12" shape-rendering="crispEdges">'
              '<path fill="#FF1A2E" fill-rule="evenodd" d="M10 0L10 1L11 1L11 2L12 2L12 10L11 10L11 11L10 11L10 12L2 12L2 11'
              'L1 11L1 10L0 10L0 2L1 2L1 1L2 1L2 0ZM9 5L8 5L8 7L9 7ZM5 8L5 9L7 9L7 8ZM3 7L4 7L4 5L3 5Z" '
              'transform="translate(0 12) scale(1 -1)"/></svg>')

BIO = ('**Vedish Kukshal** sold **$27K** of [ace]**AceCard** in 3 months, took one VC on [echo]**Snowball** '
       'from **200K** to **3.4M** monthly impressions, co-founded [phos]**Phos** to build tech leverage for companies, '
       'and is now looking for the next big vision.')
BIO_PLAIN = re.sub(r'\[\w+\]|\*\*', '', BIO)

# [repo, name on the site, the one sentence used here (from js/fx-repos.js)]
REPOS = [
    ('three-minute-crm', 'Three-minute CRM', 'You remember most about someone in the three minutes after you meet them, so this app asks for a 30-second voice note right then and files it in your CRM for you.'),
    ('hot-take-loop', 'Hot-take loop', 'This sends the founder a fresh story from their field and turns their 30-second voice note into a post in their own words.'),
    ('jarvis-template', 'Jarvis', 'A chief of staff that remembers everything and holds you to what you said.'),
    ('poker-night', 'Poker Night', 'Poker Night logs the night as it happens, settles it in one click and keeps a season leaderboard.'),
    ('visual-kits', 'Visual kits', 'A picture format that works on LinkedIn can be written down as rules once, then reused in any brand to make a matching set of post images.'),
    ('offer-builder', 'Offer builder', 'This one starts at your edge, asks the right question at each step, and won’t move on until the answer holds up.'),
    ('format-lab', 'Format Lab', 'Format Lab measures every post against its own author’s usual post, so you see which formats lift for the people who use them.'),
    ('post-preview', 'Perfect Preview', 'This gets each post approved the way the feed will show it.'),
    ('comment-engine', 'Comment engine', 'A comment needs a “me” in it: a short line with your own feeling, story or stance, not a summary of the post or a lesson.'),
    ('linkedin-outreach', 'Outreach', 'This warms people up first, connects only once they are warm, and you approve every reply.'),
]


# ---------------------------------------------------------------- images

def data_uri(im, fmt='PNG', **kw):
    buf = io.BytesIO()
    im.save(buf, fmt, **kw)
    mime = {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'WEBP': 'image/webp'}[fmt]
    return f'data:{mime};base64,' + base64.b64encode(buf.getvalue()).decode()


def load_images():
    im = {}
    ace = Image.open(os.path.join(V7, 'img', 'worlds', 'acecard', 'logo-small.png')).convert('RGBA')
    im['ace'] = data_uri(ace)
    echo = Image.open(os.path.join(V7, 'img', 'worlds', 'snowball', 'icon_echo_navy.webp')).convert('RGBA')
    im['echo'] = data_uri(echo.resize((128, 128), Image.LANCZOS), optimize=True)
    seal = Image.open(os.path.join(V7, 'img', 'me-seal.webp')).convert('RGB').resize((128, 128), Image.LANCZOS)
    im['seal'] = data_uri(seal, 'JPEG', quality=86)
    me = Image.open(os.path.join(SITE, 'img', 'me.jpg')).convert('RGB')
    # above the glass in his hand, and clear of the man behind him on the right
    im['me'] = data_uri(me.crop((116, 80, 244, 240)).resize((320, 400), Image.LANCZOS), 'JPEG', quality=84)
    # Phos: the Photon mark from his own Phos brand work (phos-brand/moodboard-v5/logo/photon-A.svg), a 12x12 pixel face
    im['phos'] = 'data:image/svg+xml;base64,' + base64.b64encode(PHOTON_SVG.encode()).decode()
    return im


IMG = None


# ---------------------------------------------------------------- rich text

STYLE_W = {'soft': None, 'strong': None, 'bold': 700}


def parse(markup):
    """'**strong** soft [chip]**Word**' -> list of word tokens."""
    toks = []
    for m in re.finditer(r'(\[(\w+)\])?\*\*(.+?)\*\*|([^*\[]+)', markup):
        if m.group(3):
            for i, wd in enumerate(m.group(3).split()):
                toks.append({'t': wd, 's': 'strong', 'chip': m.group(2) if i == 0 else None})
        else:
            for wd in m.group(4).split():
                toks.append({'t': wd, 's': 'soft', 'chip': None})
    return toks


def tok_w(t, size, weight, track):
    cw = size * 1.06 if t['chip'] else 0
    return cw + ink.width(t['t'], size, t.get('w') or weight, track)


def wrap_tokens(toks, size, maxw, weight, track):
    sp = ink.width(' ', size, weight) + track * size
    lines, cur, cw = [], [], 0
    for t in toks:
        w = tok_w(t, size, weight, track)
        if cur and cw + sp + w > maxw:
            lines.append(cur)
            cur, cw = [t], w
        else:
            cw += (sp if cur else 0) + w
            cur.append(t)
    if cur:
        lines.append(cur)
    return lines


def balanced(toks, size, maxw, weight, track):
    n = len(wrap_tokens(toks, size, maxw, weight, track))
    lo, hi = maxw * .4, maxw
    for _ in range(22):
        mid = (lo + hi) / 2
        if len(wrap_tokens(toks, size, mid, weight, track)) > n:
            lo = mid
        else:
            hi = mid
    return wrap_tokens(toks, size, hi, weight, track)


def rich(theme, markup, x, y, size, maxw, lh, weight=500, track=0.0, align='middle', balance=True,
         soft='soft', strong='strong', glow_strong=True, chip_bg=None):
    """Draw markup as paths. y is the first baseline. Returns (svg, last baseline)."""
    toks = parse(markup) if isinstance(markup, str) else markup
    lines = (balanced if balance else wrap_tokens)(toks, size, maxw, weight, track)
    sp = ink.width(' ', size, weight) + track * size
    groups = {}
    chips = []
    for li, line in enumerate(lines):
        by = y + li * lh
        lw = sum(tok_w(t, size, weight, track) for t in line) + sp * (len(line) - 1)
        cx = x - lw / 2 if align == 'middle' else (x - lw if align == 'end' else x)
        for t in line:
            if t['chip']:
                c = size * .8
                top = by - size * .36 - c / 2
                chips.append((t['chip'], cx, top, c))
                cx += size * 1.06
            d = ink.path(t['t'], cx, by, size, t.get('w') or weight, track=track)
            groups.setdefault(t['s'], []).append(d)
            cx += ink.width(t['t'], size, t.get('w') or weight, track) + sp
    out = []
    for s, ds in groups.items():
        key = {'soft': soft, 'strong': strong}.get(s, s)
        f = f'fill="{VERM}"' if key == 'verm' else fill(theme, key)
        g = ' filter="url(#glow)"' if (theme['glow'] and key == 'strong' and glow_strong) else ''
        out.append(f'<path d="{" ".join(ds)}" {f}{g}/>')
    for name, cx, top, c in chips:
        pad = c * {'echo': .06, 'phos': .17}.get(name, .14)
        bg = chip_bg or theme['chip']
        stroke = ' stroke="#191612" stroke-opacity=".25" stroke-width="1"' if theme['name'] == 'light' else ''
        out.append(f'<rect x="{cx:.1f}" y="{top:.1f}" width="{c:.1f}" height="{c:.1f}" rx="{c * .22:.1f}" fill="{bg}"{stroke}/>'
                   f'<image x="{cx + pad:.1f}" y="{top + pad:.1f}" width="{c - 2 * pad:.1f}" height="{c - 2 * pad:.1f}" '
                   f'href="{IMG[name]}" preserveAspectRatio="xMidYMid meet"/>')
    return ''.join(out), y + (len(lines) - 1) * lh


def text(theme, s, x, y, size, weight=500, key='strong', anchor='start', track=0.0, glow=None):
    d = ink.path(s, x, y, size, weight, anchor, track)
    f = f'fill="{VERM}"' if key == 'verm' else fill(theme, key)
    g = ' filter="url(#glow)"' if theme['glow'] and (glow if glow is not None else key == 'strong') else ''
    return f'<path d="{d}" {f}{g}/>'


def save(name, svg):
    with open(os.path.join(ASSETS, name), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(svg)


# ---------------------------------------------------------------- pieces

def seal(cx, cy, r, theme, cid):
    ring = '#191612' if theme['name'] == 'light' else 'rgba(255,255,255,.55)'
    return (f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<image x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" href="{IMG["seal"]}" clip-path="url(#{cid})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ring}" stroke-width="1.5"/>')


def banner(theme):
    fs, lh = 29, 34
    top = 104
    body, last = rich(theme, BIO, W / 2, top, fs, 700, lh, weight=500, track=-.028)
    H = round(last + 128)
    bg, frame, clip = panel(theme, M, 0, W - 2 * M, H, r=12)
    sky = clouds(theme, M, W - M, H - 22, H, seed=3, rmin=17, rmax=40)
    svg = bg + seal(M + 34, 36, 15, theme, 'sealc') + body + sky + frame
    return doc(W, H, clip + svg, BIO_PLAIN, defs(theme))


def button(theme, label, primary):
    w, h = W / len(BUTTONS), 60
    px, py, pw, ph = 8, 8, w - 16, 44
    if theme['name'] == 'light':
        f, st, tc = ('#191612', '#191612', '#f2ebdd') if primary else ('none', '#191612', '#191612')
    else:
        f, st, tc = ('#ffffff', '#ffffff', '#050505') if primary else ('none', 'rgba(255,255,255,.55)', '#ffffff')
    pill = f'<rect x="{px + .75}" y="{py + .75}" width="{pw - 1.5:.2f}" height="{ph - 1.5}" rx="{(ph - 1.5) / 2}" fill="{f}" stroke="{st}" stroke-width="1.5"/>'
    glow = ' filter="url(#glow)"' if theme['glow'] and not primary else ''
    t = f'<path d="{ink.path(label, w / 2, py + ph / 2 + 5.6, 16, 600, "middle")}" fill="{tc}"{glow}/>'
    return doc(w, h, pill + t, label, defs(theme, paper=False))


def header(theme, title):
    h = 66
    x = M + 2
    tw = ink.width(title, 30, 800, -.02)
    t = text(theme, title, x, 42, 30, 800, track=-.02)
    wv = f'<path d="{wave(x, x + tw + 4, 54, amp=1.9, period=13, seed=len(title))}" fill="none" stroke="{VERM}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
    return doc(W, h, t + wv, title, defs(theme, paper=False))


FEATURE_ALT = ('Vedish. A photo of Vedish Kukshal with a speech bubble that says: I\u2019m a builder. '
               'I learn by building, and by selling what I build. Every wall I\u2019ve hit became something that shipped: '
               'AceCard at school, Snowball after it, and 10 tools since. His rule: Don\u2019t name the circumstance. Use it.')


def feature(theme):
    """The intro block: his photo in a taped paper print with a speech bubble, his name, how he learns, and his rule."""
    light = theme['name'] == 'light'
    # right column first: its height sets the panel's
    rx = 372
    wm = 'Vedish.'
    wfs = 84
    wbase = 132
    word = text(theme, wm, rx - 3, wbase, wfs, 800, track=-.035)
    ww = ink.width('Vedish', wfs, 800, -.035)
    wv = f'<path d="{wave(rx, rx + ww - 4, wbase + 24, amp=3.2, period=23, seed=9)}" fill="none" stroke="{VERM}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    line = ('I learn by building, and by selling what I build. Every wall I\u2019ve hit became something that shipped: '
            'AceCard at school, Snowball after it, and 10 tools since.')
    body, last = rich(theme, line, rx, wbase + 70, 18, 410, 27, weight=500, align='start', balance=False,
                      soft='muted', glow_strong=False)
    # his rule, a little larger, with a thin vermilion line under "Use it."
    r1, r2 = 'Don\u2019t name the circumstance. ', 'Use it.'
    rfs = 21
    ry = last + 50
    rule = text(theme, r1 + r2, rx, ry, rfs, 700, track=-.01)
    ux = rx + ink.width(r1, rfs, 700, -.01) + rfs * -.01
    uw = ink.width(r2, rfs, 700, -.01)
    rule += f'<path d="M{ux:.1f} {ry + 7:.1f}H{ux + uw:.1f}" stroke="{VERM}" stroke-width="2" stroke-linecap="round"/>'
    H = max(372, round(ry + 48))
    bg, frame, clip = panel(theme, M, 0, W - 2 * M, H, r=12)
    # photo, a paper print turned a little, taped at the top-left corner
    pw, ph = 196, 245
    fx, fy = 62, round((H - ph) / 2 + 6)
    cx, cy = fx + pw / 2, fy + ph / 2
    mat = 11
    shadow = (f'<rect x="{fx - mat + 5}" y="{fy - mat + 8}" width="{pw + 2 * mat}" height="{ph + 2 * mat}" rx="2" '
              f'fill="#000" opacity="{.22 if light else .5}" filter="url(#soft)"/>')
    print_ = (f'<rect x="{fx - mat}" y="{fy - mat}" width="{pw + 2 * mat}" height="{ph + 2 * mat}" rx="2" fill="#fbf8f1" '
              f'stroke="#191612" stroke-opacity="{.85 if light else 0}" stroke-width="1.5"/>'
              f'<image x="{fx}" y="{fy}" width="{pw}" height="{ph}" href="{IMG["me"]}" preserveAspectRatio="xMidYMid slice"/>'
              f'<rect x="{fx}" y="{fy}" width="{pw}" height="{ph}" fill="none" stroke="#191612" stroke-opacity=".35" stroke-width="1"/>')
    tape = (f'<g transform="translate({fx - mat + 6} {fy - mat + 4}) rotate(-38)">'
            f'<rect x="-40" y="-12" width="80" height="24" fill="#efe3c6" fill-opacity=".86" stroke="#191612" stroke-opacity=".22" stroke-width="1"/>'
            f'<path d="M-40 -12 l3 4 -3 4 3 4 -3 4 3 4 -3 4 M40 -12 l-3 4 3 4 -3 4 3 4 -3 4 3 4" fill="none" stroke="#191612" stroke-opacity=".18" stroke-width="1"/></g>')
    photo = f'<g transform="rotate(-3.5 {cx} {cy})">{shadow}{print_}{tape}</g>'
    # speech bubble over the top of the print, its tail on his head
    bt = 'I\u2019m a builder.'
    bfs = 17
    bw = ink.width(bt, bfs, 700) + 34
    bx, by, bh = 66, fy + 20, 44
    tip = (176, by + bh + 34)
    t0 = bx + bw * .62
    tail = f'M{t0 - 13:.1f} {by + bh - 2} L{tip[0]} {tip[1]} L{t0 + 11:.1f} {by + bh - 2}'
    bubble = (f'<g><rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="{bh / 2}" fill="#ffffff" stroke="#191612" stroke-width="2"/>'
              f'<path d="{tail}" fill="#ffffff" stroke="#191612" stroke-width="2" stroke-linejoin="round"/>'
              f'<path d="M{t0 - 11.5:.1f} {by + bh - 1.5} L{t0 + 9.5:.1f} {by + bh - 1.5}" stroke="#ffffff" stroke-width="3.4"/>'
              f'<path d="{ink.path(bt, bx + bw / 2, by + bh / 2 + 6, bfs, 700, "middle")}" fill="#191612"/></g>')
    soft = '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>'
    svg = bg + f'<g clip-path="url(#pc)">{photo}</g>' + bubble + word + wv + body + rule + frame
    return doc(W, H, clip + svg, FEATURE_ALT, defs(theme) + soft)


DONE = [
    ('acecard', 'ace', 'AceCard', 'Founder',
     'An NFC card that became voice-to-CRM. **$27,000** sold in 3 months, on ads he made himself.'),
    ('snowball', 'echo', 'Snowball', 'Co-founder, head of product and delivery',
     'A LinkedIn growth system for founders. One VC\u2019s account went from **200,000** to **3.4 million** monthly impressions in 5 months.'),
    ('phos', 'phos', 'Phos', 'Co-founder',
     'A bespoke AI studio building in-house products for **$100M+** companies. I built the brand, the playbook, the offers and our first site.'),
]
CHIP_PAD = {'echo': .06, 'phos': .18, 'ace': .16}


def done_cards(theme):
    """Three cards across: mark and name, the role under them, then what it was."""
    w = W / 3
    pad = 20
    x0 = M + pad
    maxw = w - 2 * M - 2 * pad
    rls = {k: ink.wrap(role, 13, maxw, 500) for k, _, _, role, _ in DONE}
    nr = max(len(v) for v in rls.values())
    nl = max(len(wrap_tokens(parse(b), 14.5, maxw, 500, 0)) for *_, b in DONE)
    body_y = 84 + (nr - 1) * 18 + 32
    H = round(body_y + (nl - 1) * 21 + 26)
    out = {}
    for key, chip, name, role, body_md in DONE:
        bg, frame, clip = panel(theme, M, 0, w - 2 * M, H, r=12)
        c = 40
        pad_i = c * CHIP_PAD.get(chip, .16)
        cbg = theme['chip']
        stroke = ' stroke="#191612" stroke-opacity=".3" stroke-width="1"' if theme['name'] == 'light' else ''
        cid = f'chipc-{key}'
        chip_svg = (f'<clipPath id="{cid}"><rect x="{x0}" y="22" width="{c}" height="{c}" rx="{c * .22:.1f}"/></clipPath>'
                    f'<rect x="{x0}" y="22" width="{c}" height="{c}" rx="{c * .22:.1f}" fill="{cbg}"{stroke}/>'
                    f'<image x="{x0 + pad_i:.1f}" y="{22 + pad_i:.1f}" width="{c - 2 * pad_i:.1f}" height="{c - 2 * pad_i:.1f}" '
                    f'href="{IMG[chip]}" clip-path="url(#{cid})"/>')
        t = text(theme, name, x0 + c + 12, 50, 22, 800, track=-.02)
        r = ''.join(text(theme, ln, x0, 84 + i * 18, 13, 500, key='muted') for i, ln in enumerate(rls[key]))
        body, _ = rich(theme, body_md, x0, body_y, 14.5, maxw, 21, weight=500, align='start', balance=False,
                       soft='muted', glow_strong=False)
        alt = f'{name}: {role}. {re.sub(r"[*]", "", body_md)}'
        out[key] = (doc(w, H, clip + bg + chip_svg + t + r + body + frame, alt, defs(theme)), alt)
    return out


PROOF = [
    ('$27,000', None, 'in 3 months, from AceCard'),
    ('200K', '3.4M', 'monthly LinkedIn impressions for one VC in 5 months, at Snowball'),
    ('0.5%', '3.5%', 'positive reply rate on the cold email campaign he ran for Snowball'),
]
PROOF_ALT = ('$27,000 in 3 months, from AceCard. 200K to 3.4M monthly LinkedIn impressions for one VC in 5 months, at Snowball. '
             '0.5% to 3.5% positive reply rate on the cold email campaign he ran for Snowball.')


def proof(theme):
    pad = 26
    colw = (W - 2 * M - 2 * pad) / 3
    nl = max(len(ink.balance(c, 14.5, colw - 12, 500)) for *_, c in PROOF)
    H = round(96 + (nl - 1) * 21 + 34)
    bg, frame, clip = panel(theme, M, 0, W - 2 * M, H, r=12)
    out = []
    for i, (a, b, cap) in enumerate(PROOF):
        cx = M + pad + colw * (i + .5)
        fs = 30
        if b:
            arrow = ' → '
            wa, wr, wb = (ink.width(s, fs, 700, -.02) for s in (a, arrow, b))
            x = cx - (wa + wr + wb) / 2
            out.append(text(theme, a, x, 58, fs, 700, track=-.02))
            out.append(text(theme, arrow, x + wa, 58, fs, 700, key='verm', track=-.02))
            out.append(text(theme, b, x + wa + wr, 58, fs, 700, track=-.02))
        else:
            out.append(text(theme, a, cx, 58, fs, 700, anchor='middle', track=-.02))
        for j, ln in enumerate(ink.balance(cap, 14.5, colw - 12, 500)):
            out.append(text(theme, ln, cx, 88 + j * 21, 14.5, 500, key='muted', anchor='middle'))
        if i:
            xx = M + pad + colw * i
            out.append(f'<path d="M{xx:.1f} 30V{H - 30}" stroke="{theme["rule"][0]}" stroke-opacity="{theme["rule"][1]}" stroke-width="1"/>')
    return doc(W, H, clip + bg + ''.join(out) + frame, PROOF_ALT, defs(theme))


def repo_captions(theme):
    w = W / 2
    pad = 22
    maxw = w - 2 * M - 2 * pad
    out = {}
    for idx, (repo, name, s) in enumerate(REPOS):
        pair = REPOS[idx - idx % 2: idx - idx % 2 + 2]  # both cards in a row share one height
        nl = max(len(ink.wrap(p[2], 15, maxw, 500)) for p in pair)
        H = round(72 + (nl - 1) * 22 + 28)
        bg, frame, clip = panel(theme, M, 0, w - 2 * M, H, r=12)
        x0 = M + pad
        t = text(theme, name, x0, 40, 20, 800, track=-.015)
        slug = repo + ' ↗'
        sl = text(theme, slug, w - M - pad, 40, 13, 500, key='muted', anchor='end')
        ls = ink.wrap(s, 15, maxw, 500)
        body = ''.join(text(theme, ln, x0, 72 + i * 22, 15, 500, key='muted') for i, ln in enumerate(ls))
        alt = f'{name}: {s} Repo: {USER}/{repo}'
        out[repo] = (doc(w, H, clip + bg + t + sl + body + frame, alt, defs(theme)), alt)
    return out


def repo_banner(repo, theme):
    """The repo's README banner as a framed print, 2x for sharp screens, with the transparent side margins."""
    src = Image.open(os.path.join(V7, 'img', 'repos', f'{repo}-banner.webp')).convert('RGB')
    S = 2
    cw = int((W / 2 - 2 * M) * S)  # 810
    ch = round(cw * src.height / src.width)
    canvas = Image.new('RGBA', (int(W / 2 * S), ch), (0, 0, 0, 0))
    pic = src.resize((cw, ch), Image.LANCZOS).convert('RGBA')
    mask = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=12 * S, fill=255)
    canvas.paste(pic, (M * S, 0), mask)
    d = ImageDraw.Draw(canvas)
    if theme['name'] == 'light':
        d.rounded_rectangle((M * S, 0, M * S + cw - 1, ch - 1), radius=12 * S, outline=(25, 22, 18, 255), width=2 * S)
    else:
        d.rounded_rectangle((M * S, 0, M * S + cw - 1, ch - 1), radius=12 * S, outline=(255, 255, 255, 46), width=S)
    name = f'repo-{repo}-{theme["name"]}.webp'
    canvas.save(os.path.join(ASSETS, name), 'WEBP', quality=80, method=6)
    return name


def footer(theme):
    H = 178
    bg, frame, clip = panel(theme, M, 0, W - 2 * M, H, r=12)
    s = seal(W / 2, 44, 20, theme, 'sealf')
    t = text(theme, 'Vedish Kukshal, India', W / 2, 96, 19, 600, anchor='middle')
    sky = clouds(theme, M, W - M, H - 14, H, seed=8, rmin=14, rmax=32)
    return doc(W, H, clip + bg + s + t + sky + frame, 'Vedish Kukshal, India', defs(theme))


# ---------------------------------------------------------------- README

def pic(name, alt, width, href=None, ext='svg'):
    p = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.{ext}">'
         f'<img src="assets/{name}-light.{ext}" alt="{alt}" width="{width}"></picture>')
    return f'<a href="{href}">{p}</a>' if href else p


def esc_attr(s):
    return s.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def readme(done_alts, cap_alts):
    L = []
    L.append('<div align="center">\n')
    L.append(pic('banner', esc_attr(BIO_PLAIN), '100%', LINKS['site']) + '\n')
    bw = f'{100 / len(BUTTONS):.2f}%'
    L.append(''.join(pic(f'btn-{k}', lbl.replace(' \u2197', ''), bw, LINKS[k]) for k, lbl, _ in BUTTONS) + '\n')
    # the whole block links to the site: a README anchor cannot point at a section made of images
    L.append(pic('feature-me', esc_attr(FEATURE_ALT), '100%', LINKS['site']) + '\n')
    L.append(pic('h-done', 'Done', '100%') + '\n')
    L.append(pic('card-acecard', esc_attr(done_alts['acecard']), '33.33%') +
             pic('card-snowball', esc_attr(done_alts['snowball']), '33.33%', SNOWBALL_URL) +
             pic('card-phos', esc_attr(done_alts['phos']), '33.33%', PHOS_URL) + '\n')
    L.append(pic('h-proof', 'Proof', '100%') + '\n')
    L.append(pic('proof', esc_attr(PROOF_ALT), '100%') + '\n')
    L.append(pic('h-builds', 'Builds', '100%') + '\n')
    for i in range(0, len(REPOS), 2):
        a, b = REPOS[i], REPOS[i + 1]
        row1 = ''.join(pic(f'repo-{r}', esc_attr(f'{n}, its README banner'), '50%', f'https://github.com/{USER}/{r}', 'webp')
                       for r, n, _ in (a, b))
        row2 = ''.join(pic(f'cap-{r}', esc_attr(cap_alts[r]), '50%', f'https://github.com/{USER}/{r}') for r, _, _ in (a, b))
        L.append(row1 + '<br>\n' + row2 + '\n')
    L.append(pic('h-ink', 'A year in ink', '100%') + '\n')
    L.append(pic('ink-graph', 'His GitHub contributions for the last year, drawn as ink dots on paper, redrawn every day. '
                 'The busiest day is marked in red.', '100%') + '\n')
    L.append(pic('footer', 'Vedish Kukshal, India', '100%', LINKS['site']) + '\n')
    L.append('</div>\n')
    with open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L))


def main():
    global IMG
    IMG = load_images()
    os.makedirs(ASSETS, exist_ok=True)
    done_alts, cap_alts = {}, {}
    for tn, th in THEMES.items():
        save(f'banner-{tn}.svg', banner(th))
        for k, lbl, prim in BUTTONS:
            save(f'btn-{k}-{tn}.svg', button(th, lbl, prim))
        save(f'feature-me-{tn}.svg', feature(th))
        for key, title in [('done', 'Done'), ('proof', 'Proof'), ('builds', 'Builds'), ('ink', 'A year in ink')]:
            save(f'h-{key}-{tn}.svg', header(th, title))
        for key, (svg, alt) in done_cards(th).items():
            save(f'card-{key}-{tn}.svg', svg)
            done_alts[key] = alt
        save(f'proof-{tn}.svg', proof(th))
        for repo, (svg, alt) in repo_captions(th).items():
            save(f'cap-{repo}-{tn}.svg', svg)
            cap_alts[repo] = alt
            repo_banner(repo, th)
        save(f'footer-{tn}.svg', footer(th))
    readme(done_alts, cap_alts)
    print('built', len(os.listdir(ASSETS)), 'files in', ASSETS)


if __name__ == '__main__':
    main()

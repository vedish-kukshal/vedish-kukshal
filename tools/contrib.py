"""Draws the last year of GitHub contributions as ink on paper (and white on black for dark mode).

  python tools/contrib.py [login]

Standard library only, so the GitHub Action runs it on a bare runner. Data, in order of preference:
  1. GraphQL API with $GITHUB_TOKEN (the Action's own token; no other secret),
  2. the public contributions calendar at github.com/users/<login>/contributions (no auth),
  3. nothing: an empty year (paper and faint dots).
Writes assets/ink-graph-light.svg and assets/ink-graph-dark.svg.
"""
import datetime as dt, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from inkfont import Ink
from look import W, M, VERM, THEMES, fill, defs, doc, panel

ink = Ink()
LEVEL = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def from_graphql(login, token):
    q = ('query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{'
         'weeks{contributionDays{date contributionCount contributionLevel}}}}}}')
    req = urllib.request.Request('https://api.github.com/graphql',
                                 data=json.dumps({'query': q, 'variables': {'login': login}}).encode(),
                                 headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json',
                                          'User-Agent': 'ink-graph'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return [(d['date'], d['contributionCount'], LEVEL.get(d['contributionLevel'], 0))
            for w in weeks for d in w['contributionDays']]


def from_public_page(login):
    req = urllib.request.Request(f'https://github.com/users/{login}/contributions', headers={'User-Agent': 'ink-graph'})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode('utf-8', 'replace')
    counts = {}
    for m in re.finditer(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]*)', html):
        n = re.match(r'(\d[\d,]*) contribution', m.group(2))
        counts[m.group(1)] = int(n.group(1).replace(',', '')) if n else 0
    days = []
    for m in re.finditer(r'<td[^>]*\bdata-date="([\d-]+)"[^>]*>', html):
        tag = m.group(0)
        idm, lvm = re.search(r'\bid="([^"]+)"', tag), re.search(r'data-level="(\d)"', tag)
        days.append((m.group(1), counts.get(idm.group(1) if idm else '', 0), int(lvm.group(1)) if lvm else 0))
    if not days:
        raise ValueError('no calendar found')
    return sorted(days)


def empty_year():
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    return [((start + dt.timedelta(days=i)).isoformat(), 0, 0) for i in range((today - start).days + 1)]


def get_days(login):
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        try:
            return from_graphql(login, token), 'graphql'
        except Exception as e:  # keep going with the public page
            print('graphql failed:', e)
    try:
        return from_public_page(login), 'public page'
    except Exception as e:
        print('public page failed:', e)
    return empty_year(), 'empty'


def draw(days, theme):
    light = theme['name'] == 'light'
    pad = 26
    first = dt.date.fromisoformat(days[0][0])
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    cells = []
    for ds, n, lv in days:
        d = dt.date.fromisoformat(ds)
        cells.append(((d - sunday).days // 7, (d.weekday() + 1) % 7, d, n, lv))
    ncol = max(c[0] for c in cells) + 1
    gx0, gy0 = M + pad + 4, 64
    pitch = (W - 2 * M - 2 * pad - 8) / ncol
    gh = pitch * 7
    H = round(gy0 + gh + 60)
    bg, frame, clip = panel(theme, M, 0, W - 2 * M, H, r=12)

    busiest = max(cells, key=lambda c: (c[3], c[4], c[2])) if any(c[3] or c[4] for c in cells) else None
    total = sum(c[3] for c in cells)
    radius = [pitch * .07, pitch * .2, pitch * .28, pitch * .36, pitch * .44]
    alpha = [.16, .4, .58, .76, .93] if light else [.2, .38, .56, .78, .97]
    col = '#191612' if light else '#ffffff'

    wash, dots, empty = [], [], []
    for wk, wd, d, n, lv in cells:
        if busiest and (wk, wd) == busiest[:2]:
            continue
        cx, cy = gx0 + (wk + .5) * pitch, gy0 + (wd + .5) * pitch
        if lv == 0:
            empty.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius[0]:.2f}"/>')
            continue
        r = radius[lv]
        wash.append(f'<circle cx="{cx + .4:.1f}" cy="{cy + .3:.1f}" r="{r * 1.55:.2f}" fill-opacity="{alpha[lv] * .16:.3f}"/>')
        dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.2f}" fill-opacity="{alpha[lv]:.2f}"/>')
    if light:
        fx = ('<filter id="wash" x="-10%" y="-20%" width="120%" height="140%">'
              '<feTurbulence type="fractalNoise" baseFrequency=".22" numOctaves="2" seed="5" result="n"/>'
              '<feDisplacementMap in="SourceGraphic" in2="n" scale="1.5" xChannelSelector="R" yChannelSelector="G" result="d"/>'
              '<feGaussianBlur in="d" stdDeviation=".45"/></filter>')
        dotfilter = 'url(#wash)'
    else:
        fx = ('<filter id="dglow" x="-10%" y="-20%" width="120%" height="140%">'
              '<feGaussianBlur in="SourceAlpha" stdDeviation="2.4" result="b"/><feFlood flood-color="#fff" flood-opacity=".38"/>'
              '<feComposite in2="b" operator="in" result="g"/><feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        dotfilter = 'url(#dglow)'
    g = (f'<g fill="{col}" fill-opacity="{alpha[0]}">{"".join(empty)}</g>'
         f'<g fill="{col}" filter="{dotfilter}">{"".join(wash)}{"".join(dots)}</g>')

    red = ''
    if busiest:
        wk, wd = busiest[:2]
        cx, cy = gx0 + (wk + .5) * pitch, gy0 + (wd + .5) * pitch
        r = radius[4] * 1.08
        red = (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 1.55:.2f}" fill="{VERM}" fill-opacity=".16"/>'
               f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.2f}" fill="{VERM}"/>')

    # month labels where a month starts
    labels, last_m = [], None
    for wk, wd, d, n, lv in sorted(cells, key=lambda c: (c[0], c[1])):
        if d.day <= 7 and wd == 0 or (last_m is None and wd == 0):
            if d.month != last_m and wk < ncol - 2:
                labels.append(ink.path(MONTHS[d.month - 1], gx0 + wk * pitch + pitch * .1, gy0 - 12, 12, 500))
                last_m = d.month
    lab = f'<path d="{" ".join(labels)}" {fill(theme, "muted")}/>'

    # caption
    cy = H - 26
    x = gx0
    tot = f'{total:,}'
    parts = [ink.path(tot, x, cy, 15, 700)]
    strong = f'<path d="{parts[0]}" {fill(theme, "strong")}/>'
    x2 = x + ink.width(tot, 15, 700) + ink.width(' ', 15, 500)
    rest = ink.path(('contribution' if total == 1 else 'contributions') + ' in the last year', x2, cy, 15, 500)
    cap = strong + f'<path d="{rest}" {fill(theme, "muted")}/>'
    if busiest:
        b = busiest
        when = f'{b[2].day} {MONTHS[b[2].month - 1]}'
        note = (f'busiest day: {when}, {b[3]:,} contribution' + ('' if b[3] == 1 else 's')) if b[3] else f'busiest day: {when}'
        xr = W - M - pad - 4
        nw = ink.width(note, 14, 500)
        cap += (f'<path d="{ink.path(note, xr, cy, 14, 500, "end")}" {fill(theme, "muted")}/>'
                f'<circle cx="{xr - nw - 11:.1f}" cy="{cy - 5:.1f}" r="5" fill="{VERM}"/>')
    label = (f'GitHub contributions for the last year, drawn as ink dots: {total:,} in all.' +
             (f' The red dot is the busiest day, {b[2].isoformat()}.' if busiest else ''))
    body = clip + bg + lab + g + red + cap + frame
    return doc(W, H, body, label, defs(theme) + fx)


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('GH_LOGIN') or os.environ.get('GITHUB_REPOSITORY_OWNER') or 'vedish-kukshal'
    days, src = get_days(login)
    os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
    for tn, th in THEMES.items():
        with open(os.path.join(ROOT, 'assets', f'ink-graph-{tn}.svg'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(draw(days, th))
    print(f'{login}: {len(days)} days from {src}, {sum(d[1] for d in days)} contributions')


if __name__ == '__main__':
    main()

"""Generate index.html — one static, deterministic HyperFrames composition."""
import json, os, sys, io, html

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PROJ = r'C:\Users\YourName\Documents\3rd_paper\issue-showcase'
DATA = json.load(open(os.path.join(PROJ, 'assets', 'issues', 'issues.json'),
                      encoding='utf-8'))
ISSUES = DATA['issues']
C = DATA['counts']

W, H = 1920, 1080
INTRO_DUR = 4.6
CARD_DUR = 6.0
OUTRO_DUR = 6.4
INTRO_END = INTRO_DUR
OUTRO_START = INTRO_END + CARD_DUR * len(ISSUES)
TOTAL = OUTRO_START + OUTRO_DUR

E = html.escape

FIX_META = {
    'auto':           ('FIXED AUTOMATICALLY', '#3ddc97'),
    'needs-naming':   ('NEEDS A NAME',        '#ffc857'),
    'needs-figure':   ('NEEDS THE FIGURE',    '#ff7b6b'),
    'needs-person':   ('NEEDS A PERSON',      '#c98cff'),
    'needs-decision': ('NEEDS A DECISION',    '#5bc0eb'),
}


def card(i, start):
    """One issue card as a self-contained timed clip."""
    t = ISSUES[i]
    n = i + 1
    img_block = ''

    if t['images']:
        cells = []
        for k, src in enumerate(t['images']):
            cap = (t['captions'][k] if k < len(t['captions'])
                   else os.path.basename(src))
            cells.append(
                f'<figure class="shot">'
                f'<img src="{E(src)}" alt="" />'
                f'<figcaption>{E(cap)}</figcaption>'
                f'</figure>')
        cls = 'shots two' if len(t['images']) == 2 else (
            'shots four' if len(t['images']) >= 4 else 'shots one')
        extra = ''
        if t.get('written_name'):
            extra = (f'<div class="notfound">row asks for '
                     f'<code>{E(t["written_name"])}</code></div>')
        img_block = f'<div class="{cls}">{"".join(cells)}</div>{extra}'

    elif t['kind'] == 'skew':
        dist = [('A', 30.1), ('B', 36.5), ('C', 22.6), ('D', 10.8)]
        bars = []
        for L, pct in dist:
            over = ' over' if pct > 26 else (' under' if pct < 24 else '')
            bars.append(
                f'<li><span class="k">{L}</span>'
                f'<span class="track">'
                f'<i style="width:{pct / 40 * 100:.1f}%" class="{over.strip()}"></i>'
                f'<u style="left:62.5%"></u></span>'
                f'<span class="pct">{pct}%</span></li>')
        img_block = ('<div class="chart"><div class="chart-hd">'
                     'correct answer letter, share of 1,527 questions</div>'
                     '<ul class="bars">' + ''.join(bars) + '</ul>'
                     '<div class="chart-ft">the tick is 25%, where an even key '
                     'would put every letter</div></div>')

    elif t['kind'] == 'corrupt':
        opts = []
        pre = {'A': '+1.5 V', 'B': '-1.5 V', 'C': '0 V', 'D': '3.0 V'}
        for L in 'ABCD':
            bad = (L == 'A')
            val = '#ERROR!' if bad else pre[L]
            mark = '<em>answer key</em>' if bad else ''
            opts.append(
                f'<li class="opt{" bad" if bad else ""}">'
                f'<span class="k">{L}</span>'
                f'<span class="v">{E(val)}</span>{mark}</li>')
        img_block = ('<div class="sheet"><div class="sheet-hd">'
                     'Maria_questions.xlsx &middot; Questions &middot; row 288'
                     '</div><ul class="opts">' + ''.join(opts) +
                     '</ul><div class="sheet-ft">Excel stored this cell as a '
                     'formula, failed to evaluate it, and saved the error text'
                     '</div></div>')

    elif t['kind'] == 'ambiguous-mcq':
        opts = []
        vals = t['options']
        dup = set()
        seen = {}
        for L in 'ABCD':
            v = (vals.get(L) or '').strip()
            if v in seen:
                dup.add(L)
            seen[v] = L
        for L in 'ABCD':
            v = (vals.get(L) or '').strip()
            bad = L in dup
            opts.append(
                f'<li class="opt{" bad" if bad else ""}">'
                f'<span class="k">{L}</span>'
                f'<span class="v bn">{E(v)}</span>'
                f'{"<em>identical</em>" if bad else ""}</li>')
        img_block = ('<div class="sheet"><div class="sheet-hd">'
                     'Maria_questions.xlsx &middot; Questions &middot; row 87'
                     '</div><ul class="opts bnq">' + ''.join(opts) +
                     '</ul></div>')

    chip, chipcol = FIX_META[t['fix']]
    q = t['question']

    return f'''
<section class="clip card" data-start="{start:.2f}" data-duration="{CARD_DUR}"
         data-track-index="{i+1}">
  <div class="grid">
    <div class="visual">
      <div class="num"><span>{n:02d}</span><i>/{len(ISSUES)}</i></div>
      {img_block}
    </div>
    <div class="text">
      <div class="kicker" style="--c:{chipcol}">{E(chip)}</div>
      <h2>{E(t['label'])}</h2>
      <div class="prov">{E(t['who'])} &middot; {E(t['cell'])}</div>
      {f'<div class="q bn">{E(q)}</div>' if q else ''}
      <p class="why">{E(t['reason'])}</p>
    </div>
  </div>
</section>'''


cards = ''.join(card(i, INTRO_END + i * CARD_DUR) for i in range(len(ISSUES)))

thumbs = ''.join(
    f'<div class="th"><img src="{E(t["images"][0])}" alt="" />'
    f'<span>{t["n"]:02d}</span></div>'
    for t in ISSUES if t['images'])

HTML = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<title>Bangla dataset — 10 problems</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
  body {{
    margin: 0; background: #070a0f; color: #eef2f7;
    font-family: system-ui, -apple-system, sans-serif;
  }}
  .bn {{ font-family: system-ui, sans-serif; }}
  #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
  .clip {{ position: absolute; inset: 0; display: block; }}

  /* ---------- intro ---------- */
  #intro {{ display: grid; place-content: center; text-align: center;
            background: radial-gradient(1200px 700px at 50% 42%, #16243a 0%, #070a0f 68%); }}
  #intro .kicker {{ font-size: 22px; letter-spacing: .34em; color: #7d90ad; }}
  #intro .figs {{ display: flex; gap: 74px; justify-content: center;
                  align-items: flex-end; margin: 34px 0 30px; }}
  #intro .fig b {{ display: block; font-size: 132px; line-height: .92;
                   font-weight: 700; letter-spacing: -.03em; }}
  #intro .fig span {{ font-size: 19px; color: #8595ae; letter-spacing: .16em; }}
  #intro .fig.bad b {{ color: #ff7b6b; }}
  #intro h1 {{ font-size: 46px; font-weight: 600; margin: 0 0 14px; }}
  #intro p.sub {{ font-size: 24px; color: #93a3ba; margin: 0; max-width: 1080px;
                  line-height: 1.45; }}
  #bar {{ position: absolute; left: 0; bottom: 0; height: 5px;
          background: linear-gradient(90deg,#4f8cff,#3ddc97); }}

  /* ---------- cards ---------- */
  .card {{ padding: 84px 92px; }}
  .card .grid {{ display: grid; grid-template-columns: 852px 1fr;
                 gap: 74px; height: 100%; align-items: center; }}
  .card .visual {{ display: flex; flex-direction: column; }}
  .card .num {{ display: flex; align-items: baseline; gap: 8px;
                margin-bottom: 16px; }}
  .card .num span {{ font-size: 78px; font-weight: 700; color: #6b7f9c;
                     letter-spacing: -.04em; }}
  .card .num i {{ font-style: normal; font-size: 24px; color: #7d90ad; }}

  .shots {{ display: grid; gap: 16px; }}
  .shots.one {{ grid-template-columns: 1fr; }}
  .shots.two {{ grid-template-columns: 1fr 1fr; }}
  .shots.four {{ grid-template-columns: 1fr 1fr; }}
  .shot {{ margin: 0; background: #fff; border-radius: 12px; overflow: hidden;
           display: grid; place-items: center; padding: 16px;
           min-height: 430px; }}
  .shot img {{ max-width: 100%; max-height: 380px; object-fit: contain;
               image-rendering: -webkit-optimize-contrast; }}
  .shot figcaption {{ font-size: 15px; color: #43506b; padding-top: 12px;
                      text-align: center; font-family: system-ui, sans-serif; }}
  .notfound {{ margin-top: 16px; border: 2px dashed #ff7b6b; border-radius: 10px;
               padding: 14px 18px; color: #ff9c8f; font-size: 21px; }}
  .notfound code {{ font-family: ui-monospace, monospace; font-size: 20px;
                    color: #ffc4bb; }}

  .chart {{ background: #121a28; border: 1px solid #26344b; border-radius: 12px;
            padding: 30px 34px 26px; }}
  .chart-hd {{ font-size: 19px; color: #8b9cb6; margin-bottom: 26px;
               font-family: ui-monospace, monospace; }}
  .chart-ft {{ font-size: 17px; color: #6f8099; margin-top: 24px;
               padding-top: 18px; border-top: 1px solid #26344b; }}
  .bars {{ list-style: none; margin: 0; padding: 0; }}
  .bars li {{ display: flex; align-items: center; gap: 18px; margin-bottom: 20px; }}
  .bars li:last-child {{ margin-bottom: 0; }}
  .bars .k {{ width: 40px; height: 40px; flex: none; border-radius: 8px;
               background: #1e2b40; color: #93a3ba; display: grid;
               place-items: center; font-size: 21px; font-weight: 650; }}
  .bars .track {{ position: relative; flex: 1; height: 30px;
                  background: #16202f; border-radius: 6px; }}
  .bars .track i {{ position: absolute; left: 0; top: 0; bottom: 0;
                     border-radius: 6px; background: #3d6fd0; display: block; }}
  .bars .track i.over {{ background: #ff7b6b; }}
  .bars .track i.under {{ background: #4f8cff; }}
  .bars .track u {{ position: absolute; top: -6px; bottom: -6px; width: 2px;
                     background: #8595ae; }}
  .bars .pct {{ width: 76px; text-align: right; font-size: 26px;
                font-variant-numeric: tabular-nums; color: #dbe4f0; }}

  .sheet {{ background: #121a28; border: 1px solid #26344b; border-radius: 12px;
            overflow: hidden; }}
  .sheet-hd {{ font-size: 17px; color: #7f91ad; padding: 15px 22px;
               border-bottom: 1px solid #26344b; font-family: ui-monospace, monospace; }}
  .sheet-ft {{ font-size: 18px; color: #8595ae; padding: 16px 22px;
               border-top: 1px solid #26344b; line-height: 1.4; }}
  .opts {{ list-style: none; margin: 0; padding: 8px 0; }}
  .opt {{ display: flex; align-items: center; gap: 16px; padding: 15px 22px;
          font-size: 26px; }}
  .opt .k {{ width: 34px; height: 34px; flex: none; border-radius: 7px;
             background: #1e2b40; color: #93a3ba; display: grid;
             place-items: center; font-size: 19px; font-weight: 600; }}
  .opt .v {{ font-family: ui-monospace, monospace; }}
  .opt.bnq .v, .opt .v.bn {{ font-family: system-ui, sans-serif; }}
  .opt em {{ font-style: normal; margin-left: auto; font-size: 15px;
             letter-spacing: .1em; color: #ff9c8f; text-transform: uppercase; }}
  .opt.bad {{ background: rgba(255,123,107,.11); }}
  .opt.bad .k {{ background: #ff7b6b; color: #1a0f0d; }}
  .opt.bad .v {{ color: #ff9c8f; }}

  .card .text .kicker {{ display: inline-block; font-size: 15px; letter-spacing: .18em;
                         color: var(--c); border: 1px solid var(--c); border-radius: 999px;
                         padding: 7px 15px; margin-bottom: 26px; }}
  .card h2 {{ font-size: 62px; line-height: 1.06; margin: 0 0 20px;
              font-weight: 650; letter-spacing: -.02em; }}
  .card .prov {{ font-size: 21px; color: #7d90ad; font-family: ui-monospace, monospace;
                 margin-bottom: 22px; }}
  .card .q {{ font-size: 25px; color: #b9c6da; line-height: 1.5; margin-bottom: 22px;
              padding-left: 18px; border-left: 3px solid #2f4460; }}
  .card .why {{ font-size: 26px; line-height: 1.52; color: #dbe4f0; margin: 0; }}

  /* ---------- outro ---------- */
  #outro {{ padding: 78px 92px; display: grid; align-content: center; }}
  #outro h2 {{ font-size: 54px; margin: 0 0 14px; font-weight: 650; letter-spacing: -.02em; }}
  #outro .lede {{ font-size: 27px; color: #93a3ba; margin: 0 0 44px; max-width: 1240px;
                  line-height: 1.45; }}
  #outro .strip {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px;
                   margin-bottom: 46px; }}
  #outro .th {{ position: relative; background: #121a28; border: 1px solid #26344b;
                border-radius: 10px; height: 168px; display: grid;
                place-items: center; overflow: hidden; }}
  #outro .th img {{ max-width: 86%; max-height: 130px; object-fit: contain;
                    background: #fff; border-radius: 6px; padding: 8px; }}
  #outro .th span {{ position: absolute; left: 10px; top: 8px; font-size: 15px;
                      color: #8595ae; font-family: ui-monospace, monospace; }}
  #outro .tally {{ display: grid; grid-template-columns: repeat(3,1fr); gap: 22px; }}
  #outro .t {{ border: 1px solid #26344b; border-radius: 12px; padding: 24px 28px;
               background: #0e1520; }}
  #outro .t b {{ display: block; font-size: 44px; margin-bottom: 8px; }}
  #outro .t span {{ font-size: 19px; color: #8595ae; line-height: 1.4; display: block; }}
  #outro .t.ok b {{ color: #3ddc97; }}
  #outro .t.warn b {{ color: #ffc857; }}
  #outro .t.bad b {{ color: #ff7b6b; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0"
     data-width="{W}" data-height="{H}" data-duration="{TOTAL:.2f}">

  <section class="clip" id="intro" data-start="0" data-duration="{INTRO_DUR}">
    <div class="kicker">BANGLA MULTIMODAL DATASET</div>
    <div class="figs">
      <div class="fig ok"><b>{C['clean']:,}</b><span>QUESTIONS CLEAN</span></div>
      <div class="fig bad"><b>{C['quarantined']}</b><span>HELD BACK</span></div>
      <div class="fig"><b>{C['auto_fixed']}</b><span>FIXED SO FAR</span></div>
    </div>
    <h1>Ten of them, and what each one teaches</h1>
    <p class="sub">Every case below is a real row from the submissions &mdash;
       the actual figure, the actual question, the actual reason it was held back.</p>
    <div id="bar"></div>
  </section>

{cards}

  <section class="clip" id="outro" data-start="{OUTRO_START:.2f}"
           data-duration="{OUTRO_DUR}" data-track-index="{len(ISSUES)+1}">
    <h2>What the ten have in common</h2>
    <p class="lede">None of these were caught by asking whether the file existed.
       They were caught by looking at the file. That is the argument for checking
       the data, not just the schema.</p>
    <div class="strip">{thumbs}</div>
    <div class="tally">
      <div class="t ok"><b>6</b><span>solved automatically &mdash; the evidence
        was in the file or in the row itself</span></div>
      <div class="t warn"><b>1</b><span>is one question, not many: page 89 vs 88</span></div>
      <div class="t bad"><b>3</b><span>need a person: a new distractor, a figure,
        a filename</span></div>
    </div>
  </section>
</div>
<script>
const D = {json.dumps([round(INTRO_DUR, 2), round(CARD_DUR, 2), round(TOTAL, 2)])};
const tl = gsap.timeline({{ paused: true }});

// ---- intro
tl.from("#intro .kicker", {{ y: 26, opacity: 0, duration: .5, ease: "power3.out" }}, 0.1)
  .from("#intro .fig", {{ y: 40, opacity: 0, duration: .55, stagger: .09, ease: "power3.out" }}, 0.32)
  .from("#intro h1", {{ y: 26, opacity: 0, duration: .5, ease: "power3.out" }}, 0.78)
  .from("#intro p.sub", {{ y: 20, opacity: 0, duration: .5, ease: "power3.out" }}, 0.95)
  .fromTo("#bar", {{ width: 0 }}, {{ width: "100%", duration: D[0], ease: "none" }}, 0);

// ---- one entrance per card, on its own inner nodes
const cards = document.querySelectorAll(".card");
cards.forEach((card, i) => {{
  const t = {round(INTRO_END, 2)} + i * {round(CARD_DUR, 2)};
  const shots = card.querySelectorAll(".shot, .sheet");
  const prov = card.querySelector(".prov");
  const q = card.querySelector(".q");
  const why = card.querySelector(".why");
  tl.from(card.querySelector(".num"),
     {{ x: -34, opacity: 0, duration: .42, ease: "power3.out" }}, t + .06);
  if (shots.length) {{
    tl.from(shots, {{ scale: .965, opacity: 0, duration: .46,
                     stagger: .07, ease: "power3.out" }}, t + .1);
  }}
  tl.from(card.querySelector(".kicker"),
     {{ x: -22, opacity: 0, duration: .34, ease: "power2.out" }}, t + .26)
    .from(card.querySelector("h2"),
         {{ y: 26, opacity: 0, duration: .44, ease: "power3.out" }}, t + .32);
  if (prov) {{
    tl.from(prov, {{ y: 14, opacity: 0, duration: .3, ease: "power2.out" }}, t + .46);
  }}
  if (q) {{
    tl.from(q, {{ y: 14, opacity: 0, duration: .3, ease: "power2.out" }}, t + .56);
  }}
  if (why) {{
    tl.from(why, {{ y: 20, opacity: 0, duration: .46, ease: "power3.out" }}, t + .66);
  }}
}});

// ---- outro
const to = {round(OUTRO_START, 2)};
tl.from("#outro h2", {{ y: 28, opacity: 0, duration: .5, ease: "power3.out" }}, to + .08)
  .from("#outro .lede", {{ y: 20, opacity: 0, duration: .5, ease: "power3.out" }}, to + .22)
  .from("#outro .th", {{ y: 30, opacity: 0, duration: .4, stagger: .06, ease: "power3.out" }}, to + .4)
  .from("#outro .t", {{ y: 26, opacity: 0, duration: .42, stagger: .1, ease: "power3.out" }}, to + .72);

window.__timelines["main"] = tl;
</script>
</body>
</html>
'''

out = os.path.join(PROJ, 'index.html')
open(out, 'w', encoding='utf-8').write(HTML)
print(f'wrote {out}')
print(f'  duration {TOTAL:.2f}s  (intro {INTRO_DUR}s + {len(ISSUES)} x {CARD_DUR}s + outro {OUTRO_DUR}s)')
print(f'  {len(HTML):,} bytes')
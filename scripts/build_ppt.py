#!/usr/bin/env python3
"""Build a 3-page Scene Atlas PPT (HTML).

Pages:
  1. Opening: title + per-bucket value narrative
  2. (Optional) Scene chain / value-chain road with featured scenes
  3. Atlas: 4-column matrix of all scenes as colored chips

Usage:
    python3 -m scripts.build_ppt \
        --classified scenes_classified.json \
        --subgroups subgroups.json \
        --copy copy.json \
        --bg bg_uri.txt \
        --out final.html \
        [--include-chain chain.json]

Inputs:
  scenes_classified.json: list of {id, bucket, function, short_name, name, value}
  subgroups.json: {bucket: {function: [short_name, ...]}}
  copy.json: see SKILL.md "step 3" for full schema
  bg_uri.txt: base64 data URI string (produced by encode_bg.py)
  chain.json (optional): page-2 featured scenes list, format:
      [{"no":"01","bucket":"人","tag":"销售赋能","team":"赋能工程队","work":"..."}, ...]
"""
import argparse
import json
from pathlib import Path


# ---- Color palette (bucket index → color) ----------------------------------
PALETTE = [
    {  # index 0
        "key": "ren",  "hex": "#7FE4FF",
        "rgba_card": "127,228,255", "char_grad": "#1A4A6E,#0E2244",
    },
    {  # index 1
        "key": "chan", "hex": "#8CB4FF",
        "rgba_card": "140,180,255", "char_grad": "#1E3C7A,#0E2244",
    },
    {  # index 2
        "key": "xiao", "hex": "#B79CFF",
        "rgba_card": "183,156,255", "char_grad": "#3B2A7A,#0E2244",
    },
    {  # index 3
        "key": "ke",   "hex": "#FF9CE6",
        "rgba_card": "255,156,230", "char_grad": "#6E2A6E,#2A0E44",
    },
]


def palette_for(buckets: list) -> dict:
    """Map each bucket char → palette entry."""
    out = {}
    for i, b in enumerate(buckets):
        out[b] = PALETTE[i % len(PALETTE)]
    return out


# ---- HTML generation -------------------------------------------------------
def gen_page1(copy: dict, pal: dict) -> str:
    title = copy.get("p1_title", "")
    accent = copy.get("p1_accent", "")
    lines = copy.get("p1_lines", [])  # [{"char":..,"text":..}, ...]
    # Split title at accent: title may already include accent text; render two lines
    if accent and accent in title:
        head = title.replace(accent, "").strip()
    else:
        head = title
    line_html = []
    for ln in lines:
        ch = ln["char"]
        p = pal.get(ch, PALETTE[0])
        line_html.append(
            f'<div class="p1line p1line-{p["key"]}">'
            f'<span class="p1char">{ch}</span>'
            f'<span class="p1dash">——</span>'
            f'<span class="p1text">{ln["text"]}</span>'
            f"</div>"
        )
    lines_html = "\n        ".join(line_html)
    return f"""  <!-- ============ PAGE 1 ============ -->
  <section class="slide active">
    <div class="stage stage1">
      <h1 class="h1">
        {head}<br/>
        <span class="accent">{accent}</span>
      </h1>
      <div class="p1lines">
        {lines_html}
      </div>
    </div>
    <div class="pageno" id="pn1"></div>
  </section>"""


def gen_atlas_page(classified: list, sub: dict, copy: dict, pal: dict,
                   page_no_label: str) -> str:
    """Page that shows all scenes as colored chips in N columns (one per bucket)."""
    buckets = list(sub.keys())
    title = copy.get("p3_title", "全景图")
    sub_line = copy.get("p3_sub", "")
    bucket_labels = copy.get("bucket_labels", {})
    bucket_counts = {b: sum(len(v) for v in sub[b].values()) for b in buckets}
    total = sum(bucket_counts.values())

    # Column width fractions weighted by bucket count
    weights = [bucket_counts[b] for b in buckets]
    s = sum(weights) or 1
    # base 0.85 + extra by share
    fracs = [round(0.85 + (w / s) * 1.8, 2) for w in weights]
    grid_cols = " ".join(f"{f}fr" for f in fracs)

    # Chips per row per column: scale by column weight, clamp 2..4
    chips_per_row_map = {}
    for b, f in zip(buckets, fracs):
        if f >= 1.3:
            chips_per_row_map[b] = 3
        elif f >= 1.1:
            chips_per_row_map[b] = 3
        elif f >= 0.95:
            chips_per_row_map[b] = 3
        else:
            chips_per_row_map[b] = 2

    cols_html = []
    for b in buckets:
        p = pal[b]
        cats_html = []
        for g, names in sub[b].items():
            n = len(names)
            cpr = chips_per_row_map[b]
            rows = (n + cpr - 1) // cpr
            rows_attr = min(rows, 4)  # cap for CSS flex weight
            chips = "".join(
                f'<span class="atlas-chip atlas-chip-{p["key"]}">{nm}</span>'
                for nm in names
            )
            cats_html.append(
                f'<div class="atlas-cat" data-rows="{rows_attr}">'
                f'<div class="atlas-cn">{g}<span class="atlas-cnt">{n}</span></div>'
                f'<div class="atlas-chips" style="grid-template-columns:repeat({cpr},1fr)">{chips}</div>'
                f"</div>"
            )
        cols_html.append(
            f'<div class="atlas-col atlas-col-{p["key"]}">\n'
            f'  <div class="atlas-cohead">\n'
            f'    <div class="atlas-char">{b}</div>\n'
            f'    <div class="atlas-htxt"><div class="atlas-lbl">{bucket_labels.get(b, b)}</div></div>\n'
            f'    <div class="atlas-cnt2">{bucket_counts[b]}</div>\n'
            f'  </div>\n'
            f'  <div class="atlas-cats">{"".join(cats_html)}</div>\n'
            f"</div>"
        )
    cols_block = "\n".join(cols_html)

    return f"""  <!-- ============ ATLAS PAGE ============ -->
  <section class="slide">
    <div class="atlas-stage">
      <div class="atlas-head">
        <div class="h2t">{title.replace('全景', '<span class="ax">全景</span>')}</div>
        <div class="h2s">{sub_line}</div>
      </div>
      <div class="atlas-grid" style="grid-template-columns:{grid_cols}">
{cols_block}
      </div>
    </div>
    <div class="pageno">{page_no_label}</div>
  </section>"""


def gen_chain_page(chain: list, pal: dict, copy: dict, page_no_label: str) -> str:
    """Minimal value-chain page: cards in a flowing row.
    chain: [{"no":"01","bucket":"人","tag":"销售赋能","team":"队名","work":"作品名"},...]
    """
    cards_html = []
    for i, c in enumerate(chain):
        p = pal.get(c["bucket"], PALETTE[0])
        cards_html.append(
            f'<div class="chain-card chain-card-{p["key"]}">'
            f'<div class="cc-badge"><div class="cc-no">{c.get("no","")}</div>'
            f'<div class="cc-tag">{c["bucket"]} · {c.get("tag","")}</div></div>'
            f'<div class="cc-info"><div class="cc-team">{c.get("team","")}</div>'
            f'<div class="cc-work">{c.get("work","")}</div></div>'
            f"</div>"
        )
    cards_block = "\n      ".join(cards_html)
    title = copy.get("p2_title", "价值链节点")
    sub = copy.get("p2_sub", "")
    return f"""  <!-- ============ CHAIN PAGE ============ -->
  <section class="slide">
    <div class="chain-stage">
      <div class="chain-head">
        <div class="ch-title">{title}</div>
        <div class="ch-sub">{sub}</div>
      </div>
      <div class="chain-grid">
      {cards_block}
      </div>
    </div>
    <div class="pageno">{page_no_label}</div>
  </section>"""


# ---- CSS template (string with placeholders) -------------------------------
def gen_css(bg_uri: str, pal: dict) -> str:
    """Generate CSS, injecting bg + per-bucket color rules."""
    # Per-bucket atlas color rules
    atlas_color_rules = []
    p1_color_rules = []
    chain_color_rules = []
    for b, p in pal.items():
        key = p["key"]
        rgba = p["rgba_card"]
        cg = p["char_grad"]
        atlas_color_rules.append(
            f"  .atlas-col-{key}  {{ background:linear-gradient(180deg, rgba({rgba},.13), rgba(8,14,42,.65)); border-color:rgba({rgba},.35); }}\n"
            f"  .atlas-col-{key}  .atlas-char {{ background:linear-gradient(135deg,{cg}); }}\n"
            f"  .atlas-chip-{key} {{ background:rgba({rgba},.18); border:1px solid rgba({rgba},.55); color:#fff; }}\n"
        )
        p1_color_rules.append(
            f"  .p1line-{key} {{ border-left-color:{p['hex']}; background:linear-gradient(90deg, rgba({rgba},.22), rgba(8,14,42,.55) 70%); }}\n"
            f"  .p1line-{key} .p1char {{ background:linear-gradient(135deg,{cg}); border:1px solid rgba({rgba},.6); }}\n"
        )
        chain_color_rules.append(
            f"  .chain-card-{key} {{ background:linear-gradient(135deg, rgba({rgba},.16), rgba(8,14,42,.65)); border-color:rgba({rgba},.4); }}\n"
            f"  .chain-card-{key} .cc-no {{ background:linear-gradient(135deg,{cg}); color:#fff; }}\n"
        )

    return f"""
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html, body {{
    width:100%; height:100%; background:#000;
    font-family:"PingFang SC","Microsoft YaHei","Helvetica Neue",Arial,sans-serif;
    overflow:hidden;
  }}
  .deck {{
    position:fixed; inset:0;
    display:flex; align-items:center; justify-content:center;
    background:#000;
  }}
  .stageWrap {{
    position:relative; width:1280px; height:720px;
    transform-origin:center center;
  }}
  .slide {{
    position:absolute; inset:0;
    width:1280px; height:720px;
    overflow:hidden;
    color:#fff;
    background-image: url("{bg_uri}");
    background-size:cover; background-position:center; background-repeat:no-repeat;
    box-shadow: 0 20px 60px rgba(0,0,0,.6);
    opacity:0; visibility:hidden;
    transition:opacity .35s ease;
  }}
  .slide.active {{ opacity:1; visibility:visible; }}

  .pageno {{ position:absolute; right:36px; bottom:24px; color:#6E80B8; font-size:12px; letter-spacing:.2em; z-index:3; }}

  /* ========== Page 1: opening ========== */
  .stage1 {{
    position:absolute;
    left:72px; right:auto;
    top:200px;
    max-width:760px;
    display:flex; flex-direction:column;
    gap:60px;
    z-index:2;
  }}
  .h1 {{
    font-size:52px; font-weight:800; line-height:1.35;
    color:#fff;
    text-shadow:0 4px 24px rgba(0,0,0,.65);
  }}
  .h1 .accent {{
    background:linear-gradient(90deg,#7FE4FF 0%,#B79CFF 55%,#FF9CE6 100%);
    -webkit-background-clip:text; background-clip:text; color:transparent;
  }}
  .p1lines {{ display:flex; flex-direction:column; gap:12px; max-width:760px; }}
  .p1line {{
    display:flex; align-items:center; gap:12px;
    padding:11px 16px;
    background:rgba(8,14,42,.55);
    border:1px solid rgba(255,255,255,.18);
    border-left-width:4px;
    border-radius:10px;
    backdrop-filter:blur(4px);
    box-shadow:0 4px 14px rgba(0,0,0,.4);
    white-space:nowrap;
  }}
  .p1char {{
    width:38px; height:38px; border-radius:10px;
    display:flex; align-items:center; justify-content:center;
    font-size:22px; font-weight:900; color:#fff;
    flex-shrink:0; text-shadow:0 1px 6px rgba(0,0,0,.6);
  }}
  .p1dash {{ color:#9FB8FF; font-weight:700; font-size:16px; flex-shrink:0; }}
  .p1text {{ font-size:15.5px; line-height:1.4; color:#E8EEFF; letter-spacing:.01em; }}
{''.join(p1_color_rules)}

  /* ========== Atlas page ========== */
  .atlas-stage {{
    position:absolute; left:36px; right:36px; top:60px; bottom:50px; z-index:2;
    display:flex; flex-direction:column;
  }}
  .atlas-head {{ text-align:center; margin-bottom:10px; }}
  .atlas-head .h2t {{
    font-size:24px; font-weight:900; letter-spacing:.06em; color:#fff;
    text-shadow:0 2px 12px rgba(0,0,0,.7);
  }}
  .atlas-head .h2t .ax {{
    background:linear-gradient(90deg,#7FE4FF 0%,#B79CFF 55%,#FF9CE6 100%);
    -webkit-background-clip:text; background-clip:text; color:transparent;
  }}
  .atlas-head .h2s {{ font-size:11px; letter-spacing:.32em; color:#B6C8FF; margin-top:4px; }}
  .atlas-grid {{ flex:1; display:grid; gap:10px; min-height:0; }}
  .atlas-col {{
    display:flex; flex-direction:column;
    background:rgba(8,14,42,.55); border:1px solid rgba(255,255,255,.14);
    border-radius:12px; padding:10px;
    backdrop-filter:blur(3px); box-shadow:0 6px 18px rgba(0,0,0,.4);
    min-height:0;
  }}
  .atlas-cohead {{
    display:grid; grid-template-columns:32px 1fr auto;
    align-items:center; gap:6px;
    padding:0 2px 7px 2px;
    border-bottom:1px dashed rgba(255,255,255,.18);
    margin-bottom:7px;
    flex:0 0 auto;
  }}
  .atlas-char {{
    width:32px; height:32px; border-radius:8px;
    display:flex; align-items:center; justify-content:center;
    font-size:20px; font-weight:900; color:#fff;
  }}
  .atlas-lbl {{ font-size:10px; font-weight:800; color:#fff; letter-spacing:.05em; }}
  .atlas-cnt2 {{
    font-size:16px; font-weight:900; color:#fff;
    padding:1px 9px; border-radius:999px;
    background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.2);
  }}
  .atlas-cats {{ flex:1; display:flex; flex-direction:column; gap:6px; min-height:0; }}
  .atlas-cat {{ display:flex; flex-direction:column; min-height:0; }}
  .atlas-cat[data-rows="1"] {{ flex:1 1 0; }}
  .atlas-cat[data-rows="2"] {{ flex:2 2 0; }}
  .atlas-cat[data-rows="3"] {{ flex:3 3 0; }}
  .atlas-cat[data-rows="4"] {{ flex:4 4 0; }}
  .atlas-cn {{
    font-size:10px; font-weight:800; letter-spacing:.08em;
    color:#fff; opacity:.95;
    margin-bottom:3px;
    flex:0 0 auto;
    display:flex; align-items:center; gap:5px;
  }}
  .atlas-cnt {{
    font-size:9px; font-weight:700;
    padding:0px 5px; border-radius:999px;
    background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.2);
    color:#D8DFFF;
  }}
  .atlas-chips {{ flex:1; display:grid; gap:4px; grid-auto-rows:1fr; min-height:0; }}
  .atlas-chip {{
    font-size:10.5px; line-height:1.05; font-weight:700;
    border-radius:5px; white-space:nowrap;
    color:#fff; text-shadow:0 1px 4px rgba(0,0,0,.4);
    display:flex; align-items:center; justify-content:center;
    padding:0 4px; overflow:hidden;
    min-height:0; min-width:0;
  }}
{''.join(atlas_color_rules)}

  /* ========== Chain page (optional) ========== */
  .chain-stage {{ position:absolute; left:56px; right:56px; top:60px; bottom:50px; z-index:2; display:flex; flex-direction:column; }}
  .chain-head {{ text-align:center; margin-bottom:18px; }}
  .chain-head .ch-title {{ font-size:26px; font-weight:900; color:#fff; letter-spacing:.06em; }}
  .chain-head .ch-sub {{ font-size:12px; color:#B6C8FF; letter-spacing:.2em; margin-top:6px; }}
  .chain-grid {{
    flex:1; display:grid;
    grid-template-columns:repeat(auto-fit, minmax(220px, 1fr));
    gap:14px;
    align-content:start;
  }}
  .chain-card {{
    background:rgba(8,14,42,.55); border:1px solid rgba(255,255,255,.16);
    border-radius:12px; padding:12px;
    backdrop-filter:blur(3px); box-shadow:0 6px 18px rgba(0,0,0,.4);
    display:flex; flex-direction:column; gap:8px;
  }}
  .cc-badge {{ display:flex; align-items:center; gap:8px; }}
  .cc-no {{
    width:36px; height:36px; border-radius:10px;
    display:flex; align-items:center; justify-content:center;
    font-size:16px; font-weight:900;
  }}
  .cc-tag {{ font-size:12px; color:#D8DFFF; letter-spacing:.08em; font-weight:700; }}
  .cc-team {{ font-size:14px; font-weight:800; color:#fff; }}
  .cc-work {{ font-size:11.5px; color:#D8DFFF; line-height:1.4; }}
{''.join(chain_color_rules)}
"""


# ---- JS (page nav + autofit) -----------------------------------------------
JS = r"""
(function(){
  var stage = document.getElementById('stageWrap');
  var slides = document.querySelectorAll('.slide');
  var pagenos = document.querySelectorAll('.pageno');
  var idx = 0;
  function show(n){
    if(n < 0) n = 0;
    if(n >= slides.length) n = slides.length - 1;
    slides.forEach(function(s, i){ s.classList.toggle('active', i === n); });
    idx = n;
  }
  function fit(){
    var w = window.innerWidth || document.documentElement.clientWidth;
    var h = window.innerHeight || document.documentElement.clientHeight;
    if(!w || !h){ requestAnimationFrame(fit); return; }
    var k = Math.min(w/1280, h/720);
    stage.style.transform = 'scale(' + k + ')';
  }
  // Auto-fill page numbers like 01 / N
  var total = slides.length;
  pagenos.forEach(function(el, i){
    if(!el.textContent.trim()){
      el.textContent = String(i+1).padStart(2,'0') + ' / ' + String(total).padStart(2,'0');
    }
  });
  window.addEventListener('resize', fit);
  window.addEventListener('load', fit);
  document.addEventListener('DOMContentLoaded', fit);
  if(window.ResizeObserver){ try { new ResizeObserver(fit).observe(document.documentElement); } catch(e){} }
  window.addEventListener('keydown', function(e){
    if(e.key === 'ArrowDown' || e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' '){
      e.preventDefault(); show(idx + 1);
    } else if(e.key === 'ArrowUp' || e.key === 'ArrowLeft' || e.key === 'PageUp'){
      e.preventDefault(); show(idx - 1);
    } else if(e.key === 'Home'){ e.preventDefault(); show(0); }
    else if(e.key === 'End'){ e.preventDefault(); show(slides.length - 1); }
    else if(e.key === 'f' || e.key === 'F'){
      if(!document.fullscreenElement){ document.documentElement.requestFullscreen(); }
      else { document.exitFullscreen(); }
    }
  });
  document.addEventListener('click', function(){ show(idx + 1); });
  fit();
})();
"""


# ---- Main ------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classified", required=True)
    ap.add_argument("--subgroups", required=True)
    ap.add_argument("--copy", required=True)
    ap.add_argument("--bg", required=True)
    ap.add_argument("--out", default="final.html")
    ap.add_argument("--include-chain", default=None,
                    help="Optional chain.json path; if given, adds a value-chain page")
    args = ap.parse_args()

    cls = json.load(open(args.classified, encoding="utf-8"))
    sub = json.load(open(args.subgroups, encoding="utf-8"))
    copy = json.load(open(args.copy, encoding="utf-8"))
    bg = Path(args.bg).read_text(encoding="utf-8").strip()

    buckets = list(sub.keys())
    pal = palette_for(buckets)

    # Build pages
    pages = [gen_page1(copy, pal)]
    total_pages = 2 + (1 if args.include_chain else 0)
    if args.include_chain:
        chain = json.load(open(args.include_chain, encoding="utf-8"))
        pages.append(gen_chain_page(chain, pal, copy, f"02 / {total_pages:02d}"))
        atlas_label = f"03 / {total_pages:02d}"
    else:
        atlas_label = f"02 / {total_pages:02d}"
    pages.append(gen_atlas_page(cls, sub, copy, pal, atlas_label))

    css = gen_css(bg, pal)
    body = "\n\n".join(pages)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"/>
<title>{copy.get('html_title','场景全景图')}</title>
<style>
{css}
</style>
</head>
<body>
<div class="deck">
<div class="stageWrap" id="stageWrap">

{body}

</div>
</div>
<script>
{JS}
</script>
</body>
</html>"""

    Path(args.out).write_text(html, encoding="utf-8")
    print(f"Wrote {args.out} ({len(html):,} bytes, {len(pages)} pages, {len(cls)} chips)")


if __name__ == "__main__":
    main()

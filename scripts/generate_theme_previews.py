#!/usr/bin/env python3
"""Build isolated, navigable theme drafts without changing the book's theme.

Reference layout measurements: https://phys-sim-book.github.io/css/{general,chrome,variables}.css
Run after build_book.py. Serve the printed directory locally on port 8770.
"""
from pathlib import Path
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / 'outputs' / 'why-simulation-theme-drafts'
COLORS = {
    'forest': ('森林绿', '#21613e', '#eaf3ed', '#bfd4c7', '#17472d'),
    'teal': ('青绿', '#08786d', '#e8f4f1', '#b8d9d2', '#05564e'),
    'sage': ('鼠尾草绿', '#526f48', '#eef3ea', '#cedac6', '#3b5134'),
    'olive': ('橄榄绿', '#626923', '#f1f3e6', '#d6dbb7', '#474d18'),
}

REFERENCE = '''
/* Reference-inspired mdBook layout; preview only. */
:root{--sidebar-width:300px;--ink:#000;--muted:#666;--line:#eee}
body{color:#000}
.sidebar{background:#fafafa;border:0;padding:16px 10px 28px;font-size:14px}
.book-name,.book-version{display:none}
.chapter-list>li{margin-bottom:10px}
.chapter-list a,.chapter-list .chapter-group-title,.chapter-list .chapter-subgroup-title{margin-left:0;padding:3px 0;border:0;line-height:1.5;color:#000;font-size:14px}
.chapter-list .chapter-link{font-weight:400}
.chapter-list .chapter-children .chapter-link{color:#000}
.chapter-list .nav-number{font-weight:700}
.chapter-children{border:0;padding-left:20px;margin-top:4px}
.chapter-subpages{padding-left:12px}
.chapter-subgroup{margin-bottom:8px}
.chapter-list a[aria-current]{background:none;border:0;color:var(--gold)}
.chapter-list a:hover{color:var(--gold);background:none}
.toolbar{height:50px;border:0;padding:0 15px}
.toolbar-title{font-size:24px;font-weight:300;color:#888}
main{max-width:800px;padding:28px 25px 50px}
article{line-height:1.45}
article :is(p,li,td,th,dt,dd,figcaption){line-height:1.45!important}
article h1{font-size:32px!important;font-weight:700;margin-bottom:22px}
article h2{font-size:24px!important;font-weight:700;margin-bottom:18px}
article h3{font-size:18.72px!important;font-weight:700}
article h4{font-size:16px!important;font-weight:700}
article section,article .overview-section{border:0;margin-top:48px;padding-top:0}
article p{margin-bottom:16px}
article a,.chapter-pagination a{color:var(--gold);text-decoration:none}
article a:hover,.chapter-pagination a:hover{text-decoration:underline}
.chapter-number,.section-number{color:inherit;font-weight:700}
article .coauthor-list li+li{margin-top:0}
.citation-block{border:0;background:#f6f7f7}
.citation-actions{border:0;background:transparent}
article #references h2{font-size:18px!important}
@media(max-width:800px){:root{--sidebar-width:270px}.sidebar{padding-top:16px}.toolbar-title{font-size:20px}main{padding:24px 20px 40px}}
'''


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    assets = OUT / 'assets'
    if not assets.exists():
        assets.symlink_to(ROOT / 'docs' / 'assets', target_is_directory=True)
    base = (ROOT / 'docs' / 'assets' / 'book.css').read_text()
    config = json.loads((ROOT / 'book' / 'book.json').read_text())
    pages = [c['output'] for c in config['chapters']]
    for family in ('reference', 'current'):
        for key, (_, accent, soft, border, hover) in COLORS.items():
            directory = OUT / f'{family}-{key}'
            directory.mkdir(exist_ok=True)
            # Only UI accents change. Cabinet geometry, semantic part colors,
            # media, script behavior, and DOM structure remain intact.
            css = base.replace("url('fonts/", "url('../assets/fonts/")
            for old, new in {'#9a7422':accent, '#f0e7d4':soft,
                             '#805f19':hover, '#fbf8f0':soft,
                             '#d9cba9':border, '#f5f5ee':soft,
                             '#f6f3ec':soft, '#d7d1c5':border,
                             '#faf8f2':soft, '#21613e':accent, '#eaf3ed':soft,
                             '#17472d':hover, '#bfd4c7':border}.items():
                css = css.replace(old, new)
            if family == 'reference':
                css += REFERENCE
            (directory / 'theme.css').write_text(css)
            for filename in pages:
                html = (ROOT / 'docs' / filename).read_text()
                html = re.sub(r'href="assets/book.css[^\"]*"', 'href="theme.css"', html)
                html = re.sub(r'((?:src|href|poster|data-src)=")assets/', r'\1../assets/', html)
                (directory / filename).write_text(html)
            for filename in ('search-index.json', 'citation.bib'):
                shutil.copy2(ROOT / 'docs' / filename, directory / filename)
    palette = [{'id':k,'label':v[0],'color':v[1],'soft':v[2]} for k,v in COLORS.items()]
    (OUT / 'index.html').write_text(GALLERY.replace('__PALETTE__', json.dumps(palette, ensure_ascii=False)))
    print(f'Created 8 theme drafts, each with {len(pages)} working chapters: {OUT}')


GALLERY = '''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Why Simulation? · 绿色主题预览</title>
<style>
@font-face{font-family:Open Sans;src:url(assets/fonts/open-sans-regular.woff2)}
*{box-sizing:border-box}body{margin:0;background:#fff;color:#202623;font:14px/1.45 'Open Sans',sans-serif}
header{padding:18px 24px 16px;border-bottom:1px solid #dfe5e1;background:#fafcfb}
.top{display:flex;align-items:baseline;gap:20px;flex-wrap:wrap}h1{font-size:19px;margin:0}p{margin:5px 0 12px;color:#647068}
.controls{display:flex;align-items:center;gap:18px;flex-wrap:wrap}.group{display:flex;gap:6px;align-items:center}
button,select,a{font:inherit}button,select{border:1px solid #d7ded9;background:white;border-radius:6px;padding:7px 11px;color:#273b30;cursor:pointer}
button[aria-pressed=true]{background:#e9efeb;border-color:#58705f;box-shadow:inset 0 0 0 1px #58705f}
.swatch{width:14px;height:14px;border-radius:50%;display:inline-block;margin-right:6px;vertical-align:-2px;background:var(--swatch)}
#open{color:#21613e;text-underline-offset:3px;margin-left:auto}#status{font-size:12px;color:#69736d;margin-top:10px}
iframe{border:0;width:100%;height:calc(100dvh - 184px);min-height:450px;display:block;background:#fff}
details{margin:0 24px 12px}summary{cursor:pointer;color:#506358}#links{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}#links div{display:flex;flex-wrap:wrap;gap:12px}#links a{color:#21613e}
@media(max-width:700px){header{padding:14px}.controls{gap:10px}.group{flex-wrap:wrap}#open{margin-left:0}iframe{height:70dvh}#links{grid-template-columns:1fr}}
</style>
<header>
<div class="top"><h1>Why Simulation? · 8 个绿色主题草稿</h1><span>仅用于比较，尚未应用或发布</span></div>
<p id="description"></p>
<div class="controls">
<div class="group" aria-label="排版风格"><button data-family="reference">A · 参考书排版</button><button data-family="current">B · 保留现有排版</button></div>
<div class="group" id="colors" aria-label="绿色选择"></div>
<label>示例 <select id="page"><option value="overview.html">首页与作者</option><option value="simulation-platforms.html#software-map">方框与流程图</option><option value="robot-interaction.html#chapter-start">正文与交互</option></select></label>
<a id="open" target="_blank">单独打开此版本 ↗</a>
</div><div id="status" aria-live="polite"></div>
</header>
<iframe id="preview" title="主题示例页面"></iframe>
<details><summary>全部 8 个版本的独立入口</summary><div id="links"></div></details>
<script>
const palettes=__PALETTE__;
const query=new URLSearchParams(location.search);
let family=['reference','current'].includes(query.get('style'))?query.get('style'):'reference';
let color=palettes.some(p=>p.id===query.get('color'))?query.get('color'):'forest';
const page=document.querySelector('#page');
for(const p of palettes){let b=document.createElement('button');b.dataset.color=p.id;b.style.setProperty('--swatch',p.color);b.innerHTML='<i class="swatch"></i>'+p.label;b.onclick=()=>{color=p.id;update()};document.querySelector('#colors').append(b)}
document.querySelectorAll('[data-family]').forEach(b=>b.onclick=()=>{family=b.dataset.family;update()});
page.onchange=update;
function update(){
 const palette=palettes.find(p=>p.id===color),url=family+'-'+color+'/'+page.value;
 document.querySelector('#preview').src=url;
 document.querySelector('#open').href=url;
 document.querySelectorAll('[data-family]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.family===family));
 document.querySelectorAll('[data-color]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.color===color));
 document.querySelector('#description').textContent=family==='reference'?'A：参照 Physics-Based Simulation 的标题层级、浅灰侧栏和链接样式，将蓝色强调色替换为绿色。':'B：保留当前字号、间距、方框、下划线链接和点击方式，仅替换黄色 UI 强调色。';
 document.querySelector('#status').textContent=(family==='reference'?'A · 参考书排版':'B · 当前排版')+' / '+palette.label+' '+palette.color+' · 可在页面内点击目录、链接和控件。';
 history.replaceState(null,'','?style='+family+'&color='+color);
}
for(const f of ['reference','current']){const row=document.createElement('div');for(const p of palettes){const a=document.createElement('a');a.href=f+'-'+p.id+'/overview.html';a.target='_blank';a.textContent=(f==='reference'?'A':'B')+' · '+p.label;row.append(a)}document.querySelector('#links').append(row)}
update();
</script></html>'''

if __name__ == '__main__':
    build()

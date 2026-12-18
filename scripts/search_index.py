"""Generate the public text index without account details or post links."""
import json
from pathlib import Path
from html import escape

root = Path(__file__).resolve().parents[1]
base = 'https://platforms.psyverse.fun/'
src = (root/'index.html').read_text()
rows = json.JSONDecoder().raw_decode(src.split('const platforms = ')[1])[0]
assert len({p['id'] for p in rows}) == len(rows)
groups = {}
for row in reversed(rows):
    groups.setdefault(row['category'], []).append(row)
intro = f'共 {len(rows)} 个平台与社区，按类别和语言标签整理。编目储备仅供选站参考，注册、投稿和授权条件请以各平台规则为准。'
page = ['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>创作者平台分类索引｜Psyverse Platforms</title>
<link rel="canonical" href="https://platforms.psyverse.fun/directory.html">
<style>
body{max-width:72rem;margin:auto;padding:1.4rem;font:1rem/1.65 system-ui;color:#17233b}
a{color:#1d4ed8;text-underline-offset:.2em}nav{display:flex;gap:.6rem 1rem;flex-wrap:wrap}
h1{font-size:clamp(1.5rem,4vw,2.3rem)}h2{border-bottom:1px solid #cad5e2;padding-top:.8rem}
ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:.9rem}
li{overflow-wrap:anywhere}small{display:block;color:#475569}
</style></head><body><main><a href="/">← Psyverse Platforms · 搜索与筛选</a><h1>创作者平台分类索引</h1>''',f'<p>{intro}</p><nav id="categories">']
md = ['# Psyverse Platforms', '', '> '+intro,'', '## 目录', f'- [平台搜索与筛选]({base})', f'- [分类索引]({base}directory.html)',f'- [完整文本目录]({base}llms-full.txt)', '', '## 分类']
full = md[:3]
for i,(name,items) in enumerate(groups.items()):
    label = f'{name} ({len(items)})'
    page.append(f'<a href="#group-{i}">{escape(label)}</a>')
    md.append(f'- [{label}]({base}directory.html#group-{i})')
page.append('</nav>')
for i,(name,items) in enumerate(groups.items()):
    page.append(f'<h2 id="group-{i}">{escape(name)}</h2><ul>')
    full.extend(['','## '+name])
    for item in items:
        title = item['name'].split('@')[0].strip() or name
        status = {'cataloged':'编目储备','stateless':'开放或 API','active':'已验证账号'}[item['status']]
        line = f"{item['lang']} · {status}"
        detail = item['desc'] if 942 <= item['id'] <= 1030 else ''
        page.append(f'<li>{escape(title)}<small>{line}</small>{escape(detail)}</li>')
        full.append(f'- {title} | {line} {detail}'.rstrip())
    page.append('</ul><a href="#categories">返回分类</a>')
page.append('</main></body></html>')
for filename,lines in [('directory.html',page),('llms.txt',md),('llms-full.txt',full)]:
    (root/filename).write_text('\n'.join(lines)+'\n')
(root/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+base+'sitemap.xml\n')
(root/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{base}{path}</loc></url>\n' for path in ('','directory.html'))+'</urlset>\n')

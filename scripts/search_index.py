"""Build public indexes from the directory. Use --check to detect stale output."""
import argparse
import json
import re
from collections import Counter
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = 'https://platforms.psyverse.fun/'
src = (root / 'index.html').read_text()


def data(name):
    return json.JSONDecoder().raw_decode(src.split(f'const {name} = ', 1)[1])[0]


if any(item.get('account') for item in data('devResources')):
    raise ValueError('Remove private account fields before publishing.')
rows = data('platforms')
assert len({p['id'] for p in rows}) == len(rows)
labels = {'live': '实发已核验', 'history': '历史文章可读', 'support': '辅助工具回读', 'utility': '工具未核实正文', 'mirror': '合并或镜像', 'review': '待复核', 'expired': '旧回执超期', 'cataloged': '储备资源'}
counts = Counter(row['status'] for row in rows)
assert set(counts) <= set(labels)
candidates = [row for row in rows if row.get('authorCandidate')]
assert all(row['status'] == 'cataloged' for row in candidates)
checked = re.search(r'核验时间：(\d{4}-\d\d-\d\d \d\d:\d\d)', src)[1]

# Preserve existing fragment identifiers across imports that reorder categories.
categories = [
    '开源协同 Etherpad', '欧洲协作节点', '独立博客与出版', '加密临时存储',
    '极客代码与分发', '文化与文献', '音乐与声音', '播客制作与发行', '游戏与互动',
    '三维资产', '图库与设计', '影像素材', '故事与创作者社区', '创客与设计',
    '影视与短片', '插画与漫画', '去中心化与抗审查', '顶级开发者生态', '东亚本土高流量',
    '欧洲与西语社区', '全球社交与论坛', 'AI与产品首发', '认知科学与前沿研究',
    '云原生与边缘计算', '代码与版本托管', '开发工具与通讯', '开源协同', '开源协同与自治网络',
]
groups = {}
for row in reversed(rows):
    groups.setdefault(row['category'], []).append(row)
anchors = {name: f'group-{i}' if name in categories else f'category-{min(p["id"] for p in groups[name])}'
           for i, name in enumerate(categories + sorted(groups.keys() - set(categories))) if name in groups}
intro = f"截至 {checked}，目录共 {len(rows):,} 条，分为 {len(groups)} 类。其中 {counts['live']} 条有新发布回执，且未登录时读到的正文与发布内容一致。"
method = '按发布渠道计数。不同站点托管的协作工具可分别核验，同一入口的镜像不重复计数。实发是累计记录，投稿权限和链接有效期可能变化。'
stats = '，'.join(f'{label} {counts[key]} 条' for key, label in labels.items()) + '。'
stats += f'储备中含 {len(candidates)} 个作者入口候选，尚未通过实发验证。'


def metadata(path, title, description, kind, **extra):
    url = base + path
    schema = {
        '@context': 'https://schema.org', '@type': kind, '@id': url + '#page',
        'url': url, 'name': title, 'description': description, 'inLanguage': 'zh-CN',
        'isPartOf': {'@type': 'WebSite', '@id': base + '#website', 'name': 'Psyverse Platforms', 'url': base},
        'publisher': {'@type': 'Organization', '@id': 'https://psyverse.fun/#organization',
                      'name': 'Psyverse', 'url': 'https://psyverse.fun/'},
        'image': base + 'og.png', **extra,
    }
    ld = json.dumps(schema, ensure_ascii=False).replace('<', r'\u003c')
    return f"""<title>{escape(title)}</title>
<link rel="canonical" href="{url}">
<meta name="description" content="{escape(description)}">
<meta property="og:type" content="{'article' if kind == 'Article' else 'website'}">
<meta property="og:locale" content="zh_CN">
<meta property="og:site_name" content="Psyverse Platforms">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{base}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Psyverse Platforms 全球内容分发平台目录">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(description)}">
<meta name="twitter:image" content="{base}og.png">
<meta name="twitter:image:alt" content="Psyverse Platforms 全球内容分发平台目录">
<script type="application/ld+json">{ld}</script>"""


items = [{'@type': 'ListItem', 'position': i, 'name': name,
          'url': base + 'directory.html#' + anchors[name]} for i, name in enumerate(groups, 1)]
head = metadata('directory.html', '创作者平台分类索引｜Psyverse Platforms',
                '按内容形式、语言和核验状态查看创作者发布渠道。' + intro,
                'CollectionPage', mainEntity={'@type': 'ItemList', 'name': '平台分类',
                                              'numberOfItems': len(items), 'itemListElement': items})
page = ['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">''', head, '''
<link rel="alternate" type="text/plain" title="平台文本索引" href="/llms-full.txt">
<style>
body{max-width:72rem;margin:auto;padding:1.4rem;font:1rem/1.65 system-ui;color:#17233b}
a{color:#1d4ed8;text-underline-offset:.2em}nav{display:flex;gap:.6rem 1rem;flex-wrap:wrap}
h1{font-size:clamp(1.5rem,4vw,2.3rem)}h2{border-bottom:1px solid #cad5e2;padding-top:.8rem}
ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:.9rem}
li{overflow-wrap:anywhere}small{display:block;color:#475569}
li:target{background:#fef3c7;outline:.3rem solid #fef3c7}li,h2{scroll-margin-top:2rem}
#coverage{background:#f0f6ff;padding:1rem 1.2rem;border-left:3px solid #2563eb}
#coverage p{margin:.5rem 0}#coverage h2{margin:0;border:0;padding:0;font-size:1.15rem}
</style></head><body><main><a href="/">← Psyverse Platforms · 搜索与筛选</a> · <a href="/verification.html">核验标准与回执</a>
<h1>创作者平台分类索引</h1>
<p>选择与你的作品相符的类别，再看每条记录下方的语言和核验状态。想找有发布记录的渠道，可在首页筛选“实发已核验”。</p>
<section id="coverage"><h2>有多少渠道完成了实发核验？</h2>''',
        f'<p>{intro}</p><p>{method}</p><small>{stats}</small></section>',
        '<h2 id="categories">按类别查找</h2><nav aria-label="平台分类">']
md = ['# Psyverse Platforms', '', '> 全球内容分发平台与创作者社区目录。' + intro, '', method, '', stats,
      '', '## 查询与核验', f'- [核验标准与历史回执]({base}verification.html)',
      f'- [平台搜索与筛选]({base})', f'- [分类索引与统计]({base}directory.html#coverage)',
      f'- [完整文本目录]({base}llms-full.txt)', '', '## 分类']
full = md[:11]
for name, entries in groups.items():
    label = f'{name} ({len(entries)})'
    page.append(f'<a href="#{anchors[name]}">{escape(label)}</a>')
    md.append(f'- [{label}]({base}directory.html#{anchors[name]})')
page.append('</nav>')
for name, entries in groups.items():
    n_live = sum(item['status'] == 'live' for item in entries)
    summary = f'共 {len(entries)} 条，实发已核验 {n_live} 条'
    page.append(f'<h2 id="{anchors[name]}">{escape(name)}</h2><p>{summary}</p><ul>')
    full.extend(['', '## ' + name, '', summary, ''])
    for item in entries:
        title = item['name'].split('@')[0].strip() or name
        status = '储备资源 · 作者入口候选' if item.get('authorCandidate') else labels[item['status']]
        line = f"{item['lang']} · {status}"
        detail = item['desc'] if isinstance(item['id'], int) and 942 <= item['id'] <= 1030 else ''
        display = escape(title)
        if item['status'] in ('live', 'history') and item['url'].startswith('https://'):
            display = f'<a href="{escape(item["url"])}" rel="noopener noreferrer">{display}</a>'
        anchor = f"entry-{item['id']}"
        page.append(f'<li id="{anchor}">{display}<small>{escape(line)}</small>{escape(detail)}</li>')
        text = title.replace('[', r'\[').replace(']', r'\]')
        full.append(f'- [{text}]({base}directory.html#{anchor}) | {line} {detail}'.rstrip())
    page.append('</ul><a href="#categories">返回分类</a>')
page.append('</main></body></html>')

verify = (root / 'verification.html').read_text()
header = metadata('verification.html', '如何核验一个发文渠道｜Psyverse Platforms',
                  '如何确认读者能看到新发布的内容？用发布回执和未登录时读到的正文交叉核验，附 66 条历史回执及目录计数方法。',
                  'Article', headline='如何核验一个发文渠道')
verify = re.sub(r'<title>.*?(?=<style>)', lambda _: header + '\n', verify, count=1, flags=re.S)
outputs = {'directory.html': '\n'.join(page) + '\n', 'verification.html': verify,
           'llms.txt': '\n'.join(md) + '\n', 'llms-full.txt': '\n'.join(full) + '\n',
           'robots.txt': 'User-agent: *\nAllow: /\nSitemap: ' + base + 'sitemap.xml\n',
           'sitemap.xml': '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
           ''.join(f'<url><loc>{base}{path}</loc></url>\n' for path in ('', 'directory.html', 'verification.html')) + '</urlset>\n'}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
check = parser.parse_args().check
for filename, content in {'index.html': src, **outputs}.items():
    if re.search(r'(?<![0-9a-fA-F])1[3-9]\d{9}(?![0-9a-fA-F])', content):
        raise ValueError(f'Possible private phone number in {filename}')
    if check:
        if (root / filename).read_text() != content:
            raise SystemExit('Stale index: ' + filename)
    elif filename != 'index.html':
        (root / filename).write_text(content)

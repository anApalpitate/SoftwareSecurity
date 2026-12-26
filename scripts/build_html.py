"""把分章 Markdown、SVG 和本地阅读器打包成一份离线 HTML。"""
from base64 import b64encode
import json
from pathlib import Path
import re

from markdown_it import MarkdownIt
from build_markdown import BOOK, PDF, REVIEW, ROOT, blocks, folded, load, require, web_routes

TEMPLATES = Path(__file__).parent / 'reader'
OUT = ROOT / 'index.html'
md = MarkdownIt('commonmark', {'html': False}).enable('table')


def render(source):
    html = md.render(source).strip().replace('href="../source/', 'href="source/')
    html = html.replace('<table>', '<div class="tableScroll" tabindex="0"><table>').replace(
        '</table>', '</table></div>')
    return re.sub(r'<a href="(?!#)', '<a target="_blank" rel="noopener noreferrer" href="', html)


def with_source(text):
    body, sep, ref = text.rpartition('\n\n> 教材 § ')
    require(sep and ref, '缺少教材出处')
    if '](' not in ref:
        ref = re.sub(r'(?<=书页 ).*', lambda m: re.sub(
            r'\d+(?:–\d+)?', lambda num:
            f'[{num[0]}](../source/{BOOK}#page={int(num[0].split("–")[0])+12})', m[0]), ref)
    return render(body), render('教材 § ' + ref)


def diagram(section):
    match = re.search(r'<!-- map: (\w+) -->.*?<summary>(.*?)</summary>.*?'
                      r'\[放大图解\]\(maps/(\w+)\.svg\)　([^\n]+)', section, re.S)
    if match:
        key, title, src, hint = match.groups()
        require(src == key, f'图解标记不一致 {key}')
        return dict(key=key, title=title, hint=hint)
    require('<!-- map:' not in section, '图解缺少标题或说明')
    return None


def chapter(n, c):
    raw = (REVIEW / f'{c.key}.md').read_text(encoding='utf-8')
    header, sections = blocks(raw, 'knowledge')
    intro = re.search(r'^\*\*.+?\*\*　(.+)$', header, re.M)[1]
    topics = []
    for t, (key, section) in zip(c.topics, sections, strict=True):
        require(key == t.key, f'知识点标记不一致 {key}')
        explain, ref = with_source(t.explain)
        rows = []
        for q in t.questions:
            answer, source = with_source(q.answer)
            num, name = q.heading.split('　', 1)
            rows.append(dict(id=q.key, num=num, name=name.rstrip(' ⭐🔥📌'),
                             years=[e[:4] for e in q.exams], extra=q.extra,
                             prompt=render(q.prompt), answer=answer, ref=source,
                             analysis=render(q.analysis)))
        number, name = t.title.split('　', 1)
        topics.append(dict(id=key, num=number, name=name, core=render(t.core),
                           explain=explain, ref=ref, map=diagram(section), questions=rows))
    return dict(id=c.key, n=n, name=c.title.split('　', 1)[1], intro=render(intro),
                map=diagram(header), topics=topics, contrast=render(c.contrast),
                recap=render(c.recap), notes=render(folded(raw, '教材与选题说明')))


def build_html():
    source = load()
    chapters = [chapter(n,c) for n,c in source.items()]
    images = {p.stem: 'data:image/svg+xml;base64,' + b64encode(p.read_bytes()).decode('ascii')
              for p in sorted((REVIEW / 'maps').glob('*.svg'))}
    expected = {'overview', *(c['map']['key'] for c in chapters),
                *(t['map']['key'] for c in chapters for t in c['topics'] if t['map'])}
    require(set(images) == expected, '图解缺失或未引用')
    data = json.dumps(dict(chapters=chapters, images=images, routes=web_routes(source)), ensure_ascii=False,
                      separators=(',', ':')).replace('<', r'\u003c')
    template = (TEMPLATES/'template.html').read_text(encoding='utf-8')
    parts = {key: (TEMPLATES/name).read_text(encoding='utf-8') for key, name in
             [('STYLE','style.css'), ('SCRIPT','reader.js'), ('ART','chapter.svg')]}
    parts.update(DATA=data, BOOK='source/'+BOOK, PDF='output/pdf/'+PDF)
    return re.sub(r'{{(\w+)}}', lambda m: parts[m[1]], template)


if __name__ == '__main__':
    html = build_html()
    if not OUT.exists() or OUT.read_text(encoding='utf-8') != html:
        OUT.write_text(html, encoding='utf-8', newline='\n')
    print(f'{OUT.name} · {len(html.encode("utf-8")) // 1024} KiB')

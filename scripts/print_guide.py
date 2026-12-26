"""根据分章 Markdown 导出可打印讲义。需要 markdown-it-py、PyMuPDF 和 Chrome 或 Edge。"""
from html import escape
import os
from pathlib import Path
import re
from shutil import which
import subprocess
from tempfile import TemporaryDirectory

import fitz
from markdown_it import MarkdownIt
from build_markdown import ROOT, DAYS, PDF, load, require

OUT = ROOT / 'output/pdf' / PDF
# 较长的对照表或题组另起一页，题干和答案保持在同一页。
PAGE_BREAKS = {'ch01-q6', 'ch02-q4', 'ch05-q10', 'ch06-q2', 'ch06-q7',
               'ch06-q14', 'ch07-q3', 'ch07-q12', 'ch08-q8', 'ch12-q2'}
MD = MarkdownIt('commonmark', {'html': False}).enable('table')
CSS = """
@page {size:A4; margin:0}
* {box-sizing:border-box; -webkit-print-color-adjust:exact}
body {margin:0; color:#19334a; font-family:'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif}
article {height:296mm; padding:13mm 16mm 11mm; display:flex; flex-direction:column}
article + article {break-before:page}
header,footer {font-size:9pt; color:#456575; display:flex; justify-content:space-between}
header {padding-bottom:2.5mm; border-bottom:1.5pt solid #146b65}
footer {padding-top:2mm; border-top:.7pt solid #a4c2c3; margin-top:3mm}
main {flex:1; min-height:0; line-height:1.55; font-size:11.5pt}
h1 {font-size:19pt; line-height:1.3; margin:3mm 0 4mm}
h2 {font-size:1.12em; color:#0d655f; margin:.85em 0 .35em; border-top:1px solid #bbd4d3; padding-top:.6em}
p,ul,ol {margin:.32em 0}
ul,ol {padding-left:1.5em}
strong {color:#153d50}
small {float:right; font-size:.76em; color:#805317}
a {color:#096962; text-decoration:none}
blockquote {margin:.32em 0; font-size:.9em; color:#476875; border-left:2pt solid #b4d5cd; padding-left:.7em}
aside {background:#e7f4f1; padding:.36em .8em; margin:.45em 0; color:#144f4d}
aside p {margin:.16em 0}
.hint {background:#f4f6f9; color:#355571; font-size:.93em}
.prompt {font-weight:600; margin-bottom:.6em}
table {width:100%; border-collapse:collapse; font-size:.93em; margin:.45em 0; line-height:1.44}
td,th {padding:.26em .5em; text-align:left; vertical-align:top; border-bottom:.5pt solid #d9e7e5}
th {background:#deefec; color:#145952}
tr:nth-child(odd) td {background:#f4f8f8}
td:first-child {min-width:6.5em; color:#21505c}
td:has(code) {width:53%}
code {font:.94em Consolas,monospace; overflow-wrap:anywhere; color:#124c58}
.contents h2 {margin-top:1.15em}
.contents p {margin:.6em 0}
.contents span {float:right; font-size:.91em; color:#456575}
.contents a {font-weight:600}
"""

def browser():
    if os.environ.get('CHROME'):
        return os.environ['CHROME']
    paths = [Path(os.environ[root]) / app
             for root in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA') if root in os.environ
             for app in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe')]
    paths.append(Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'))
    for path in paths:
        if path.is_file():
            return str(path)
    for name in ('google-chrome', 'chromium', 'microsoft-edge'):
        if which(name):
            return which(name)
    raise RuntimeError('请用 CHROME 环境变量指定浏览器可执行文件')


def render(s):
    # PDF 独立阅读，保留公开资料链接和书页数字，不写入机器路径。
    s = re.sub(r'\[([^\]\n]+)\]\((?:\.\./source/|#ch)[^)]+\)', r'\1', s)
    return MD.render(s)


def question(q):
    title = q.heading.rstrip(' ⭐🔥📌')
    tag = ' · '.join(s.replace('Fall', ' 秋') for s in q.exams) or ('补充' if q.extra else '')
    # 本题下方直接给出填好的同一张表。
    prompt = q.prompt.split('\n\n|', 1)[0] if q.key == 'ch08-q8' else q.prompt
    html = (f'<section id="{q.key}"><h2><small>{tag}</small>{escape(title)}</h2>'
            f'<div class="prompt">{render(prompt)}</div>{render(q.answer)}')
    if q.analysis:
        html += f'<aside class="hint">{render("**答题分析**　" + q.analysis)}</aside>'
    return html + '</section>'


def pages():
    chapters = load()
    output = []
    toc = ['<aside>45 个知识点　 /　90 道习题　 /　17 道往年回忆题　 /　5 道补充练习</aside>',
           '<p>先读浅绿色的核心知识，再遮住参考答案口述。题旁年份表示往年回忆，重复题只计一次。点击章名跳转，点击页眉返回目录。</p>']
    for day, name, ns in DAYS:
        count = sum(len(chapters[n].questions) for n in ns)
        toc.append(f'<h2>{day}　{name}　·　{count} 题</h2>')
        for n in ns:
            c = chapters[n]
            first = len(output) + 2
            for t in c.topics:
                body = f'<aside>{render(t.core)}</aside>' + render(t.explain)
                for q in t.questions:
                    if q.key in PAGE_BREAKS:
                        output.append((c.title, t.title, body))
                        body = ''
                    body += question(q)
                output.append((c.title, t.title + ('　·　续' if body.startswith('<section') else ''), body))
            toc.append(f'<p><span>{len(c.questions)} 题　　{first:02} – {len(output)+1:02} 页</span>'
                       f'<a href="#p{first}">{escape(c.title)}</a></p>')
    toc.append(f'<h2><a href="#p{len(output)+2}">考前冲刺　·　易混辨析与必背清单</a></h2>')
    for part, group in enumerate((list(chapters.values())[:5], list(chapters.values())[5:]), 1):
        body = ''.join(f'<h2>{c.title}</h2>{render(c.contrast)}<aside>{render(c.recap)}</aside>' for c in group)
        output.append(('考前冲刺', f'易混辨析与必背清单　{part} / 2', body))
    return [('三天复习目录','软件安全技术 · 期末复习讲义', ''.join(toc)), *output]


def build(items):
    html = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
            f'<title>软件安全技术 · 期末复习讲义</title><style>{CSS}</style><body>']
    for i, (label, title, body) in enumerate(items, 1):
        html.append(f'''<article id="p{i}" class="{"contents" if i == 1 else ""}">
        <header><a href="#p1">软件安全技术　 /　复习目录</a><span>{escape(label)}</span></header>
        <h1>{escape(title)}</h1><main>{body}</main>
        <footer><span>题号沿用教材　 /　教材 PDF 页码为书页加 12</span><span>{i:02}　/　{len(items):02}</span></footer></article>''')
    html.append("""<script>
    for (const el of document.querySelectorAll('main')) {
      let size = 11.75;
      do {
        el.style.fontSize = size + 'pt';
        size -= 0.125;
      } while (el.scrollHeight > el.clientHeight && size >= 9);
      if (el.scrollHeight > el.clientHeight || el.scrollWidth > el.clientWidth)
        el.nextElementSibling.innerText = 'OVERFLOW ' + el.parentElement.id;
    }
    </script></body></html>""")
    return ''.join(html)


def main():
    items = pages()
    OUT.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=OUT.parent) as tmp:
        src, export = Path(tmp)/'guide.html', Path(tmp)/'guide.pdf'
        src.write_text(build(items), encoding='utf-8')
        subprocess.run([browser(), '--headless', '--no-first-run', '--disable-background-networking',
                        f'--user-data-dir={tmp}/profile', '--no-pdf-header-footer',
                        f'--print-to-pdf={export}', src.as_uri()], check=True, timeout=90)
        with fitz.open(export) as doc:
            errors = [p.number+1 for p in doc if 'OVERFLOW' in p.get_text()]
            require(not errors, f'页面超限，请调整分页 {errors}')
            require(len(doc) == len(items), f'意外分页，期望 {len(items)} 页，实际 {len(doc)} 页')
            for p in doc:
                require(f'{p.number+1:02}　/　{len(doc):02}' in p.get_text(), f'页脚错误 {p.number+1}')
                for link in p.get_links():
                    if 'uri' in link:
                        require(link['uri'].startswith('https://'), '打印讲义包含本地链接')
        export.replace(OUT)
    print(f'{OUT.name}　{len(items)} 页')


if __name__ == '__main__':
    main()

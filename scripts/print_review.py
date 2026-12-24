"""将各章 Markdown 概念题排成每章一页的 A4 自测卷。"""
from html import escape
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
OUTPUT = ROOT / 'output/pdf/软件安全技术-期末概念题.pdf'
CSS = """
@page { size: A4; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; font: 11.5pt/1.58 'PingFang SC', sans-serif; color: #172b3c }
article { height: 296mm; padding: 16mm 18mm 13mm; display: flex; flex-direction: column }
article + article { break-before: page }
header, footer { display: flex; justify-content: space-between; color: #38606b;
  font-size: 10pt; font-weight: 500; align-items: baseline }
header { padding-bottom: 2.8mm; border-bottom: 1.7pt solid #176966 }
h1 { margin: 4mm 0 0; font-size: 23pt; letter-spacing: .4pt }
aside { color: #536978; font-size: 10pt; margin: 1mm 0 2mm }
h2 { color: #076961; font-size: 12pt; margin: 5mm 0 1mm }
small { font: 10pt Arial; margin-left: 3mm; color: #577577 }
section { flex: 1; display: flex; flex-direction: column }
p { margin: 0; padding: 2mm 0; display: grid; grid-template-columns: 7mm 8mm 1fr;
    border-bottom: .5pt solid #d4dfe1; flex: 1; align-content: start }
i { border: .85pt solid #67898b; width: 3.4mm; height: 3.4mm; margin-top: 1.45mm }
b { font: bold 10pt/1.83 Arial; color: #215e63; padding-top: .1mm }
footer { margin-top: 6mm; font-size: 9.5pt }
.dense { font-size: 10.75pt; line-height: 1.46 }
.dense h2 { margin: 3.4mm 0 .6mm; font-size: 11.5pt }
.dense p { padding: 1.25mm 0 }
.dense b { line-height: 1.57 }
.dense i { margin-top: 1mm }
.sparse p { padding-top: 4mm }
"""


def chapter(path, page, total):
    lines = path.read_text(encoding='utf-8').splitlines()
    title = escape(lines[0].removeprefix('# '))
    source = escape(lines[2].split(' · PDF')[0])
    questions = []
    count = 0
    for line in lines[3:]:
        if line == '---':
            break
        if line.startswith('## '):
            heading, ref = escape(line[3:]).split('｜')
            questions.append(f'<h2>{heading}<small>§ {ref}</small></h2>')
        elif line.strip():
            match = re.fullmatch(r'- \[[ xX]\] \*\*(\d+)\.\*\* (.+)', line)
            count += 1
            if not match or int(match[1]) != count:
                raise ValueError(f'{path.name} 题号或格式错误 {line}')
            # Markdown 题后的查阅链接不印在空白卷上。
            question = match[2].partition('　[知识点](')[0]
            questions.append(f'<p><i></i><b>{count:02}</b><span>{escape(question)}</span></p>')
    if f'第 1–{count} 题' not in source:
        raise ValueError(f'{path.name} 标题与题量不符')
    layout = 'dense' if count >= 12 else 'sparse' if count <= 7 else ''
    return f"""<article class="{layout}">
    <header><span>软件安全技术　 /　期末概念题</span><span>自测日期　____ 月 ____ 日</span></header>
    <h1>{title}</h1><aside>{source}</aside>
    <section>{''.join(questions)}</section>
    <footer><span>独立答出后勾选　　已掌握 ____ / {count} 题</span>
    <span>{page:02}　/　{total:02}</span></footer></article>"""


def main():
    paths = sorted((ROOT / 'review/chapters').glob('ch*.md'))
    pages = [chapter(path, i, len(paths)) for i, path in enumerate(paths, 1)]
    html = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>软件安全技术 · 期末概念题</title><style>{CSS}</style><body>{"".join(pages)}</body></html>'
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        src = Path(tmp) / 'review.html'
        src.write_text(html, encoding='utf-8')
        subprocess.run([CHROME, '--headless', '--no-first-run', '--disable-background-networking',
                        f'--user-data-dir={tmp}/profile', '--no-pdf-header-footer',
                        f'--print-to-pdf={OUTPUT}', src.as_uri()], check=True, timeout=45)


if __name__ == '__main__':
    main()

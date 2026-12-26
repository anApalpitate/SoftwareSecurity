"""从复习计划、逐题答案和速记生成 A4 讲义。使用与自测卷相同的 Chrome。"""
from html import escape
from pathlib import Path
import re
import subprocess
from functools import lru_cache
from tempfile import TemporaryDirectory

from print_review import CHROME, ROOT

REVIEW = ROOT / "review"
OUT = ROOT / "output/pdf/软件安全技术-期末复习讲义.pdf"
CSS = """
@page { size: A4; margin:0 }
* { box-sizing:border-box; -webkit-print-color-adjust:exact }
body { margin:0; color:#1e3345; font-family:'PingFang SC','Microsoft YaHei',sans-serif }
code {font: .95em Consolas, monospace; color:#124d59; overflow-wrap:anywhere}
td:has(code) {text-align:left; width:52%}
article { height:296mm; padding:14mm 16mm 11mm; display:flex;flex-direction:column }
article + article { break-before:page }
header,footer { display:flex; align-items:center; justify-content:space-between;
font-size:9.5pt; font-weight:500; color:#37626b }
header { border-bottom:1.6pt solid #0a756c; padding-bottom:2.6mm }
footer { border-top:.6pt solid #aac8c8; padding-top:2.4mm;margin-top:4mm }
h1 { font-size:20pt; line-height:1.35; margin:3.3mm 0; color:#13374b; letter-spacing:.5pt }
main { flex:1; display:flex; flex-direction:column; justify-content:space-between; min-height:0 }
section {flex:none; padding:.47em 0; border-top:.55pt solid #d8e5e5}
section:first-child {border:0;padding-top:0}
h2 {margin:0; line-height:1.45; font-size:1.09em; color:#075f5a}
small {font-size:9pt; font-weight:400; color:#516978; float:right; margin-top:.13em}
p,aside {line-height:1.52; margin:.3em 0 0; text-align:justify; overflow-wrap:anywhere}
strong {color:#133f50; font-weight:650}
b {font-family:Arial; font-size:.98em; color:#0c746c; margin-right:.7em}
aside {background:#edf6f4; padding:.42em .72em; font-size:.92em; color:#295855}
table {border-collapse:collapse; width:100%; font-size:.95em;margin:.32em 0}
th,td { text-align:left; padding:.27em .55em; line-height:1.45;vertical-align:top}
th {background:#dceeea; color:#145c55; font-weight:600}
td {border-bottom:.5pt solid #d4e4e4}
tr:nth-child(odd) td {background:#f5f8f8}
td:first-child {font-weight:500; color:#224859; min-width:7em}
.two td:first-child {width:25%}
.three td:first-child {width:21%}
.four td:first-child {min-width:5em}
.quick .three,.quick .four {table-layout:fixed}
a {color:#09645f;text-decoration:underline;font-family:Arial,'PingFang SC','Microsoft YaHei',sans-serif}
.point {padding-left:1em;text-indent:-1em}
.plan section {padding:.9em 0}
.plan h2 {font-size:1.18em}
.plan h1 {font-size:25pt;margin:6mm 0 3mm}
.plan main>p {padding:2.5mm 4mm 3mm; background:#e7f4f1; margin:0 0 3mm}
.quick h2 {font-size:1.12em}
.quick small {display:block; float:none; margin:.17em 0 .35em}
"""


@lru_cache(maxsize=None)
def knowledge_targets():
    """速记页的知识点在讲义内指向该主题第一道题。"""
    targets = {}
    for path in (REVIEW / 'knowledge').glob('ch*.md'):
        for section in re.split(r'^## ', path.read_text(encoding='utf-8'), flags=re.M)[1:]:
            heading, body = section.split('\n', 1)
            first = re.search(r'answers/(ch\d+)\.md#(q\d+)', body)
            if first:
                targets[f'knowledge/{path.name}#{heading}'] = f'{first[1]}-{first[2]}'
    return targets


def pdf_link(match):
    """只输出讲义内可用的目标。独立阅读 PDF 时无需访问本地 Markdown。"""
    label, url = match.groups()
    if url.startswith('https://'):
        return f'<a href="{url}">{label}</a>'
    chapter = re.fullmatch(r'answers/ch(\d+)\.md', url)
    reference = re.match(r'第 (\d+) 章 (\d+)', label)
    if chapter:
        dest = f'ch{chapter[1]}-q1'
    elif reference:
        dest = f'ch{int(reference[1]):02}-q{reference[2]}'
    elif url == '考前速记.md':
        dest = 'quick'
    elif url in knowledge_targets():
        dest = knowledge_targets()[url]
    else:
        return label
    return f'<a href="#{dest}">{label}</a>'


def inline(s):
    if '`' in s:
        return ''.join(f'<code>{escape(part)}</code>' if i % 2 else inline(part)
                       for i, part in enumerate(s.split('`')))
    s = escape(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'\[(.*?)\]\((.*?)\)', pdf_link, s)


def block(s):
    if s.startswith('|'):
        rows = [[c.replace(r'\|', '|') for c in re.split(r'(?<!\\)\|', line.strip('|'))]
                for line in s.splitlines()]
        size = {2:'two', 3:'three', 4:'four'}[len(rows[0])]
        result = [f'<table class="{size}">']
        for j, row in enumerate(rows):
            if j == 1:
                continue
            tag = 'td' if j else 'th'
            result.append('<tr>'+''.join(f'<{tag}>{inline(c.strip())}</{tag}>' for c in row)+'</tr>')
        return ''.join(result)+'</table>'
    if s.startswith('> '):
        return f'<aside>{inline(s[2:])}</aside>'
    if s.startswith('- '):
        return ''.join(f'<p class="point">•　{inline(l[2:])}</p>' for l in s.splitlines())
    return f'<p>{inline(s)}</p>'


def sections(content, kind, chapter=''):
    parts = re.split(r'^## ' if kind=='plan' else r'^### ',content,flags=re.M)
    out = [block(s) for s in parts[0].strip().split('\n\n') if s]
    for part in parts[1:]:
        head,*paras = part.strip().split('\n\n')
        name,_,ref=head.partition('｜')
        name=re.sub(r'^(\d+)\. ',lambda m:f'<b>{int(m[1]):02}</b>',escape(name))
        anchor = ''
        if kind == 'answer':
            meta = re.fullmatch(r'(.+?) <a id="(q\d+)"></a>',ref)
            rel = re.search(r'\(ch(\d+)\.md#q(\d+)\)$',paras[0])
            if not meta or not rel:
                raise ValueError(f'{chapter} 缺少题号或关联链接 {head}')
            paras.pop(0)
            anchor = f' id="{chapter}-{meta[2]}"'
            ref = '§ ' + escape(meta[1]).replace(' · ','　书页 ')
            ref += f'　<a href="#ch{rel[1]}-q{rel[2]}">关联 {int(rel[1])}-{rel[2]}</a>'
        else:
            ref = inline(ref)
        note=f'<small>{ref}</small>' if ref else ''
        h = note+name if kind=='answer' else name+note
        out.append(f'<section{anchor}><h2>{h}</h2>'+''.join(block(p) for p in paras)+'</section>')
    return ''.join(out)


def build():
    plan=(REVIEW/'三天复习计划.md').read_text(encoding='utf-8').split('\n\n',1)[1]
    pages=[('plan','学习安排','三天复习计划',sections(plan,'plan'),'空白自测卷　 /　第一天 1–4 页　第二天 5–7 页　第三天 8–10 页')]
    for path in [*sorted((REVIEW/'answers').glob('ch*.md')), REVIEW/'考前速记.md']:
        quick=path.name=='考前速记.md'
        kind='quick' if quick else 'answer'
        head,*groups=re.split(r'^## ',path.read_text(encoding='utf-8'),flags=re.M)
        label='考前速记' if quick else head.splitlines()[0][2:].split(' · ')[0]
        if not quick:
            ids=[int(x) for x in re.findall(r'^### (\d+)\.',path.read_text(encoding='utf-8'),re.M)]
            original=(REVIEW/'chapters'/path.name).read_text(encoding='utf-8')
            if ids!=[int(x) for x in re.findall(r'^- \[[ xX]\] \*\*(\d+)\.',original,re.M)]:
                raise ValueError(f'{path} 的题号与题单不一致')
        for i,g in enumerate(groups,1):
            title,body=g.strip().split('\n',1)
            footer='用题号回到原题。先回忆，再展开答案。' if quick else '题号沿用章末习题　 /　教材 PDF 页码 = 书页 + 12'
            pages.append((kind,label+f'　 {i} / {len(groups)}',title,sections(body,kind,path.stem),footer))
    html=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>软件安全技术 · 期末复习讲义</title>',f'<style>{CSS}</style><body>']
    for n,(kind,label,h,body,foot) in enumerate(pages,1):
        anchor = ' id="start"' if n == 1 else (' id="quick"' if kind=='quick' and pages[n-2][0]!='quick' else '')
        home = '软件安全技术　 /　期末复习讲义'
        if n != 1:
            home = f'<a href="#start">{home}</a>'
        html.append(f"""<article class="{kind}"{anchor}><header><span>{home}</span><span>{label}</span></header>
          <h1>{h}</h1><main>{body}</main><footer><span>{foot}</span><span>{n:02}　/　{len(pages):02}</span></footer></article>""")
    html.append("""<script>
    for (const el of document.querySelectorAll('main')) {
      let size=11.75;
      el.style.fontSize=size+'pt';
      while(el.scrollHeight>el.clientHeight && size>9) {
        size-=0.125;
        el.style.fontSize=size+'pt';
      }
      if (el.scrollHeight>el.clientHeight) el.nextElementSibling.innerText='排版超限';
    }
    </script></body></html>""")
    return ''.join(html)


if __name__=='__main__':
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/'guide.html'
        src.write_text(build(),encoding='utf-8')
        subprocess.run([CHROME, '--headless','--no-first-run','--disable-background-networking',
                        f'--user-data-dir={tmp}/profile','--no-pdf-header-footer',
                        f'--print-to-pdf={OUT}',src.as_uri()],check=True,timeout=60)

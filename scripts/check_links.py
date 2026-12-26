"""校验复习资料中的本地链接和原题、答案、知识点的对应关系。"""
import re
from pathlib import Path
from urllib.parse import unquote
from build_markdown import build
from draw_maps import OUT, drawings
from progress import GUIDE, QUESTION
from study_maps import ATLAS

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review'
BOOK = ROOT / 'source/软件安全技术 机械工业出版社.pdf'


def check_maps(pages):
    images = drawings()
    for key, svg in images.items():
        if (OUT / f'{key}.svg').read_text(encoding='utf-8') != svg:
            raise ValueError(f'{key} 图解过期，请运行 python3 scripts/draw_maps.py')
    guide = pages[REVIEW / GUIDE]
    atlas = pages[REVIEW / ATLAS]
    knowledge = '\n'.join(v for p,v in pages.items() if p.parent == REVIEW / 'knowledge')
    for doc in (guide, atlas, knowledge):
        refs = re.findall(r'!\[.*?\]\((?:\.\./)?maps/(\w+)\.svg\)', doc)
        if sorted(refs) != sorted(images):
            raise ValueError('讲义、图册与知识库应各引用每张图一次')
    sections = re.findall(r'<details>\s*<summary>查看(.*?)</summary>\s*(.*?)</details>', guide, re.S)
    if sum(body.startswith('![') for _,body in sections) != len(images):
        raise ValueError('每张讲义图解都应单独折叠')
    quiz = set(re.findall(r'空白自测卷\.md#(ch\d+-q\d+)', atlas))
    if quiz != {key for _,key in QUESTION.findall(guide)}:
        raise ValueError('图册中的题号与讲义不一致')
    return len(images)


def check_links():
    pages = {path: path.read_text(encoding='utf-8')
             for path in [*ROOT.glob('*.md'), *REVIEW.rglob('*.md')]}
    for path, expected in build().items():
        if pages.get(path) != expected:
            raise ValueError(f'{path.name} 需要更新，请运行 python3 scripts/build_markdown.py')
    maps = check_maps(pages)
    anchors = {path: re.findall(r'<a id="([^"]+)"></a>', text)
               + re.findall(r'^## (.+)$', text, re.M) for path, text in pages.items()}
    link_count = topics = covered = 0
    for path, text in pages.items():
        # 正则表达式中的字符组和括号也可能写成 Markdown 链接的形状。
        prose = re.sub(r'`[^`\n]*`', '', text)
        for label, href in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', prose):
            if href.startswith(('http://', 'https://')):
                continue
            name, _, fragment = unquote(href).partition('#')
            target = (path.parent / name).resolve() if name else path
            if target == BOOK:
                if fragment and not re.fullmatch(r'page=[1-9]\d*', fragment):
                    raise ValueError(f'{path.name} 页码格式错误 {href}')
                if path.parent.name == 'knowledge':
                    expected = int(label.split('–')[0]) + 12
                    if fragment != f'page={expected}':
                        raise ValueError(f'{path.name} 教材页码不符 {label}')
            elif not target.is_file():
                raise ValueError(f'{path.name} 目标不存在 {href}')
            elif fragment and target.suffix == '.md':
                if anchors[target].count(fragment) != 1:
                    raise ValueError(f'{path.name} 无效或重复的锚点 {href}')
            link_count += 1

    for path in sorted((REVIEW / 'chapters').glob('ch*.md')):
        name = path.name
        questions = re.findall(r'^- \[[ xX]\] \*\*(\d+)\.\*\* (.*)$', pages[path], re.M)
        answers = pages[REVIEW / 'answers' / name]
        knowledge = pages[REVIEW / 'knowledge' / name]
        groups = re.split(r'^## ', knowledge, flags=re.M)[1:]
        headings = {group.splitlines()[0]: group for group in groups}
        topics += len(groups)
        ids = [q for q, _ in questions]
        if (not ids or ids != re.findall(r'^### (\d+)\.', answers, re.M)
                or ids != re.findall(r'<a id="q(\d+)"></a>', answers)):
            raise ValueError(f'{name} 题号不一致')
        for (num, question), answer in zip(questions, answers.split('\n### ')[1:]):
            target = f'../answers/{name}#q{num}'
            topic = re.search(r'\[知识点\]\(\.\./knowledge/ch\d+\.md#([^)]+)\)', question)
            if not topic or target not in question:
                raise ValueError(f'{name} 第 {num} 题缺少查阅链接')
            ref = f'../knowledge/{name}#{topic[1]}'
            if any(f'({ref})' not in text for text in [question, answer]):
                raise ValueError(f'{name} 第 {num} 题与答案指向不同的知识点')
            if f'({target})' not in headings[topic[1]]:
                raise ValueError(f'{name} 第 {num} 题缺少知识点回链')
            covered += 1
    print(f'已核对 {link_count} 条本地链接、{topics} 个知识点、{covered} 道题、{maps} 张图。')
    if not BOOK.is_file():
        print('本地教材未放入 source，教材链接仅核对了路径和页码。')


if __name__ == '__main__':
    check_links()

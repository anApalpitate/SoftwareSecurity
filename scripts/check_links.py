"""校验 Markdown 渲染、题号、折叠结构、冲刺页、图解和本地链接。"""
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import re
from markdown_it import MarkdownIt
from build_markdown import ROOT, REVIEW, DAYS, SPRINT, BOOK, SITE, build, load, require, web_routes
from draw_maps import drawings, OUT
import build_html

MD = MarkdownIt('commonmark').enable('table')
COUNTS = {1:12, 2:7, 3:6, 5:7, 6:15, 7:14, 8:8, 9:10, 12:7, 14:4}


class Page(HTMLParser):
    """从渲染结果检查链接，代码示例里的方括号不会被当成链接。"""
    def __init__(self, path, raw):
        super().__init__()
        self.path = path
        self.ids, self.hrefs, self.images = [], [], []
        self.fold = self.summary = False
        self.answers = 0
        self.feed(MD.render(raw))
        self.close()
        require(not self.fold and not self.summary, f'{path} 折叠标签未闭合')
        require(len(self.ids) == len(set(self.ids)), f'{path} 重复 ID')

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a' and 'href' in attrs:
            self.hrefs.append(attrs['href'])
        if tag == 'img':
            require(self.fold, f'{self.path} 图解未折叠')
            self.images.append(attrs['src'])
            self.hrefs.append(attrs['src'])
        if tag == 'details':
            require(not self.fold and 'open' not in attrs, f'{self.path} 折叠嵌套或默认展开')
            self.fold = True
        if tag == 'summary':
            require(self.fold, f'{self.path} 折叠标题位置错误')
            self.summary = True
        if tag in ('h1','h2','h3'):
            require(not self.fold, f'{self.path} 正文标题藏入折叠块')

    def handle_data(self, data):
        if self.summary and data == '参考答案':
            self.answers += 1

    def handle_endtag(self, tag):
        if tag == 'summary':
            self.summary = False
        if tag == 'details':
            require(self.fold and not self.summary, f'{self.path} 折叠块异常结束')
            self.fold = False


def check_links():
    require(build_html.OUT.is_file() and build_html.OUT.read_text(encoding='utf-8') == build_html.build_html(),
            '离线阅读页需要更新，请运行 scripts/build_html.py')
    chapters = load()
    docs = build()
    for path, expected in docs.items():
        require(path.read_text(encoding='utf-8') == expected, f'{path.name} 已过期，请运行 build_markdown.py')
    for path in [ROOT/'docs/维护说明.md', ROOT/'source/试题.md', *[REVIEW/f'{c.key}.md' for c in chapters.values()]]:
        docs[path] = path.read_text(encoding='utf-8')
    pages = {p: Page(p, s) for p,s in docs.items()}
    online = [href for href in pages[ROOT/'README.md'].hrefs if href.startswith(SITE)]
    require(set(online) == {SITE, *(SITE+'#'+key for key in web_routes(chapters))},
            'README 在线入口与阅读器跳转目标不一致')
    all_ids = [key for page in pages.values() for key in page.ids]
    require(len(set(all_ids)) == len(all_ids), '跨页 ID 重复')
    book = ROOT / 'source' / unquote(BOOK)
    for path, page in pages.items():
        for href in page.hrefs:
            url = urlsplit(href)
            if url.scheme in ('http','https'):
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            frag = unquote(url.fragment)
            require(target.is_file(), f'{path.name} 缺少目标 {href}')
            if target == book and frag:
                require(re.fullmatch(r'page=[1-9]\d*',frag), f'教材页码异常 {href}')
            if target.suffix == '.md':
                require(target in pages and (not frag or frag in pages[target].ids),
                        f'{path.name} 跳转无效 {href}')
    images = drawings()
    shown = Counter((p.parent / src).resolve() for p,v in pages.items() for src in v.images)
    require(len(images) == 18 and shown == Counter(OUT/f'{key}.svg' for key in images), '图解引用缺失或重复')
    for key, expected in images.items():
        require((OUT/f'{key}.svg').read_text(encoding='utf-8') == expected, f'{key} 图解需要重新生成')
        require('map-'+key in all_ids, f'{key} 图解缺少锚点')
    years = {'2024Fall':set(), '2025Fall':set()}
    extra = set()
    analyses = 0
    require(sum(len(c.topics) for c in chapters.values()) == 45, '知识点数量错误')
    for n, c in chapters.items():
        path = REVIEW/f'{c.key}.md'
        raw, page = docs[path], pages[path]
        ids = set(page.ids)
        numbers = [1,2,3,4,5,6,10] if n == 5 else range(1,COUNTS[n]+1)
        expected = {f'{c.key}-q{i}' for i in numbers}
        require(len(c.questions) == page.answers == COUNTS[n] and {q.key for q in c.questions} == expected,
                f'{c.key} 题目或答案数量、原题号错误')
        require(c.key in ids and len(re.findall('^## ', raw, re.M)) == len(c.topics)
                and len(re.findall('^### ', raw, re.M)) == len(c.questions), f'{c.key} 标题层级有误')
        for t in c.topics:
            require(t.key in ids and re.fullmatch(c.key+r'-k\d{2}', t.key), f'{t.key} ID 错误')
            require('> 教材 § ' in t.explain, f'{t.key} 缺少教材出处')
            for q in t.questions:
                k = q.key
                require(k in ids and k+'-answer' in ids and '> 教材 § ' in q.answer, f'{k} 缺少锚点或出处')
                if q.analysis:
                    require(k+'-analysis' in ids, f'{k} 缺少分析锚点')
                    analyses += 1
                require(q.heading.startswith(f'{n}-{k.split("-q")[1]}　'), f'{k} 题号错误')
                require(q.exams == tuple(sorted(set(q.exams))) and not (q.extra and q.exams), f'{k} 标记冲突')
                for year in q.exams:
                    require(year in years, f'{k} 未知年份 {year}')
                    years[year].add(k)
                if q.extra:
                    extra.add(k)
                markers = ('⭐' if '2025Fall' in q.exams else '') + ('🔥' if '2024Fall' in q.exams else '') + ('📌' if q.extra else '')
                require(''.join(re.findall('[⭐🔥📌]', q.heading)) == markers, f'{k} 显示标记不符')
        count = len(expected & set.union(*years.values()))
        require(f'{len(c.topics)} 个知识点 · {len(expected)} 道习题 · {count} 道往年题' in raw, f'{c.key} 章首统计错误')
        for line in raw.splitlines():
            offset = 12 if '书页' in line else 0
            for label, num in re.findall(r'\[(\d+)(?:–\d+)?\]\(\.\./source/[^)]+#page=(\d+)\)', line):
                require(int(num) == int(label)+offset, f'{c.key} 书页偏移错误 {label}')
    old, recent = years.values()
    require(len(old) == 8 and len(recent) == 10 and old & recent == {'ch05-q6'}, '回忆题年份或去重错误')
    require(extra == {'ch03-q6','ch05-q10','ch06-q15','ch08-q8','ch12-q7'}, '补充题错误')
    sprint = pages[REVIEW/SPRINT]
    require(sprint.answers == 22 and {i[7:] for i in sprint.ids if i.startswith('sprint-')} == old|recent|extra,
            '冲刺页题目或答案错误')
    require([sum(len(chapters[n].questions) for n in ns) for _,_,ns in DAYS] == [32,37,21], '三天安排错误')
    print(f'10 章，45 个知识点，90 道题，{analyses} 份分析，17 道往年题，5 道补充题，18 张图。')
    print(f'已核对 {len(all_ids)} 个锚点，{sum(len(p.hrefs) for p in pages.values())} 处链接及图片引用。')


if __name__ == '__main__':
    check_links()

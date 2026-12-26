"""读取章节内容，生成首页与冲刺页。永远不回写章节。"""
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review'
DAYS = (('第一天', '基础概念与开发模型', (1, 2, 3, 5)),
        ('第二天', '需求、设计与编码', (6, 7, 8)),
        ('第三天', '测试、防治与版权', (9, 12, 14)))
SPRINT = '考前冲刺.md'
BOOK = '软件安全技术%20机械工业出版社.pdf'
PDF = '软件安全技术-期末复习讲义.pdf'
SITE = 'https://anapalpitate.github.io/SoftwareSecurity/'
SOURCE = 'https://jiaqichen.vercel.app/posts/NJU-SE-review-software_security'


@dataclass
class Question:
    key: str
    heading: str
    prompt: str
    answer: str
    analysis: str
    exams: tuple
    extra: bool


@dataclass
class Topic:
    key: str
    title: str
    core: str
    explain: str
    questions: list


@dataclass
class Chapter:
    key: str
    title: str
    topics: list
    contrast: str
    recap: str

    @property
    def questions(self):
        return [q for t in self.topics for q in t.questions]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def folded(text, label):
    pattern = rf'<details>\s*<summary>{label}</summary>\s*(.*?)\s*</details>'
    matches = re.findall(pattern, text, re.S)
    require(len(matches) == 1 and matches[0], f'折叠模块缺失、重复或为空　{label}')
    return matches[0]


def blocks(text, kind):
    items = re.split(rf'^<!-- {kind}: ([\w-]+) -->\n', text, flags=re.M)
    return items[0], list(zip(items[1::2], items[2::2]))


def parse_question(key, raw, topic):
    meta, sep, content = raw.partition('### ')
    require(sep and f'<!-- topic: {topic} -->' in meta, f'{key} 所属知识点或标题有误')
    heading, _, text = content.partition('\n')
    prompt, sep, details = text.partition(f'<!-- answer: {key}-answer -->')
    require(sep and prompt.strip(), f'{key} 缺少题干或答案标记')
    exams = re.findall(r'<!-- exams: ([^ ]+) -->', meta)
    years = tuple(exams[0].split(',')) if exams else ()
    extra = '<!-- extra: true -->' in meta
    answer = folded(details, '参考答案')
    analysis = folded(details, '答题分析') if '<summary>答题分析' in details else ''
    if analysis:
        require(f'<!-- analysis: {key}-analysis -->' in details, f'{key} 缺少分析标记')
    return Question(key, heading.strip(), prompt.strip(), answer, analysis, years, extra)


def load_chapter(n):
    ch = f'ch{n:02}'
    raw = (REVIEW / f'{ch}.md').read_text(encoding='utf-8')
    intro, groups = blocks(raw, 'knowledge')
    require(f'<!-- chapter: {ch} -->' in intro, f'{ch} 章节标记不符')
    title = re.search(r'^# (.+)$', intro, re.M)[1]
    topics = []
    for topic, body in groups:
        info, questions = blocks(body, 'question')
        heading = re.search(r'^## (.+)$', info, re.M)
        require(heading and questions, f'{topic} 缺少标题或题目')
        core = re.split(r'<!-- map:|<details>', info[heading.end():], maxsplit=1)[0].strip()
        require(core, f'{topic} 缺少核心知识')
        topics.append(Topic(topic, heading[1], core, folded(info, '详细讲解与实例'),
                            [parse_question(k, q, topic) for k, q in questions]))
    return Chapter(ch, title, topics, folded(raw, '易混辨析'), folded(raw, '本章速记'))


def load():
    return {n: load_chapter(n) for _, _, ns in DAYS for n in ns}


def web_routes(chapters):
    """README 与阅读器共用同一份跳转目标。"""
    groups = {f'day{i}': [chapters[n].key for n in ns]
              for i, (_, _, ns) in enumerate(DAYS, 1)}
    groups.update({c.key: [c.key] for c in chapters.values()})
    routes = {name: dict(ids=ids, source='all') for name, ids in groups.items()}
    for source in ('all', 'exam', 'fall25', 'fall24', 'extra'):
        routes[source] = dict(ids=[c.key for c in chapters.values()], source=source)
    return routes


def homepage(chapters):
    routes = web_routes(chapters)

    def online(label, key):
        require(key in routes, f'未知网页入口 {key}')
        return f'[{label}]({SITE}#{key})'

    lines = ['# 软件安全技术 · 期末复习',
             f'**[进入沉浸复习]({SITE})**　·　' + online('全书 90 题', 'all') +
             f'　·　[考前冲刺](review/{SPRINT})　·　[打印讲义](output/pdf/{PDF})',
             '手机和电脑都可在线复习。点击下表的「第一天」等链接或章名直接开练，笔记和进度保存在当前浏览器。'
             '电脑离线使用时，在 [index.html](index.html) 文件页点右上角的下载按钮，再用浏览器打开。',
             '## 专题复测',
             '　·　'.join(online(label, key) for label, key in [
                 ('往年题去重 17 题','exam'), ('⭐ 2025 秋 10 题','fall25'),
                 ('🔥 2024 秋 8 题','fall24'), ('📌 补充练习 5 题','extra')]),
             '　·　'.join(f'[{label}](review/{SPRINT}#{key})' for label,key in [
                 ('两年重复题','repeat'), ('易混辨析','compare'), ('必背清单','recap')]),
             '## 三天复习目录']
    rows = ['| 按天复习 | 分章在线复习 | 题量 | Markdown 与图解 |',
            '| --- | --- | ---: | --- |']
    for i, (day, _, ns) in enumerate(DAYS, 1):
        total = sum(len(chapters[n].questions) for n in ns)
        for j,n in enumerate(ns):
            c = chapters[n]
            daily = online(f'{day} · {total} 题', f'day{i}') if j == 0 else ''
            chapter = online(c.title.replace('　',' '), c.key)
            path = f'review/{c.key}.md'
            rows.append(f'| {daily} | {chapter} | {len(c.questions)} | [讲义]({path}) · '
                        f'[速记]({path}#{c.key}-recap) · [导图](review/maps/{c.key}.svg) |')
    lines.extend(['\n'.join(rows),
             '<!-- map: overview -->\n<a id="map-overview"></a>\n\n<details>\n<summary>全书总览 · 四个问题串起十章</summary>\n\n'
             '![全书总览](review/maps/overview.svg)\n\n[放大图解](review/maps/overview.svg)\n\n</details>',
             '复习指定十章的课后概念部分，不含实验。共 45 个知识点、85 道概念题和 5 道补充练习。',
             f'[考试范围原文](source/试题.md)　·　[教材 PDF](source/{BOOK})　·　[维护说明](docs/维护说明.md)'])
    return '\n\n'.join(lines) + '\n'


def sprint(chapters):
    lines = ['<!-- 自动生成。请编辑分章文件，再运行 scripts/build_markdown.py。 -->',
             '<a id="top"></a>\n\n# 软件安全技术 · 考前冲刺',
             '[首页](../README.md)　·　[两年重复](#repeat)　·　[⭐ 2025 秋](#fall25)　·　[🔥 2024 秋](#fall24)　·　'
             '[📌 补充](#extra)　·　[易混辨析](#compare)　·　[必背清单](#recap)',
             '**17 道往年回忆题 + 5 道补充练习**。先遮住答案口述，再展开核对。'
             '2025 秋 10 题，2024 秋 8 题，两年都有的 5-6 只在第一组出现。',
             f'年份据 [Jiaqi Chen 的课程复习整理]({SOURCE})。2025 秋由作者回忆，2024 秋由作者转引。'
             '2-1、14-3 按相近主题对应。回忆题仅供复习参考。']
    groups = (('repeat', '高频回忆题 · 两年重复', lambda q: len(q.exams) == 2),
              ('fall25', '⭐ 2025 秋 · 其余回忆题', lambda q: q.exams == ('2025Fall',)),
              ('fall24', '🔥 2024 秋 · 其余回忆题', lambda q: q.exams == ('2024Fall',)),
              ('extra', '📌 补充练习', lambda q: q.extra))
    questions = [q for c in chapters.values() for q in sorted(c.questions, key=lambda q: int(q.key.split('-q')[1]))]
    for anchor, name, match in groups:
        group = [q for q in questions if match(q)]
        lines.append(f'<a id="{anchor}"></a>\n\n## {name} · {len(group)} 题')
        for q in group:
            ch = q.key.split('-')[0]
            lines.extend([f'<a id="sprint-{q.key}"></a>\n\n### {q.heading}', q.prompt,
                          '<details>\n<summary>参考答案</summary>', q.answer,
                          f'[回到本章]({ch}.md#{q.key})　·　[冲刺目录](#top)\n\n</details>'])
    for anchor, title, attr in [('compare','易混辨析','contrast'), ('recap','必背清单','recap')]:
        lines.append(f'<a id="{anchor}"></a>\n\n## {title}')
        for c in chapters.values():
            lines.append(f'**[{c.title}]({c.key}.md#{c.key}-{attr})**　{getattr(c, attr)}')
    lines.append('[返回冲刺目录](#top)　·　[返回首页](../README.md)')
    return '\n\n'.join(lines) + '\n'


def build():
    chapters = load()
    return {ROOT / 'README.md': homepage(chapters), REVIEW / SPRINT: sprint(chapters)}


if __name__ == '__main__':
    for path, content in build().items():
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            path.write_text(content, encoding='utf-8')
        print(path.name)

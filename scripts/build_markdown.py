"""从分章原题和精简答案生成连续阅读版与自测版。"""
import re
from pathlib import Path
from progress import END, GUIDE, START, with_progress
from study_maps import ATLAS, DAYS, MAPS, atlas, guide_maps, knowledge_page

REVIEW = Path(__file__).resolve().parents[1] / 'review'
TEST = '空白自测卷.md'


def intro(title, other, hint):
    lines = [f'# 软件安全技术 · {title[:-3]}',
             f'[快捷入口](../复习快捷入口.md) · [{other[:-3]}]({other}) · [考前速记](考前速记.md)',
             hint]
    if title == GUIDE:
        days = ' · '.join(f'[{day}](#ch{numbers[0]:02})' for day, numbers in DAYS.items())
        lines[1] += f' · [知识图册]({ATLAS})'
        return [*lines, '<a id="目录"></a>', '## 复习进度', f'{START}\n{END}', days, guide_maps(0)]
    lines.append('## 目录')
    for day, numbers in DAYS.items():
        links = ' · '.join(f'[第 {n} 章](#ch{n:02})' for n in numbers)
        lines.append(f'**{day}**　{links}')
    return lines


def guide_progress():
    """按题号锚点保留讲义中的勾选，避免更新内容时重置进度。"""
    path = REVIEW / GUIDE
    if not path.exists():
        return {}
    marks = re.findall(r'^- \[([xX])\] .*?<a id="(ch\d+-q\d+)"></a>',
                       path.read_text(encoding='utf-8'), re.M)
    return {key: mark for mark, key in marks}


def build():
    progress = guide_progress()
    guide = intro(GUIDE, TEST, '先口述，再点「查看答案」核对，再点一次收起。能独立答全时勾选题前的复选框。若预览中无法勾选，编辑本文件，把 `[ ]` 改成 `[x]` 并保存。')
    test = intro(TEST, GUIDE, '先闭卷口述，再点「核对」跳到讲义对应题目，点「查看答案」展开。能独立答全时，在讲义中勾选该题。')
    for day, numbers in DAYS.items():
        count = 0
        for n in numbers:
            ch = f'ch{n:02}'
            source = (REVIEW / 'chapters' / f'{ch}.md').read_text(encoding='utf-8')
            heading = f'## {source.splitlines()[0][2:]} <a id="{ch}"></a>'
            guide.extend([heading, f'[本章知识点](knowledge/{ch}.md) · [本章自测]({TEST}#{ch}) · [目录](#目录)'])
            guide.append(guide_maps(n))
            test.extend([heading, f'[分章题单](chapters/{ch}.md) · [目录](#目录)'])
            questions = re.findall(
                r'^- \[[ xX]\] \*\*(\d+)\.\*\* (.*?)　\[知识点\].*$'
                r'(\n\n\|[^\n]*(?:\n\|[^\n]*)*)?', source, re.M)
            answers = (REVIEW / 'answers' / f'{ch}.md').read_text(encoding='utf-8')
            parts = re.split(r'^### ', answers, flags=re.M)[1:]
            if not questions or len(parts) != len(questions):
                raise ValueError(f'{ch} 题量与答案不一致')
            count += len(questions)
            for (num, question, worksheet), part in zip(questions, parts):
                head, links, text = part.split('\n\n', 2)
                ref = head.split('｜', 1)[1].split(' <a ')[0].replace(' · ', ' · 书页 ')
                if not head.startswith(f'{num}. ') or f'id="q{num}"' not in head:
                    raise ValueError(f'{ch} 第 {num} 题答案不匹配')
                key = f'{ch}-q{num}'
                links = links.replace('../knowledge/', 'knowledge/')
                links = re.sub(r'\]\((ch\d+)\.md#(q\d+)\)', r'](#\1-\2)', links)
                text = re.split(r'^## ', text, flags=re.M)[0].strip()
                mark = progress.get(key, ' ')
                guide.extend([f'- [{mark}] <a id="{key}"></a>**{n}-{num}**　{question}{worksheet}',
                              '<details>\n<summary>查看答案</summary>',
                              text,
                              f'{links} · [回到自测]({TEST}#{key}) · 教材 § {ref}',
                              '</details>'])
                test.append(f'<a id="{key}"></a>**{num}.** {question}　[核对]({GUIDE}#{key}){worksheet}')
        end = f'**{day}到这里结束，共 {count} 题。**'
        guide.append(f'---\n\n{end} [开始今天的自测]({TEST}#ch{numbers[0]:02}) · [回到目录](#目录)')
        test.append(f'---\n\n{end} 重答漏点和卡住的题，再[回到目录](#目录)。')
    test.append('[最后 20 分钟看考前速记](考前速记.md) · [回到快捷入口](../复习快捷入口.md)')
    return {**dict(knowledge_page(n) for n in [0, *MAPS]),
            REVIEW / ATLAS: atlas(),
            REVIEW / GUIDE: with_progress('\n\n'.join(guide) + '\n'),
            REVIEW / TEST: '\n\n'.join(test) + '\n'}


if __name__ == '__main__':
    for path, content in build().items():
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            path.write_text(content, encoding='utf-8')
        print(path.name)

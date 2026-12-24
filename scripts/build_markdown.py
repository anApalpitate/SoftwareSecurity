"""从分章原题和精简答案生成连续阅读版与自测版。"""
import re
from pathlib import Path

REVIEW = Path(__file__).resolve().parents[1] / 'review'
GUIDE = '期末复习讲义.md'
TEST = '空白自测卷.md'
DAYS = {'第一天': (1, 2, 3, 5), '第二天': (6, 7, 8), '第三天': (9, 12, 14)}


def intro(title, other, hint):
    lines = [f'# 软件安全技术 · {title[:-3]}',
             f'[快捷入口](../复习快捷入口.md) · [{other[:-3]}]({other}) · [考前速记](考前速记.md)',
             hint, '## 目录']
    for day, numbers in DAYS.items():
        links = ' · '.join(f'[第 {n} 章](#ch{n:02})' for n in numbers)
        lines.append(f'**{day}**　{links}')
    return lines


def build():
    guide = intro(GUIDE, TEST, '先看题干，口述答案。点「查看答案」展开本题的答案和相关知识点，再点一次收起。请在 GitHub 或支持折叠的 Markdown 预览中阅读。')
    test = intro(TEST, GUIDE, '先闭卷口述，再点「核对」跳到讲义对应题目，点「查看答案」展开。要记录进度，请在分章题单中勾选。')
    for day, numbers in DAYS.items():
        count = 0
        for n in numbers:
            ch = f'ch{n:02}'
            source = (REVIEW / 'chapters' / f'{ch}.md').read_text()
            heading = f'## {source.splitlines()[0][2:]} <a id="{ch}"></a>'
            guide.extend([heading, f'[本章知识点](knowledge/{ch}.md) · [本章自测]({TEST}#{ch}) · [目录](#目录)'])
            test.extend([heading, f'[分章题单](chapters/{ch}.md) · [目录](#目录)'])
            questions = re.findall(r'^- \[[ xX]\] \*\*(\d+)\.\*\* (.*?)　\[知识点\]', source, re.M)
            answers = (REVIEW / 'answers' / f'{ch}.md').read_text()
            parts = re.split(r'^### ', answers, flags=re.M)[1:]
            if not questions or len(parts) != len(questions):
                raise ValueError(f'{ch} 题量与答案不一致')
            count += len(questions)
            for (num, question), part in zip(questions, parts):
                head, links, text = part.split('\n\n', 2)
                ref = head.split('｜', 1)[1].split(' <a ')[0].replace(' · ', ' · 书页 ')
                if not head.startswith(f'{num}. ') or f'id="q{num}"' not in head:
                    raise ValueError(f'{ch} 第 {num} 题答案不匹配')
                key = f'{ch}-q{num}'
                links = links.replace('../knowledge/', 'knowledge/')
                links = re.sub(r'\]\((ch\d+)\.md#(q\d+)\)', r'](#\1-\2)', links)
                text = re.split(r'^## ', text, flags=re.M)[0].strip()
                guide.extend([f'### {n}-{num}　{question} <a id="{key}"></a>',
                              '<details>\n<summary>查看答案</summary>',
                              text,
                              f'{links} · [回到自测]({TEST}#{key}) · 教材 § {ref}',
                              '</details>'])
                test.append(f'<a id="{key}"></a>**{num}.** {question}　[核对]({GUIDE}#{key})')
        end = f'**{day}到这里结束，共 {count} 题。**'
        guide.append(f'---\n\n{end} [开始今天的自测]({TEST}#ch{numbers[0]:02}) · [回到目录](#目录)')
        test.append(f'---\n\n{end} 重答漏点和卡住的题，再[回到目录](#目录)。')
    test.append('[最后 20 分钟看考前速记](考前速记.md) · [回到快捷入口](../复习快捷入口.md)')
    return {REVIEW / name: '\n\n'.join(lines) + '\n' for name, lines in [(GUIDE, guide), (TEST, test)]}


if __name__ == '__main__':
    for path, content in build().items():
        path.write_text(content, encoding='utf-8')
        print(path.name)

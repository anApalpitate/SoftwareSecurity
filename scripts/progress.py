"""根据讲义中的题号和复选框更新进度区，保留其他内容。"""
import re
import tempfile
from pathlib import Path

GUIDE = '期末复习讲义.md'
PATH = Path(__file__).resolve().parents[1] / 'review' / GUIDE
START = '<!-- progress:start -->'
END = '<!-- progress:end -->'
CHAPTER = re.compile(r'^## (第 \d+ 章　.+?) <a id="(ch\d+)"></a>', re.M)
QUESTION = re.compile(r'^- \[([ xX])\] <a id="(ch\d+-q\d+)"></a>', re.M)


def with_progress(text):
    """按题数加权计算总体完成率，仅修改两个标记之间的内容。"""
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('讲义进度区标记缺失或重复')
    head, _, rest = text.partition(START)
    _, end, body = rest.partition(END)
    chapters = CHAPTER.findall(body)
    marks = QUESTION.findall(body)
    if not end or not chapters or len({key for _, key in marks}) != len(marks):
        raise ValueError('讲义章节不完整或存在重复题号')
    counts = {ch: [] for _, ch in chapters}
    for mark, key in marks:
        counts[key.split('-')[0]].append(mark.lower() == 'x')
    if len(counts) != len(chapters) or not all(counts.values()):
        raise ValueError('章号重复或有章节缺少题目')
    total = len(marks)
    if total != sum(map(int, re.findall(r'到这里结束，共 (\d+) 题。', body))):
        raise ValueError('复选框总数与三天题量不符，请检查讲义是否完整')
    done = sum(sum(values) for values in counts.values())
    rows = ['| 章节 | 已掌握 / 总题数 | 完成率 |', '| --- | ---: | ---: |']
    for title, ch in chapters:
        n, size = sum(counts[ch]), len(counts[ch])
        rows.append(f'| [{title}](#{ch}) | {n} / {size} | {n / size:.1%} |')
    summary = f'**总体已掌握 {done} / {total} 题（{done / total:.1%}）**　还剩 {total - done} 题'
    return head + START + '\n\n' + summary + '\n\n' + '\n'.join(rows) + '\n\n' + END + body


def refresh(path=PATH):
    original = path.read_bytes()
    newline = '\r\n' if b'\r\n' in original else '\n'
    updated = with_progress(original.decode().replace('\r\n', '\n')).replace('\n', newline).encode()
    if updated == original:
        return
    # 保存过程中若编辑器再次写入，保留较新的内容，等待下一次更新。
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(updated)
    try:
        tmp.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes() == original:
            tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == '__main__':
    refresh()

# 软件安全技术 · 期末复习

## [从这里开始复习 → 复习快捷入口.md](复习快捷入口.md)

按天查看学习任务，点章名读知识点，点题号自测。共整理 **10 章、45 个知识点、90 道复习题和 18 张图解**。题号沿用教材「思考与实践」，一道题内的多个小问合计为一题。

| 我想做什么 | 打开哪份文档 |
| --- | --- |
| 安排每天的复习时间 | [三天复习计划](review/三天复习计划.md) · [考试范围原文](source/试题.md) |
| 理解概念、梳理章节关系 | [知识库](review/knowledge/README.md) · [知识图册](review/知识图册.md) · [全书总览](review/知识图册.md#map-overview) |
| 逐题口述，展开答案并记录进度 | [期末复习讲义](review/期末复习讲义.md) · [复习进度](review/期末复习讲义.md#复习进度) |
| 闭卷练习后核对答案 | [空白自测卷](review/空白自测卷.md) |
| 考前快速回顾 | [考前速记](review/考前速记.md) · [概念辨析](review/知识图册.md#map-fault) · [成绩系统案例](review/知识图册.md#map-grades) · [六类恶意代码](review/知识图册.md#map-types) |

## 项目结构

```text
SoftwareSecurity/
├── README.md                     项目说明、分章索引与维护方法
├── 复习快捷入口.md               按天和按章导航，建议从这里开始
├── review/                       日常复习用的 Markdown 文档
│   ├── 三天复习计划.md
│   ├── 期末复习讲义.md           折叠图解、逐题答案与进度统计
│   ├── 空白自测卷.md             仅显示题干，按题号跳转核对
│   ├── 知识图册.md               11 张横向思维导图与 7 张专项图解
│   ├── 考前速记.md
│   ├── chapters/                 分章题单与选题说明
│   ├── answers/                  分章精简答案
│   ├── knowledge/                知识库目录与分章知识点
│   └── maps/                     讲义、知识库和图册共用的 SVG
├── source/                       考试范围原文与教材 PDF
├── output/pdf/                   适合打印的讲义与自测卷
├── scripts/                      生成图文、校验链接、统计进度与导出 PDF
├── .github/workflows/            推送后自动更新讲义进度
└── .gitignore                    本地缓存与临时文件的忽略规则
```

三个分章目录使用相同的文件名。例如 `ch06.md` 对应第 6 章，可在 [原题](review/chapters/ch06.md)、[精简答案](review/answers/ch06.md) 和 [知识点](review/knowledge/ch06.md) 之间切换。

## 三天怎么用

按 [三天复习计划](review/三天复习计划.md) 每天学 3 小时，额外 1 小时留给错题。讲义默认收起每题的答案，口述后点「查看答案」，再点一次收起。自测卷中的「核对」会跳到讲义对应题目。

| 日期 | 章节 | 题量 | 连续阅读 | 闭卷练习 |
| --- | --- | ---: | --- | --- |
| 第一天 | 1、2、3、5 | 32 | [读讲义](review/期末复习讲义.md#ch01) | [自测](review/空白自测卷.md#ch01) |
| 第二天 | 6、7、8 | 37 | [读讲义](review/期末复习讲义.md#ch06) | [自测](review/空白自测卷.md#ch06) |
| 第三天 | 9、12、14 | 21 | [读讲义](review/期末复习讲义.md#ch09) | [自测](review/空白自测卷.md#ch09) |

最后 20 分钟看 [考前速记](review/考前速记.md)。第 9 章第 9、10 题限概念与评价目标，未列操作流程和工具清单。第 12 章第 2 题用危害、传播与可见表现对照六类恶意代码。讲义是教材复习提要，题量不代表试卷分值。

## 记录复习进度

[讲义开头的进度表](review/期末复习讲义.md#复习进度)按题统计。答全后把题前的 `[ ]` 勾成 `[x]`，取消勾选即可扣回。总完成率按全部题目计算，分章题单的勾选独立保存。

个人进度建议记在自己的副本中。提交到共享仓库的勾选对所有读者可见。

- 本地保存勾选后，如需立即查看统计，在项目根目录运行 `python3 scripts/progress.py`。脚本刷新一次进度表后即退出。
- 将讲义改动推送到 `main` 后，GitHub Actions 会自动核算，数值有变化时才提交更新。跨设备继续复习前，先同步仓库的最新提交。

## 从题目回查概念

在 Markdown 原题中点击「知识点」或「答案」，再按知识点下方的题号回到相应答案。条目中的书页可跳转到本地教材。举例可见 [主客体矩阵](review/knowledge/ch06.md#主客体矩阵与需求跟踪) → [权限分离](review/knowledge/ch07.md#最小授权与权限分离) → [安全功能验证](review/knowledge/ch09.md#安全功能与剩余风险)。

## 原题与答案

| 章节与原题 | 精简答案 | 知识库 | 习题节 | 原题号 | 教材页 | PDF 页 |
| --- | :---: | :---: | :---: | :---: | ---: | ---: |
| [第 1 章　软件安全概述](review/chapters/ch01.md) | [答案](review/answers/ch01.md) | [知识点](review/knowledge/ch01.md) | 1.5 | 1–12 | 20 | [32](source/软件安全技术%20机械工业出版社.pdf#page=32) |
| [第 2 章　软件漏洞概述](review/chapters/ch02.md) | [答案](review/answers/ch02.md) | [知识点](review/knowledge/ch02.md) | 2.4 | 1–7 | 41 | [53](source/软件安全技术%20机械工业出版社.pdf#page=53) |
| [第 3 章　Windows 系统典型漏洞分析](review/chapters/ch03.md) | [答案](review/answers/ch03.md) | [知识点](review/knowledge/ch03.md) | 3.3 | 1–6 | 73 | [85](source/软件安全技术%20机械工业出版社.pdf#page=85) |
| [第 5 章　软件安全开发模型](review/chapters/ch05.md) | [答案](review/answers/ch05.md) | [知识点](review/knowledge/ch05.md) | 5.3 | 1–6、10 | 134–135 | [146](source/软件安全技术%20机械工业出版社.pdf#page=146)、[147](source/软件安全技术%20机械工业出版社.pdf#page=147) |
| [第 6 章　软件安全需求分析](review/chapters/ch06.md) | [答案](review/answers/ch06.md) | [知识点](review/knowledge/ch06.md) | 6.4 | 1–15 | 158 | [170](source/软件安全技术%20机械工业出版社.pdf#page=170) |
| [第 7 章　软件安全设计](review/chapters/ch07.md) | [答案](review/answers/ch07.md) | [知识点](review/knowledge/ch07.md) | 7.5 | 1–14 | 191 | [203](source/软件安全技术%20机械工业出版社.pdf#page=203) |
| [第 8 章　软件安全编码](review/chapters/ch08.md) | [答案](review/answers/ch08.md) | [知识点](review/knowledge/ch08.md) | 8.4 | 1–8 | 211–212 | [223](source/软件安全技术%20机械工业出版社.pdf#page=223)、[224](source/软件安全技术%20机械工业出版社.pdf#page=224) |
| [第 9 章　软件安全测试](review/chapters/ch09.md) | [答案](review/answers/ch09.md) | [知识点](review/knowledge/ch09.md) | 9.6 | 1–10 | 238–239 | [250](source/软件安全技术%20机械工业出版社.pdf#page=250)、[251](source/软件安全技术%20机械工业出版社.pdf#page=251) |
| [第 12 章　恶意代码防治](review/chapters/ch12.md) | [答案](review/answers/ch12.md) | [知识点](review/knowledge/ch12.md) | 12.4 | 1–7 | 341 | [353](source/软件安全技术%20机械工业出版社.pdf#page=353) |
| [第 14 章　软件知识产权保护](review/chapters/ch14.md) | [答案](review/answers/ch14.md) | [知识点](review/knowledge/ch14.md) | 14.3 | 1–4 | 382 | [394](source/软件安全技术%20机械工业出版社.pdf#page=394) |

PDF 页从封面起算，比教材正文页码多 12。若阅读器未自动跳转，可直接输入表中 PDF 页码。第 5、8、9 章的复习题跨页。

## 选题依据

[考试说明](source/试题.md)指定十章的课后概念部分，不含实验，未列逐题范围。本题单含 85 道概念题和 5 道补充练习。第 5 章保留第 1–6、10 题，跳过读书报告和知识拓展。下列五题均计入进度，可点击题号直接自测。

| 教材题号 | 补充练习 | 复习重点 |
| --- | --- | --- |
| [3-6](review/空白自测卷.md#ch03-q6) | 内存访问 | 根据教材已有注释改编，复习初始化、容量和对象生存期 |
| [5-10](review/空白自测卷.md#ch05-q10) | 安全开发模型 | 按同一开发阶段比较不同模型 |
| [6-15](review/空白自测卷.md#ch06-q15) | 在线课程订阅 | 把使用用例、滥用案例和验收要求对应起来 |
| [8-8](review/空白自测卷.md#ch08-q8) | 输入验证 | 完成表 8-2 的 14 项，除用户名外自定格式要求 |
| [12-7](review/空白自测卷.md#ch12-q7) | 学院防治制度 | 明确责任、预防、处置和复查办法 |

## 备用 PDF

[打印讲义](output/pdf/软件安全技术-期末复习讲义.pdf) · [打印自测卷](output/pdf/软件安全技术-期末概念题.pdf) · [教材扫描件](source/软件安全技术%20机械工业出版社.pdf)

## 维护

[知识页逐章核对表](review/知识页核对表.md)列出各知识点的教材出处、对应题号、调整原因和示例。

图解在 `scripts/study_maps.py` 和 `scripts/draw_maps.py` 中维护，三处入口共用 `review/maps/` 下的 SVG。修改图解后先运行 `python3 scripts/draw_maps.py`，再生成并校验 Markdown。分章知识库中 `<!-- map:… -->` 到 `<!-- /map -->` 之间的内容会自动更新，个人笔记请写在标记外。

- 讲义和自测卷的 Markdown 合集由分章原题、答案生成。修改分章资料后运行 `python3 scripts/build_markdown.py`，再运行 `python3 scripts/check_links.py`。重新生成时会按章号和题号保留讲义中的勾选。讲义与分章题单各自记录进度。
- `source/` 保存考试范围和教材 PDF。换设备后克隆仓库，或在已有副本中运行 `git pull`，即可同步资料。保留原文件名和目录结构，方便从知识点跳转到教材页。
- `review/chapters/` 每章一份 Markdown。修改题干时保留教材题号和分组标题，更新选题范围时同步修改本页目录。
- `output/pdf/` 保存打印版。在 Windows 上安装 Chrome 或 Edge，或在 macOS 上安装 Chrome 后，运行 `python3 scripts/print_review.py` 从章节文件重新生成空白自测卷。勾选进度只保留在 Markdown 中。
- `review/answers/` 保存逐题答案。每个二级标题开始新一页，三级标题保留题号、小节和书页。修改后运行 `python3 scripts/print_guide.py` 重建讲义，若调整分页请同步更新页码导航。
- `review/knowledge/` 每章一份，二级标题供知识点链接定位。保留答案标题末尾的题号锚点。运行 `python3 scripts/check_links.py` 检查相对路径、锚点和题号。
- `tmp/` 存放本地临时文件，不进入版本库。

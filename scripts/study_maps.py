"""图解内容与阅读入口。章图按知识库二级标题的顺序逐项对应。"""
import re
from pathlib import Path

REVIEW = Path(__file__).resolve().parents[1] / 'review'
ATLAS = '知识图册.md'
DAYS = {'第一天': (1, 2, 3, 5), '第二天': (6, 7, 8), '第三天': (9, 12, 14)}

# 中心问题、闭卷提示、各分支（两条叶子说明）
MAPS = {
    1: ('软件安全要保护什么？', '系统一直可用，却公开了全班成绩。哪项属性受损？', [
        ('修补窗口', '发现与公开\n补丁发布与用户安装', '厂商已有补丁，用户仍可能没装'),
        ('三类威胁', '漏洞看弱点，恶意代码看有害行为', '侵权看权利边界，三类威胁可并存'),
        ('六项属性', '数据与服务：保密、完整、可用', '操作与责任：认证、授权、审计'),
        ('质量与可信', '质量看是否符合要求，可靠性看失效概率', '运行稳定也可能泄露信息'),
        ('生命周期', '开发中预防缺陷，交付后修正问题', '开发、检测与版权保护\n共同保障软件安全')]),
    2: ('怎样描述一个软件漏洞？', '同一类软件弱点，会只对应一条公开漏洞记录吗？', [
        ('区分概念', '人的错误可能留下缺陷\n缺陷可能导致服务失效', '判断漏洞还要看\n可利用性和安全后果'),
        ('解释成因', '架构与规模影响复杂度', '技术与场景变化\n还要考虑开发投入和知识'),
        ('分类与分级', 'CVE 指具体记录，CWE 指弱点类型', 'CPE 标识平台，CVSS 表示严重程度'),
        ('管理与披露', '预防 → 收集\n消减 → 发布', '厂商验证修复，用户部署更新')]),
    3: ('内存安全要分清哪些边界？', '把缓冲区从栈移到堆，为什么仍要检查它的容量？', [
        ('存放与寿命', '栈随函数调用变化，堆对象可动态分配', '代码区存指令，数据区存全局数据等'),
        ('容量边界', '缓冲区描述用途，堆和栈描述位置', '写入量不能超过可用空间'),
        ('分层保护', '/GS 保护栈，DEP 限制执行\nASLR 随机化地址布局', 'SafeSEH 管异常入口，EMET 集成保护')]),
    5: ('开发活动怎样安排？', '做原型与交付第一批功能，目的有什么不同？', [
        ('三期八阶段', '定义 → 开发 → 维护', '过程列出任务，模型安排任务次序'),
        ('选择模型', '瀑布重阶段，原型帮助澄清需求', '增量分批交付，螺旋逐轮评估风险'),
        ('经典 SDL', '培训 → 需求 → 设计 → 实施', '验证 → 发布 → 响应'),
        ('SD3+C', '设计有保护，默认配置限制权限', '部署便于更新，持续沟通风险'),
        ('敏捷 SDL', '短迭代取代阶段式推进', '每轮必做、初期完成、分组轮换')]),
    6: ('怎样写出能验收的要求？', '“保护学生隐私”怎样改写成一句能判定是否通过的要求？', [
        ('需求分析', '明确业务、环境与风险', '写清保护对象、限制条件\n以及验收依据'),
        ('遵从性', '外部有法规标准，内部有组织政策', '把抽象要求转成业务规则'),
        ('等级保护', '根据受损客体和损害程度\n确定保护需求', '能力级别描述具体保护措施'),
        ('需求获取', '业务方说目标，用户描述使用场景', '分析人员细化，运维和安全人员核对'),
        ('数据保护', '按重要性分配保护强度', '从创建、使用、传输\n到存储、归档与清理'),
        ('两种矩阵', '主客体矩阵：谁能对什么做什么', '跟踪矩阵：哪里实现，如何验收')]),
    7: ('如何把安全需求变成设计？', '如果成绩更正需要复核，谁能提出申请，谁能批准？', [
        ('架构职责', '逻辑架构看组件，物理架构看部署', '把每条安全需求\n落实到具体组件'),
        ('默认配置', '精简接口、服务和功能', '新账号默认只获必要权限'),
        ('授权原则', '最小授权\n每个角色只获必要权限', '权限分离\n关键步骤由不同角色完成'),
        ('安全功能', '认证确认身份，授权控制操作', '审计留下证据，保护数据与服务'),
        ('安全模式', '说明问题、约束和解法', '按风险选择模式，再落实到接口'),
        ('威胁建模', '定目标、建模型\n评估风险、制定缓解措施', '用概率与影响排序，再验证和建档')]),
    8: ('怎样把约束落实到程序？', '成绩字段是整数，能否据此认定数值有效、提交人有权限？', [
        ('交付过程', '选择语言，管理版本，检查代码', '安全编译还要核对\n环境与构建选项'),
        ('输入验证', '检查格式与数值范围\n核实操作权限', '未获授权的操作默认拒绝'),
        ('类型和容量', '类型约束操作，容量限制写入量', '存放 C 字符串时\n为结束符留出空间'),
        ('经典沙箱', '语言层约束类型，字节码层验证规则', '应用层依据安全策略\n限制对资源的访问')]),
    9: ('测试结果能证明什么？', '一次测试通过后，哪些条件一旦改变，就需要重新评价结论？', [
        ('目标与边界', '验证安全功能，评价剩余风险', '结论受版本、运行环境\n和检查范围限制'),
        ('方法与管理', '白盒与黑盒的区别\n在于是否利用内部结构', '策略与计划指导执行，管理环境和数据'),
        ('安全功能', '看一致性、强度、完备性', '查询符合规则，还要考虑打印与导出'),
        ('分析方式', '静态看结构和规则，动态看运行表现', '检查依据不同，结论可以互补'),
        ('评价对象', '健壮性关注异常条件下\n程序能否正常应对', '系统风险还要结合业务后果')]),
    12: ('怎样辨别危害并恢复业务？', '数据没有公开，却无法正常使用。受损的是哪项安全属性？', [
        ('六类概念', '分清传播特征\n行为表现和危害目的', '多类特征可以同时出现'),
        ('勒索与损害', '限制资产使用以索取钱财', '即使数据没有泄露\n无法使用也损害可用性'),
        ('防治与恢复', '核实来源，及时更新\n做好培训与备份', '报告、隔离和处置后\n验证恢复结果'),
        ('系统组件', '进程组织资源，线程执行任务', '服务在后台运行，注册表保存配置')]),
    14: ('软件的哪些权益受到保护？', '获得使用许可，就能自由传播或确信软件安全吗？', [
        ('保护对象', '程序表达看著作权，技术方案看专利条件', '保密信息看商业秘密，来源标志看商标'),
        ('许可边界', '区分署名、修改\n复制、传播等权利', '使用范围取决于具体授权'),
        ('保护目标', '版权技术保护\n防盗版、剽窃和泄露', '软件保护还要防止\n感染、篡改和非法执行')])
}

# 图号、主章节、重点图标题、复述提示、自测题号。题号同时用于定位教材知识点。
SPECIAL = {
    'overview': (0, '全书总览 · 四个问题串起十章', '从中心任选一个问题，沿同色分支向外读，再按从上到下的顺序串讲各章。', [(1,8),(5,5),(6,14),(14,4)]),
    'fault': (2, '缺陷、失效与漏洞的关系', '程序中有缺陷却一直工作正常，这和存在安全风险矛盾吗？', [(2,1),(2,2)]),
    'model': (5, '开发模型与安全开发生命周期', '先说项目最需要解决的问题，再说明安全活动应该安排在何时。', [(5,3),(5,5),(5,6)]),
    'grades': (6, '学生可以查分，为什么不能改分？', '只核对学号能保证权限正确吗？从需求一路讲到验收，第三天再复述最后一步。', [(6,14),(7,8),(8,4),(9,5),(9,6)]),
    'levels': (6, '等级保护 · 定级与能力', '遮住表格，判断“严重危害国家安全”对应哪一级，再说出该级的能力名称。', [(6,6),(6,7),(6,8)]),
    'roles': (7, '最小授权与权限分离', '限制教师只改自己课程的成绩，能否阻止教师独自批准更正？', [(7,6),(7,7)]),
    'analysis': (9, '静态分析与动态分析', '“是否执行程序”和“是否了解内部结构”分别对应哪组分类？', [(9,7)]),
    'types': (12, '六类恶意代码的概念辨析', '先说每个名称强调的特征，再解释为什么一件事可以涉及多种类型。', [(12,2),(12,3),(12,4),(12,5)])
}


def keys(n):
    return ([f'ch{n:02}'] if n else []) + [key for key, (ch, *_) in SPECIAL.items() if ch == n]


def atlas_heading(key):
    if key not in SPECIAL:
        return (REVIEW/'knowledge'/f'{key}.md').read_text(encoding='utf-8').splitlines()[0][2:]
    return {
        'overview':'导读 · 十章之间的联系',
        'fault':'今日重点 · 如何判断一个 Bug 是否危及安全？',
        'model':'按需查阅 · 过程模型与安全活动',
        'grades':'今日重点 · 从需求到验收',
        'levels':'按需查阅 · 等保后果矩阵',
        'roles':'按需查阅 · 谁能独自办完成绩更正？',
        'analysis':'按需查阅 · 两种分析方法的证据边界',
        'types':'今日重点 · 按特征比较三组概念'
    }[key]


def label(key):
    if key in SPECIAL:
        return SPECIAL[key][1]
    return atlas_heading(key) + ' · 横向思维导图'


def topics(n):
    """读取知识库中的小节和对应题号，避免另存一份索引。"""
    name = f'ch{n:02}'
    content = (REVIEW/'knowledge'/f'{name}.md').read_text(encoding='utf-8')
    refs = re.findall(r'^## (.+)\n\n(教材 § .+)$', content, re.M)
    if len(refs) != len(MAPS[n][2]):
        raise ValueError(f'{name} 章图分支与知识点数量不符')
    return [(heading, [int(x) for x in re.findall(rf'answers/{name}\.md#q(\d+)', line)])
            for heading, line in refs]


def image(key, base=''):
    return f'![{label(key)}]({base}maps/{key}.svg)'


def recall(key, base=''):
    if key != 'overview' and key in SPECIAL:
        return ''
    hint = SPECIAL['overview'][2] if key == 'overview' else MAPS[int(key[2:])][1]
    return f'\n\n[打开原图]({base}maps/{key}.svg)　{hint}'


def target(n, q):
    return next(h for h, questions in topics(n) if q in questions)


def links(key):
    if key in SPECIAL:
        qs = SPECIAL[key][3]
    else:
        n = int(key[2:])
        qs = [(n, ids[0]) for _, ids in topics(n)]
    heads = dict.fromkeys((n, target(n, q)) for n, q in qs)
    concepts = ' · '.join(f'[{h}](knowledge/ch{n:02}.md#{h})' for n,h in heads)
    quiz = ' · '.join(f'[{n}-{q}](空白自测卷.md#ch{n:02}-q{q})' for n,q in qs)
    return f'回查　{concepts}\n\n自测　{quiz}'


def guide_maps(n):
    blocks = []
    for key in keys(n):
        name = '全书总览' if n == 0 else '本章思维导图'
        if key in SPECIAL and n:
            name = '专项图解 · ' + '、'.join(f'{i}-{q}' for i,q in SPECIAL[key][3]) + ' 题'
        blocks.append(f'<details>\n<summary>查看{name}</summary>\n\n{image(key)}{recall(key)}\n\n'
                      f'{links(key)}\n\n[在图册中复习]({ATLAS}#map-{key})\n\n</details>')
    return '\n\n'.join(blocks)


def knowledge_page(n):
    """只维护专用标记内的图解。分章标题、题号和学习笔记原样保留。"""
    name = f'ch{n:02}' if n else 'README'
    path = REVIEW/'knowledge'/f'{name}.md'
    text = re.sub(r'<!-- map:\w+ -->\n.*?\n<!-- /map -->\n\n', '', path.read_text(encoding='utf-8'), flags=re.S)
    for key in keys(n):
        if key in SPECIAL and n:
            first = next(q for i,q in SPECIAL[key][3] if i==n)
            header = '## ' + target(n,first) + '\n\n'
            pos = text.index('\n\n', text.index(header)+len(header)) + 2
        else:
            pos = text.index('## ')
        qs = SPECIAL[key][3] if key in SPECIAL else [(n, ids[0]) for _,ids in topics(n)]
        quiz = ' · '.join(f'[{i}-{q}](../空白自测卷.md#ch{i:02}-q{q})' for i,q in qs)
        block = (f'<!-- map:{key} -->\n{image(key, "../")}{recall(key, "../")}\n\n'
                 f'[图册](../{ATLAS}#map-{key})　自测　{quiz}\n<!-- /map -->\n\n')
        text = text[:pos] + block + text[pos:]
    return path, text


def atlas():
    lines = ['# 软件安全技术 · 知识图册',
             '[快捷入口](../复习快捷入口.md) · [讲义进度](期末复习讲义.md#复习进度) · [知识库](knowledge/README.md) · [考前速记](考前速记.md)',
             '总览和 10 张章图从中心向左右展开。先读彩色主题，再看同色分支。点「打开原图」可横屏放大。每天用 10～15 分钟看图，遮住图回答下方的问题，再点题号自测。',
             '## 导航', '[全书总览](#map-overview) · [第一天重点](#map-fault) · [第二天重点](#map-grades) · [第三天重点](#map-types)']
    for day, nums in DAYS.items():
        nav = ' · '.join(f'[第 {n} 章](#map-ch{n:02})' for n in nums)
        lines.append(f'**{day}**　{nav}')
    lines.append('**按需查阅**　[开发模型](#map-model) · [等保矩阵](#map-levels) · [两项授权原则](#map-roles) · [分析方法](#map-analysis)')
    for n in [0, *MAPS]:
        day = next((d for d, nums in DAYS.items() if nums[0] == n), None)
        if day:
            lines.append(f'## {day}')
        for key in keys(n):
            lines.extend([f'### {atlas_heading(key)} <a id="map-{key}"></a>', image(key)])
            if key == 'overview':
                lines.append('[知识库的四组跨章问题](knowledge/README.md#从一个问题串起几章)')
            if key in SPECIAL:
                lines.append(SPECIAL[key][2])
                lines.append(links(key))
            else:
                lines.append(f'**遮图自测**　{MAPS[n][1]}')
                rows = ['| 回查知识点 | 自测题号 |','| --- | --- |']
                for h, ids in topics(n):
                    quiz = ' · '.join(f'[{q}](空白自测卷.md#{key}-q{q})' for q in ids)
                    rows.append(f'| [{h}](knowledge/{key}.md#{h}) | {quiz} |')
                lines.append('\n'.join(rows))
            lines.append(f'[回到导航](#导航) · [打开原图](maps/{key}.svg)')
    return '\n\n'.join(lines)+'\n'

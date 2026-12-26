"""生成可离线阅读的 SVG 图解。只用标准库，无字体下载或外部脚本。"""
from html import escape
from study_maps import MAPS, REVIEW, SPECIAL

INK, MUTED, PAPER, WHITE = '#142e43', '#41586c', '#f6f8fb', '#ffffff'
TEAL = ('#00685e', '#daefe8')
BLUE = ('#254da1', '#e1ebff')
PLUM = ('#734084', '#f1e5f7')
GOLD = ('#944307', '#ffebca')
PALE = '#cad9e3'
OUT = REVIEW / 'maps'


class Sheet:
    def __init__(self, label, title, palette, desc):
        self.svg = []
        self.color, self.light = palette
        self.title, self.desc = title, desc
        self.rect(0, 0, 600, 110, INK, 0)
        self.rect(26, 22, 8, 18, '#f5ba62', 3)
        self.t(46, 39, label, 20, '#cde2eb', 600)
        self.t(25, 86, title, 33, WHITE, 700, limit=550)
        # 三个相连的节点是系列标记。
        self.path('M511 36 L540 21 L570 36', '#95bac7', 2)
        for x,y,c in [(511,36,'#9cdace'),(540,21,'#f5ba62'),(570,36,'#9cdace')]:
            self.dot(x,y,6,c)

    def rect(self,x,y,w,h,fill,r=12):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')

    def dot(self,x,y,r,c):
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    def path(self,d,c,w=3):
        self.svg.append(f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

    def t(self,x,y,text,size=24,c=INK,b=500,mid=False,limit=None):
        anchor = 'middle' if mid else 'start'
        if limit:
            units = sum(1 if ord(ch)>127 else .36 if ch in ' .il/' else .72 for ch in text)
            size = min(size, round(limit/units,1))
        self.svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{b}" fill="{c}">{escape(text)}</text>')

    def box(self,x,y,w,h,text,palette=None,size=24):
        c,bg = palette or (self.color,self.light)
        self.rect(x,y,w,h,bg)
        self.t(x+w/2,y+h/2+size*.34,text,size,c,700,True,w-12)

    def arrow(self,x,y,dx=0,dy=0,c=MUTED):
        self.path(f'M{x} {y} l{dx} {dy} '+('m-6 -7 l6 7 6 -7' if dy else 'm-7 -6 l7 6 -7 6'),c)

    def finish(self,y,tip):
        self.rect(0,y,600,64,self.light,0)
        self.t(300,y+41,tip,23,self.color,650,True,556)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="{y+64}" viewBox="0 0 600 {y+64}" lang="zh-CN">\n'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>\n'
                '<g font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">\n'
                f'<rect width="600" height="{y+64}" fill="{PAPER}"/>\n' +
                '\n'.join(self.svg) + '\n</g>\n</svg>\n')


# 横向导图的第一层用颜色区分，第二层用同色曲线和下划线延伸。
# 每组依次为主枝、浅底和前景色。相邻位置避免使用相似的颜色。
BRANCHES = [
    ('#3176db', '#e2eeff', '#194f9e'),
    ('#009883', '#d8f5ed', '#006859'),
    ('#e6851b', '#fff0d7', '#944800'),
    ('#8855ce', '#efe6ff', '#6434a0'),
    ('#dc5269', '#ffe6ed', '#a12c4b'),
    ('#2394b7', '#dcf4fa', '#126180'),
]


def units(text):
    """以全角字为单位估算宽度，给 SVG 阅读器替换中文字体留出余量。"""
    return sum(1 if ord(ch)>127 else .32 if ch in ' .il/' else .73 for ch in text)


def leaf_lines(text):
    if '\n' in text:
        return text.splitlines()
    if units(text) <= 12:
        return [text]
    # 优先从分句之间换行，避免切开专业名词和英文缩写。
    cuts = [i for i, ch in enumerate(text) if ch in '，：' and i>0]
    if cuts:
        k = min(cuts, key=lambda i:max(units(text[:i]), units(text[i+1:])))
        if max(units(text[:k]), units(text[k+1:])) <= 13:
            return [text[:k] + ('：' if text[k]=='：' else ''), text[k+1:]]
    return [text]


class MindMap:
    """以中心为原点，按左右方向镜像连线，中文字始终从左向右阅读。"""
    def __init__(self, title, desc, height, width):
        self.parts = []
        self.title = title
        self.desc = desc
        self.w, self.h = width, height
        self.cx, self.cy = width//2, height//2

    def text(self, x, y, value, size, color=INK, weight=500, align='middle'):
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" '
                          f'font-size="{size}" font-weight="{weight}" fill="{color}">{escape(value)}</text>')

    def rect(self, x, y, width, height, radius, fill):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
                          f'rx="{radius}" fill="{fill}"/>')

    def line(self, path, color, width):
        self.parts.append(f'<path d="{path}" stroke="{color}" stroke-width="{width}" '
                          'stroke-linecap="round" fill="none"/>')

    def root(self, label, lines):
        x,y = self.cx,self.cy
        h = 106 if len(lines)==1 else 152
        self.rect(x-117,y-h//2,234,h,23,'#172e50')
        self.text(x,y-h//2+34,label,19,'#b9daf9',600)
        for j,line in enumerate(lines):
            self.text(x,y+27+(j-(len(lines)-1)/2)*46,line,
                      min(31,round(207/units(line),1)),WHITE,700)

    def branch(self, side, y, label, palette, leaves, overview=False):
        color, pale, dark = palette
        x, cy = self.cx, self.cy
        # 从中心主题左右两侧平滑延伸到一级主题。
        a, b = x+side*100, x+side*(204 if overview else 196)
        offset = round((y-cy)*.13)
        self.line(f'M{a} {cy+offset} C{a+side*62} {cy+offset} {b-side*72} {y} {b} {y}',color,7)
        w = 198 if overview else 152
        outer = b + side*w
        junction = outer + side*46
        gap = 84 if overview else 96
        for j,leaf in enumerate(leaves):
            row = y+int((j-(len(leaves)-1)/2)*gap)
            base = row+37
            self.line(f'M{outer} {y} C{outer+side*28} {y} {junction-side*23} {base} {junction} {base}',color,2.6)
            align = 'start' if side==1 else 'end'
            tx = junction+side*8
            if overview:
                number, name, prompt = leaf
                self.text(tx,row-8,f'第 {number} 章 · {name}',24,dark,650,align)
                self.text(tx,row+23,prompt,21,INK,500,align)
                span = 260
            else:
                lines = leaf_lines(leaf)
                longest = max(map(units,lines))
                available = min(tx, self.w-tx)-26
                size = min(24,round(available/longest,1))
                span = min(available+10, round(longest*size)+18)
                for k,line in enumerate(lines):
                    self.text(tx,row+27-(len(lines)-1-k)*34,line,size,INK,500,align)
            self.line(f'M{junction} {base} h{side*span}',color,2.2)
        h=90 if overview else 62
        self.rect(min(b,outer),y-h//2,w,h,16,pale)
        for i,line in enumerate(label):
            self.text((b+outer)//2, y+9+(i-(len(label)-1)/2)*35,line,25,dark,700)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" xml:lang="zh-CN">\n'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>\n'
                '<rect width="100%" height="100%" fill="#ffffff"/>\n'
                '<g font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">\n'
                + '\n'.join(self.parts) + '\n</g>\n</svg>\n')


def chapter(n):
    question,hint,branches = MAPS[n]
    text = (REVIEW / f'ch{n:02}.md').read_text(encoding='utf-8')
    topic = next(line for line in text.splitlines() if line.startswith('# ')).split('　')[-1]
    split = (len(branches)+1)//2
    m = MindMap(topic,question+' '+hint, 714 if split==3 else 546, width=1432)
    # 左侧从上到下，再到右侧。三分支章节让较长的末支独占一侧。
    for side,group,first in [(-1,branches[:split],0),(1,branches[split:],split)]:
        for i,(label,one,two) in enumerate(group):
            step = 230 if len(group)==3 else 272
            y = m.cy + int(step*(i-(len(group)-1)/2))
            m.branch(side,y,[label],BRANCHES[first+i],[one,two])
    root = topic.replace('系统典型', '系统\n典型').splitlines()
    m.root(f'第 {n:02} 章', root)
    return m.svg()


def overview():
    m = MindMap(*SPECIAL['overview'], 786, width=1510)
    routes=[
        (-1,205,['缺陷何时','影响安全？'],[(1,'保护目标','哪项属性受损？'),(2,'缺陷性质','是否有安全后果？'),
                                  (3,'容量边界','可用空间有多大？'),(8,'编码约束','怎样确保写入合规？')]),
        (1,205,['学生能查分','为何不能改分？'],[(6,'明确需求','谁能查看哪条记录？'),(7,'权限设计','权限由谁判断？'),
                                  (8,'落实规则','操作前核对什么？'),(9,'验证效果','行为符合要求吗？')]),
        (-1,601,['交付以后','还要做什么？'],[(5,'发布与响应','如何安排后续响应？'),(2,'修复与披露','怎样通知用户更新？'),
                                  (12,'防治与恢复','业务能否恢复？')]),
        (1,601,['有使用许可','就一定安全吗？'],[(14,'许可边界','哪些行为获得授权？'),(14,'版权保护','保护谁的权益？'),
                                  (1,'整体安全','还要保护哪些资产？')])]
    for i,(side,y,label,leaves) in enumerate(routes):
        m.branch(side,y,label,BRANCHES[i],leaves,overview=True)
    m.root('全书总览',['软件安全技术'])
    return m.svg()


def canvas(key,sub,palette):
    title,hint = SPECIAL[key]
    return Sheet(sub,title,palette,hint)


def fault():
    s=canvas('fault','第 02 章    /    概念辨析',TEAL)
    s.box(146,130,308,58,'错误 · 人做错了判断')
    s.arrow(300,195,0,37)
    s.t(320,221,'可能留下',21,MUTED)
    s.box(89,240,422,60,'缺陷 · 问题留在产品中', (WHITE,INK),26)
    s.path('M300 300 V325 H157 V350 M300 325 H443 V350',MUTED)
    for x,pal,label in [(157,TEAL,'看运行结果'),(443,GOLD,'看安全影响')]:
        s.box(x-132,349,264,53,label,pal)
    s.t(157,444,'特定条件下被触发',23,mid=True)
    s.arrow(157,459,0,31)
    s.box(26,500,262,56,'故障 · 运行异常',TEAL)
    s.arrow(157,566,0,39)
    s.t(170,595,'可能导致',21,MUTED)
    s.box(26,616,262,56,'失效 · 功能未达要求',TEAL)
    s.t(443,445,'在具体环境中',23,mid=True)
    s.t(443,483,'弱点可被利用',23,mid=True)
    s.t(443,521,'并能损害安全属性',23,mid=True)
    s.arrow(443,541,0,64)
    s.box(312,616,262,56,'漏洞 · 存在安全风险',GOLD)
    return s.finish(698,'缺陷可能长期未触发。判断漏洞还要看安全后果。')


def model():
    s=canvas('model','第 05 章    /    过程与模型',TEAL)
    s.t(26,155,'先问：项目最需要解决什么？',26,INK,700)
    for i,(a,b) in enumerate([('需求稳定，按阶段验收','瀑布模型'),('需求模糊，先收集反馈','快速原型'),
                               ('希望分批交付可用功能','增量模型'),('每轮都要先评估风险','螺旋模型')]):
        y=175+65*i
        s.t(30,y+35,a)
        s.arrow(307,y+26,56)
        s.box(387,y,184,51,b)
    s.t(26,478,'再问：何时开展安全活动？',26,INK,700)
    s.rect(22,498,556,120,WHITE)
    s.t(40,535,'经典 SDL',25,s.color,700)
    s.t(40,573,'培训 → 需求 → 设计 → 实施')
    s.t(40,605,'→ 验证 → 发布 → 响应')
    s.rect(22,629,556,127,WHITE)
    s.t(40,667,'敏捷 SDL',25,s.color,700)
    s.t(40,703,'项目初期完成板载型要求，每轮落实必做项。',23)
    s.t(40,739,'存储桶型要求按计划轮换。',23)
    return s.finish(775,'经典 SDL 在瀑布各阶段加入安全活动，并向两端延伸。')


def grades():
    s=canvas('grades','第 06–09 章    /    成绩系统案例',BLUE)
    for i,(num,label,focus,a,b) in enumerate([
            ('06','需求','写出可验收的规则','学生只能查自己的成绩。','学生没有改分权限。'),
            ('07','设计','确定谁来执行规则','认证确认身份，授权判断能否操作。','让查询和改分都经过权限检查。'),
            ('08','编码','让每次操作受约束','查询时核对记录的归属。','对未获授权的修改请求，默认拒绝。'),
            ('09','测试','对照规则核对结果','本人查分应允许，读取他人成绩应拒绝。','学生改分应拒绝，已有记录保持不变。')]):
        y=132+i*150
        if i<3:
            s.arrow(65,y+80,0,60,BLUE[0])
        s.dot(65,y+43,34,BLUE[0])
        s.t(65,y+52,num,27,WHITE,700,True)
        s.rect(120,y,460,130,WHITE)
        s.t(136,y+35,label+'  /  '+focus,25,BLUE[0],700)
        s.t(136,y+77,a,23,limit=425)
        s.t(136,y+111,b,23,limit=425)
    return s.finish(738,'认证通过只说明“是谁”，授权才决定“能做什么”。')


def levels():
    s=canvas('levels','第 06 章    /    教材第 145–148 页',BLUE)
    s.t(25,155,'定级时，看谁受损、损害有多重',26,INK,700)
    for i,label in enumerate(['一般','严重','特别严重']):
        s.t(277+i*118,207,label,23,MUTED,600,True)
    shades=['#e5f1fb','#beddf4','#85b8e3','#396bb1','#1e4077']
    for i,labels in enumerate([['公民、法人等','合法权益'],['社会秩序与','公共利益'],['国家安全']]):
        y=226+i*84
        for j,label in enumerate(labels):
            s.t(24,y+46-15*(len(labels)-1)+30*j,label,23)
        for j in range(3):
            k=i+j
            s.box(221+j*118,y,112,76,'一二三四五'[k]+'级',(WHITE if k>2 else INK,shades[k]),26)
    s.t(24,530,'保护能力分五级，逐级加强',26,INK,700)
    for i,(name,role) in enumerate([('用户自主','鉴别身份，自主控制访问'),('系统审计','记录行为，追溯责任'),('安全标记','依标记实施强制访问控制'),('结构化','强化隔离和接口控制'),('访问验证','访问监控机制须可验证')]):
        y=551+54*i
        s.box(24,y,187,46,'一二三四五'[i]+' · '+name,BLUE,23)
        s.t(239,y+32,role,23)
    return s.finish(839,'例：国家安全 × 严重损害 → 四级 → 结构化保护。')


def roles():
    s=canvas('roles','第 07 章    /    同一场景，两项原则',BLUE)
    s.t(24,158,'最小授权 · 每个人能做多少？',27,BLUE[0],700)
    s.box(26,186,548,60,'教师拥有成绩录入权限')
    for j,(name,key) in enumerate([('对象','所授课程'),('操作','录入成绩'),('时间','录入期内')]):
        x=30+j*185
        s.arrow(x+84,253,0,33)
        s.rect(x,295,170,89,WHITE)
        s.t(x+85,328,name,22,MUTED,550,True)
        s.t(x+85,366,key,25,BLUE[0],700,True)
    s.path('M24 420 H576',PALE,2)
    s.t(24,477,'权限分离 · 一个人能办完吗？',27,PLUM[0],700)
    for j,(role,action) in enumerate([('任课教师','申请更正'),('独立审批人','复核并决定')]):
        x=25+j*327
        s.rect(x,514,222,117,PLUM[1])
        s.t(x+111,557,role,23,PLUM[0],550,True)
        s.t(x+111,601,action,27,PLUM[0],700,True)
    s.arrow(258,574,82,0,PLUM[0])
    s.t(300,684,'申请人不得批准自己的成绩更正申请。',24,mid=True)
    return s.finish(721,'可以同时限制单人的权限范围，并让关键步骤相互制约。')


def pairs(key,sub,palette,rows,tip):
    s=canvas(key,sub,palette)
    for i,(axis,left,right) in enumerate(rows):
        y=127+i*192
        s.t(300,y+27,axis,25,INK,700,True)
        for x,pal,data in [(20,palette,left),(308,GOLD,right)]:
            s.rect(x,y+47,272,130,pal[1])
            s.t(x+136,y+84,data[0],25,pal[0],700,True,256)
            for j,line in enumerate(data[1:]):
                s.t(x+136,y+122+j*32,line,23,INK,500,True,252)
    return s.finish(137+len(rows)*192,tip)


def analysis():
    return pairs('analysis','第 09 章    /    两种证据来源',PLUM,[
        ('是否执行被分析的程序？',('静态分析','不运行程序','检查代码与结构'),('动态分析','运行程序','观察实际行为')),
        ('成绩系统中能看到什么？',('看规则','判断代码中的条件','是否符合约定'),('看结果','观察一次成绩查询','返回的实际记录')),
        ('结论有什么边界？',('规则与模型','报告需要复核','可能误报或漏报'),('环境与覆盖范围','只反映已运行情形','未覆盖的情况仍未知'))],
        '白盒与黑盒的划分看是否使用内部结构信息。')


def types():
    return pairs('types','第 12 章    /    按主要特征对照',PLUM,[
        ('传播时是否依附宿主？',('病毒','通常依附宿主','可影响文件完整性'),('蠕虫','可独立运行和扩散','可影响网络可用性')),
        ('名称强调哪种行为？',('木马','表面功能与真实','意图不一致'),('后门','存在未经正常授权','的访问途径')),
        ('哪方面受到损害？',('Rootkit','系统状态的可信性','受到损害'),('勒索软件','限制资产使用','以此索取钱财'))],
        '特征可能重叠。防护要重视可信来源、更新和恢复。')


def drawings():
    images = {f'ch{n:02}':chapter(n) for n in MAPS}
    for render in (overview, fault, model, grades, levels, roles, analysis, types):
        images[render.__name__] = render()
    return images


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for key, svg in drawings().items():
        (OUT/f'{key}.svg').write_text(svg, encoding='utf-8')

"""根据模板结构生成实验二报告 docx（精修版）

改进点：
- 全文字体/字号/段落与行距统一规范（仿模板：标题黑体；正文宋体小四；代码 Consolas 五号）
- 代码用带底纹的"代码块"段落（边框 + 灰色底纹）
- 图片居中插入，下方附带"图 N  说明"题注，居中
- 接口表/信息表使用 Word 表格
- 行距 1.5；首行缩进 2 字符
- 严格遵循模板章节：实验信息表 + 一/二/三/四 节
"""
import os
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

STUDENT_ID = os.environ.get("STUDENT_ID", "<your-id>")
STUDENT_NAME = os.environ.get("STUDENT_NAME", "<your-name>")

EXP_DIR = Path(__file__).parent
OUT = EXP_DIR.parent / "实验二：网络流量采集.docx"

doc = Document()

# 页面边距
section = doc.sections[0]
section.top_margin = Cm(2.54)
section.bottom_margin = Cm(2.54)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.5)

# 全局 Normal 样式
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(12)  # 小四
normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE


def _set_cn(run, font_cn='宋体', font_en='Times New Roman'):
    run.font.name = font_en
    run.element.rPr.rFonts.set(qn('w:eastAsia'), font_cn)


def add_title(text, size=22, bold=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    _set_cn(r, '黑体', 'Times New Roman')


def add_h1(text):
    """一级标题：三号黑体加粗，左对齐。"""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(15)  # 小三
    _set_cn(r, '黑体', 'Times New Roman')


def add_h2(text):
    """二级标题：四号黑体。"""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)  # 介于小三与小四
    _set_cn(r, '黑体', 'Times New Roman')


def add_para(text, indent=True, bold=False):
    """正文：宋体小四，行距 1.5，首行缩进 2 字符。"""
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)  # 2 字符缩进
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    r.font.size = Pt(12)
    r.bold = bold
    _set_cn(r, '宋体', 'Times New Roman')
    return p


def _shade_and_border(paragraph, fill='F2F2F2'):
    """给段落加灰色底纹和细边框，模拟代码块。"""
    pPr = paragraph._p.get_or_add_pPr()
    # 底纹
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    pPr.append(shd)
    # 边框
    pBdr = OxmlElement('w:pBdr')
    for edge in ('top', 'left', 'bottom', 'right'):
        b = OxmlElement(f'w:{edge}')
        b.set(qn('w:val'), 'single')
        b.set(qn('w:sz'), '4')
        b.set(qn('w:space'), '4')
        b.set(qn('w:color'), 'BFBFBF')
        pBdr.append(b)
    pPr.append(pBdr)


def add_code(text, lang_hint=None):
    """代码块：Consolas 五号，灰底带边框，整段一个段落（每行用换行符 \\n）。"""
    text = text.rstrip('\n')
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.right_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.first_line_indent = Cm(0)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if i:
            p.add_run().add_break()
        r = p.add_run(line)
        r.font.name = 'Consolas'
        r.font.size = Pt(10.5)  # 五号
        r.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)
        _set_cn(r, 'Consolas', 'Consolas')
    _shade_and_border(p)


_FIG_NO = 0


def add_figure(image_path, caption, width_cm=14.5):
    """插入图片 + 居中题注。"""
    global _FIG_NO
    _FIG_NO += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run()
    r.add_picture(str(image_path), width=Cm(width_cm))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_before = Pt(0)
    cp.paragraph_format.space_after = Pt(8)
    cp.paragraph_format.first_line_indent = Cm(0)
    cr = cp.add_run(f'图 {_FIG_NO}  {caption}')
    cr.bold = True
    cr.font.size = Pt(10.5)
    _set_cn(cr, '宋体', 'Times New Roman')


# =========================================================
#  封面/标题区
# =========================================================
add_title('《网络测量与行为分析》', 20)
add_title('研究生实验报告', 20)
add_title('2025－2026 学年第二学期', 14, bold=False)

# 信息表
table = doc.add_table(rows=3, cols=4)
table.style = 'Table Grid'
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = [
    ('实验名称', '网络流量采集',    '学号',  STUDENT_ID),
    ('姓名',    STUDENT_NAME,          '年级',  '2025 级研究生'),
    ('专业',    '计算机科学与技术',  '成绩',  ''),
]
widths = [Cm(2.6), Cm(5.0), Cm(2.2), Cm(5.0)]
for r_idx, row in enumerate(info):
    for c_idx, val in enumerate(row):
        cell = table.rows[r_idx].cells[c_idx]
        cell.width = widths[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.text = ''
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        run = para.add_run(val)
        run.font.size = Pt(12)
        if c_idx % 2 == 0:
            run.bold = True
        _set_cn(run, '宋体', 'Times New Roman')

doc.add_paragraph()

# =========================================================
#  一、实验目的
# =========================================================
add_h1('一、实验目的')
add_para('本实验目的是通过 Python + scapy 完成一套从网卡选择、过滤规则配置、抓包数量限制、'
         '关键字段输出到 pcap 文件保存的完整流量采集流程，并能够使用 Wireshark 复核结果。'
         '具体包括以下三方面：')
add_para('（1）掌握实时网络抓包程序的开发流程，实现对网络设备/接口、过滤规则与抓包数量的可控数据捕获。')
add_para('（2）学习网络接口参数的获取、BPF 过滤器的配置以及数据包保存的方法，'
         '理解 BPF 过滤（libpcap 内核态）与 Python 层 lfilter 过滤的区别与适用场景。')
add_para('（3）理解 BPF（Berkeley Packet Filter）规则的语法及典型应用，'
         '熟练掌握 host / src / dst、port、tcp / udp、and / or / not 等关键字的常用组合方式。')
add_para('实验目标（均须完成）：')
add_para('① 获取并打印本机所有网络接口的可展示信息（接口名、MAC、IPv4/IPv6 地址、子网掩码等）；')
add_para('② 采集与特定 IP（源或目的）相关的数据包，保存为 host.pcap，输出前 10 个数据包的端口号；')
add_para('③ 采集源/目的端口为 80 的数据包，保存为 port80.pcap，输出前 10 个数据包的端口号；')
add_para('④ 采集 10 个 TCP 数据包，保存为 tcp10.pcap，输出每个数据包的长度与协议。')

# =========================================================
#  二、实验环境
# =========================================================
add_h1('二、实验环境')
add_para('硬件环境：x86_64 主机一台，板载有线网卡 enp3s0（厂商 ASUSTekCOMPU，'
         'MAC 10:7c:61:70:23:67，IPv4 10.26.78.79/19，网关 10.26.95.254）。')
add_para('操作系统：Arch Linux（Linux 内核 6.x，Wayland 桌面）。')
add_para('编程语言：Python 3.12.13。')
add_para('Python 依赖库：scapy 2.7.0（抓包/协议解析核心库）、netifaces 0.11.0（接口参数读取）、'
         'python-docx 1.2.0（自动生成本报告）。')
add_para('包与虚拟环境管理：uv 0.11.7。在实验目录 exp2/ 下创建独立虚拟环境 .venv，'
         '所有依赖均隔离于该环境，不污染系统 Python。')
add_para('权限处理：使用 Linux capabilities 给虚拟环境的 python 解释器赋予抓包能力，'
         '执行命令 sudo setcap cap_net_raw,cap_net_admin=eip 后即可在普通用户下完成抓包，'
         '避免长期 sudo 带来的权限放大风险。')
add_para('辅助工具：Wireshark 4.x，用于人工复核 pcap 文件；scapy.rdpcap 用于程序化复核。')

# =========================================================
#  三、实验步骤
# =========================================================
add_h1('三、实验步骤')

add_h2('1. 创建实验工作目录与虚拟环境')
add_para('在用户家目录的 Experiment 下新建 exp2 子目录，并使用 uv 初始化虚拟环境，'
         '一次性安装 scapy 与 netifaces 两个依赖：')
add_code('''mkdir -p ~/Experiment/exp2 && cd ~/Experiment/exp2
uv init --python 3.12 .
uv add scapy netifaces''')

add_h2('2. 为 Python 解释器赋予抓包能力')
add_para('Linux 抓取链路层数据包需要 CAP_NET_RAW 与 CAP_NET_ADMIN 权限。'
         '为避免每次运行脚本都使用 sudo，本实验对虚拟环境的 python 二进制设置 capabilities：')
add_code('sudo setcap cap_net_raw,cap_net_admin=eip $(readlink -f .venv/bin/python)')

add_h2('3. 编写抓包脚本 capture.py')
add_para('脚本将四个目标整合为一个文件，通过命令行参数 --task {1,2,3,4,all} 选择要执行的任务，'
         '通过 --iface / --ip / --count 控制抓包接口、目标 IP 与抓包数量。核心代码片段如下：')
add_code('''from scapy.all import sniff, wrpcap, get_if_list, conf, IP, TCP, UDP
import netifaces

# 目标(1)  接口枚举
for iface in get_if_list():
    addrs = netifaces.ifaddresses(iface)
    mac  = addrs.get(netifaces.AF_LINK, [{}])[0].get('addr')
    ipv4 = addrs.get(netifaces.AF_INET, [{}])[0].get('addr')
    mask = addrs.get(netifaces.AF_INET, [{}])[0].get('netmask')
    print(iface, mac, ipv4, mask)
print(conf.ifaces)         # scapy 的接口表（含描述）

# 目标(2)  按 host 过滤
pkts = sniff(iface="enp3s0",
             filter=f"host {target_ip}",
             count=12, promisc=True)
wrpcap("host.pcap", pkts)

# 目标(3)  按端口 80 过滤
pkts = sniff(iface="Mihomo",
             filter="tcp port 80 or udp port 80",
             count=15, promisc=True)
wrpcap("port80.pcap", pkts)

# 目标(4)  抓 10 个 TCP 包，并打印长度/协议
pkts = sniff(iface="enp3s0", filter="tcp", count=10, promisc=True)
wrpcap("tcp10.pcap", pkts)
for p in pkts:
    print(len(p), "字节", p.summary())''')

add_h2('4. 依次执行四个子任务并产生流量')
add_para('在第一个终端运行抓包脚本（后台），在第二个终端使用 ping/curl 产生对应类型的流量，'
         '使脚本能够采集到足够数量的数据包：')
add_code('''# 目标(1) 列出接口
.venv/bin/python capture.py --task 1

# 目标(2) 抓与本机直连的网关 (10.26.95.254) 之间的数据包
.venv/bin/python capture.py --task 2 --iface enp3s0 --ip 10.26.95.254 --count 12 &
ping -c 6 -i 0.3 10.26.95.254          # 产生 ICMP 流量

# 目标(3) 抓 80 端口流量
# （本机使用 Mihomo TUN 代理，HTTP 在 Mihomo 接口上以明文形式出现）
.venv/bin/python capture.py --task 3 --iface Mihomo --count 15 &
curl -s http://example.com http://neverssl.com   # 产生 HTTP 流量

# 目标(4) 抓 10 个任意 TCP 包
.venv/bin/python capture.py --task 4 --iface enp3s0 &
curl -s https://www.archlinux.org      # 产生 TCP/HTTPS 流量''')

add_h2('5. 使用 Wireshark 复核')
add_para('分别用 Wireshark 打开三个 pcap 文件，按列查看 Source / Destination / Protocol / Length / Info，'
         '验证过滤条件是否被严格满足：')
add_code('''wireshark host.pcap
wireshark port80.pcap
wireshark tcp10.pcap''')

# =========================================================
#  四、实验结果
# =========================================================
add_h1('四、实验结果')

add_h2('（1）目标 ①：列出网络接口及其参数')
add_para('运行 python capture.py --task 1 输出（节选 7 个接口）：')
task1_log = (EXP_DIR / 'task1.log').read_text()
add_code(task1_log[:2200].rstrip())
add_para('共枚举到 lo / enp3s0 / wlp4s0 / docker0 / veth8d174d8 / veth06f531a / Mihomo 七个接口。'
         '其中 enp3s0 为本机有线网卡（IPv4 10.26.78.79/19）；'
         'Mihomo 为本机 Clash Meta TUN 接口（198.18.0.1/30），'
         'docker0 与 veth* 由 Docker 创建。后续抓包根据流量类型选择不同接口。')

add_h2('（2）目标 ②：host.pcap')
add_para('过滤规则 host 10.26.95.254，抓取 12 个数据包，全部为本机 ↔ 网关之间的 ICMP 报文。'
         '脚本输出的前 10 个数据包端口/地址信息：')
add_code('''>>> host.pcap：前 10 个数据包的端口信息
  [ 1] Raw  10.26.78.79:-    ->  10.26.95.254:-
  [ 2] Raw  10.26.95.254:-   ->  10.26.78.79:-
  [ 3] Raw  10.26.78.79:-    ->  10.26.95.254:-
  [ 4] Raw  10.26.95.254:-   ->  10.26.78.79:-
  [ 5] Raw  10.26.78.79:-    ->  10.26.95.254:-
  [ 6] Raw  10.26.95.254:-   ->  10.26.78.79:-
  [ 7] Raw  10.26.78.79:-    ->  10.26.95.254:-
  [ 8] Raw  10.26.95.254:-   ->  10.26.78.79:-
  [ 9] Raw  10.26.78.79:-    ->  10.26.95.254:-
  [10] Raw  10.26.95.254:-   ->  10.26.78.79:-''')
add_para('因为捕获到的均为 ICMP 报文（无 TCP/UDP 端口字段），脚本将 sport/dport 显示为 "-"。'
         '使用 scapy.rdpcap 进一步复核，全部 12 个数据包均为 ICMP echo-request / echo-reply 配对，'
         '源/目的 IP 严格满足 BPF 过滤条件。Wireshark 复核结果如下：')
add_figure(EXP_DIR / 'host.jpg',
           '目标 ②  Wireshark 打开 host.pcap，12 个 ICMP 报文，源/目的 IP 仅出现在 10.26.78.79 ↔ 10.26.95.254 之间')

add_h2('（3）目标 ③：port80.pcap')
add_para('过滤规则 tcp port 80 or udp port 80，抓取 15 个 TCP 数据包，'
         '全部源端口或目的端口为 80。脚本输出的前 10 个数据包端口信息：')
add_code('''>>> port80.pcap：前 10 个数据包的端口信息
  [ 1] TCP  198.18.0.1:53732   ->  198.18.0.122:80
  [ 2] TCP  198.18.0.122:80    ->  198.18.0.1:53732
  [ 3] TCP  198.18.0.1:53732   ->  198.18.0.122:80
  [ 4] TCP  198.18.0.1:53732   ->  198.18.0.122:80
  [ 5] TCP  198.18.0.122:80    ->  198.18.0.1:53732
  [ 6] TCP  198.18.0.122:80    ->  198.18.0.1:53732
  [ 7] TCP  198.18.0.1:53732   ->  198.18.0.122:80
  [ 8] TCP  198.18.0.122:80    ->  198.18.0.1:53732
  [ 9] TCP  198.18.0.1:53732   ->  198.18.0.122:80
  [10] TCP  198.18.0.1:53732   ->  198.18.0.122:80''')
add_para('所有数据包的 sport 或 dport 均为 80，符合 BPF 过滤条件。'
         '注：198.18.0.0/15 为本机 Mihomo TUN 代理为域名分配的"假 IP"，'
         '因此抓包接口必须选择 Mihomo，才能在 TUN 入口处看到原始的明文 HTTP 报文；'
         '若在 enp3s0 上抓包，看到的将是已经被代理客户端加密并转发到代理服务器的数据，端口不再是 80。'
         'Wireshark 复核结果如下：')
add_figure(EXP_DIR / 'port80.jpg',
           '目标 ③  Wireshark 打开 port80.pcap，15 个 TCP 报文，端口列均为 80（http）')

add_h2('（4）目标 ④：tcp10.pcap')
add_para('过滤规则 tcp，count=10。脚本输出的每个数据包的长度与协议：')
add_code('''>>> 数据包长度与协议：
  [ 1] 长度=  66 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:59776 > 8.219.184.85:443  A
  [ 2] 长度=  66 字节  协议=TCP  Ether/IP/TCP 8.219.184.85:443  > 10.26.78.79:59776 A
  [ 3] 长度=  74 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48080 > 8.219.184.85:443  S
  [ 4] 长度=  74 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48084 > 8.219.184.85:443  S
  [ 5] 长度=  74 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48092 > 8.219.184.85:443  S
  [ 6] 长度=  74 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48094 > 8.219.184.85:443  S
  [ 7] 长度=  74 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48096 > 8.219.184.85:443  S
  [ 8] 长度=  74 字节  协议=TCP  Ether/IP/TCP 8.219.184.85:443  > 10.26.78.79:48080 SA
  [ 9] 长度=  66 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48080 > 8.219.184.85:443  A
  [10] 长度=1593 字节  协议=TCP  Ether/IP/TCP 10.26.78.79:48080 > 8.219.184.85:443  PA / Raw''')
add_para('可以清晰地看到 SYN（第 3 个包）→ SYN-ACK（第 8 个包）→ ACK（第 9 个包）的 TCP 三次握手，'
         '紧接着第 10 个 PSH+ACK 报文为 TLS ClientHello（长度 1593 字节）。所有 10 个数据包的 IP 协议字段均为 6（TCP），'
         '与 BPF 过滤条件 "tcp" 完全一致。Wireshark 复核结果如下：')
add_figure(EXP_DIR / 'tcp10.jpg',
           '目标 ④  Wireshark 打开 tcp10.pcap，10 个 TCP 报文，可见三次握手与 TLS 数据传输')

add_h2('（5）实验小结')
add_para('本实验完整实现了实验目标 ①～④，使用 scapy + netifaces + BPF 过滤规则完成了：'
         '网络接口枚举、按 host 过滤抓包、按端口过滤抓包、按协议过滤抓包，并将结果写入 pcap 文件，'
         '通过 Wireshark 与 scapy.rdpcap 双重复核全部通过。过程中获得以下经验：')
add_para('a) BPF 过滤在内核态执行，性能远高于 Python 层 lfilter，应优先使用，'
         '尤其在高速链路或大流量场景下；lfilter 仅适合需要复杂 Python 逻辑判断时使用。')
add_para('b) 在使用 TUN 代理（如 Mihomo / Clash）的环境下，抓包接口必须根据流量真正经过的接口选择，'
         '否则可能漏掉关键的应用层流量或只能采集到加密后的代理隧道流量。')
add_para('c) 借助 Linux capabilities 可以在不长期使用 sudo 的前提下完成抓包，'
         '既保证了开发调试的便利性，又遵循了最小权限原则。')

doc.save(OUT)
print(f"已生成: {OUT}")

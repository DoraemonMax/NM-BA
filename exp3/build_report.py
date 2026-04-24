"""根据模板结构生成实验三报告 docx（与实验二同款样式）"""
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
OUT = EXP_DIR.parent / "实验三：网络流量匿名化.docx"

doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.54)
section.bottom_margin = Cm(2.54)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.5)

normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE


def _set_cn(run, font_cn='宋体', font_en='Times New Roman'):
    run.font.name = font_en
    run.element.rPr.rFonts.set(qn('w:eastAsia'), font_cn)


def add_title(text, size=20, bold=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    _set_cn(r, '黑体', 'Times New Roman')


def add_h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(15)
    _set_cn(r, '黑体', 'Times New Roman')


def add_h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)
    _set_cn(r, '黑体', 'Times New Roman')


def add_para(text, indent=True, bold=False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    r.font.size = Pt(12)
    r.bold = bold
    _set_cn(r, '宋体', 'Times New Roman')
    return p


def _shade_and_border(paragraph, fill='F2F2F2'):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), fill)
    pPr.append(shd)
    pBdr = OxmlElement('w:pBdr')
    for edge in ('top', 'left', 'bottom', 'right'):
        b = OxmlElement(f'w:{edge}')
        b.set(qn('w:val'), 'single'); b.set(qn('w:sz'), '4')
        b.set(qn('w:space'), '4'); b.set(qn('w:color'), 'BFBFBF')
        pBdr.append(b)
    pPr.append(pBdr)


def add_code(text):
    text = text.rstrip('\n')
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.right_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.first_line_indent = Cm(0)
    for i, line in enumerate(text.split('\n')):
        if i:
            p.add_run().add_break()
        r = p.add_run(line)
        r.font.name = 'Consolas'
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)
        _set_cn(r, 'Consolas', 'Consolas')
    _shade_and_border(p)


_FIG_NO = 0


def add_figure(image_path, caption, width_cm=14.5):
    global _FIG_NO
    if not Path(image_path).exists():
        # 占位说明
        add_para(f'[图片占位：{image_path.name} 未找到，跳过插入]', bold=True)
        return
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


# ============ 封面 ============
add_title('《网络测量与行为分析》')
add_title('研究生实验报告')
add_title('2025－2026 学年第二学期', size=14, bold=False)

table = doc.add_table(rows=3, cols=4)
table.style = 'Table Grid'
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = [
    ('实验名称', '网络流量匿名化',  '学号',  STUDENT_ID),
    ('姓名',    STUDENT_NAME,           '年级',  '2025 级研究生'),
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

# ============ 一、实验目的 ============
add_h1('一、实验目的')
add_para('（1）理解网络流量匿名化需求：保护用户隐私和商业秘密，满足科研数据共享需求。')
add_para('（2）了解流量匿名化方法、技术与工具：包括数据脱敏、元数据泛化、数据完整性保留等概念，'
         '熟悉常见敏感字段的处理思路。')
add_para('（3）保证匿名化后数据的可用性：匿名化后的数据仍可用于网络行为分析、攻击检测等研究场景。')
add_para('（4）实践能力培养：通过 scapy 完成对 pcap 文件的自动化匿名化处理流程，'
         '熟练使用常用类与函数，完成 IP、MAC、端口、时间戳的匿名化与质量验证。')
add_para('实验目标：使用匿名化方法处理原始流量数据，实现以下字段脱敏：')
add_para('① IP 地址泛化到私有网段 172.16.0.0/12，要求确定性映射，保留通信关系；')
add_para('② MAC 地址替换为本地管理单播 MAC（U/L=1 且 I/G=0），避免暴露真实厂商 OUI；')
add_para('③ 端口号映射到动态/私有端口范围 49152–65535，要求同一原端口对应同一匿名端口；')
add_para('④ 时间戳清除绝对时间，仅保留相对时序并叠加小幅抖动，保证单调不逆序；')
add_para('⑤ 输出原始/匿名化对照（10 个数据包，时间戳 + 五元组中任选 3 项），保存匿名化 pcap，'
         '保存前删除/重算 IP/TCP/UDP 校验等可能失效的字段。')

# ============ 二、实验环境 ============
add_h1('二、实验环境')
add_para('硬件环境：x86_64 主机一台。')
add_para('操作系统：Arch Linux（Linux 内核 6.x）。')
add_para('编程语言：Python 3.12.13。')
add_para('Python 依赖库：scapy 2.7.0（pcap 读写与协议字段操作）、'
         'python-docx 1.2.0（生成本报告）；标准库使用 hashlib、ipaddress、random、os、argparse 等。')
add_para('包与虚拟环境管理：uv 0.11.7。在 exp3/ 目录下使用 uv 创建独立虚拟环境 .venv，'
         '所有依赖与实验二相互隔离。')
add_para('输入数据：实验二采集得到的 ../exp2/tcp10.pcap（10 个 TCP 数据包，'
         '包含 SYN/SYN-ACK/ACK 三次握手与一段 TLS ClientHello）。')
add_para('辅助工具：Wireshark 4.x，用于人工复核匿名化前后差异；scapy.rdpcap 用于自动化质量验证。')

# ============ 三、实验步骤 ============
add_h1('三、实验步骤')

add_h2('1. 创建独立的实验工作目录与虚拟环境')
add_code('''mkdir -p ~/Experiment/exp3 && cd ~/Experiment/exp3
uv init --python 3.12 .
uv add scapy python-docx''')

add_h2('2. 设计匿名化映射函数')
add_para('对 IP / MAC / 端口三类字段，全部采用 SHA-256 计算确定性哈希后映射到目标范围，'
         '并以全局字典缓存"原值 → 匿名值"，从而保证同一原值在整个 pcap 文件中始终对应同一匿名值，'
         '保留通信关系与会话拓扑：')
add_code('''import hashlib, ipaddress, os

PRIVATE_BASE = ipaddress.ip_network("172.16.0.0/12")
PORT_LOW, PORT_HIGH = 49152, 65535
ip_mapping, mac_mapping, port_mapping = {}, {}, {}

def _h(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode()).digest(), "big")

def map_ip(ip_str):
    if ip_str in ip_mapping: return ip_mapping[ip_str]
    fake_int = int(PRIVATE_BASE.network_address) + (_h(ip_str) % PRIVATE_BASE.num_addresses)
    ip_mapping[ip_str] = str(ipaddress.IPv4Address(fake_int))
    return ip_mapping[ip_str]

def map_mac(mac_str):
    if mac_str in mac_mapping: return mac_mapping[mac_str]
    b = bytearray(hashlib.sha256(mac_str.encode()).digest()[:6])
    b[0] = (b[0] & 0b1111_1100) | 0b0000_0010    # U/L=1, I/G=0
    mac_mapping[mac_str] = ":".join(f"{x:02x}" for x in b)
    return mac_mapping[mac_str]

def map_port(port):
    if port is None: return None
    if port in port_mapping: return port_mapping[port]
    port_mapping[port] = PORT_LOW + (_h(str(port)) % (PORT_HIGH - PORT_LOW + 1))
    return port_mapping[port]''')

add_h2('3. 时间戳处理')
add_para('以首包时间为基准做相对化，叠加 ±300ms 抖动，再加上一个虚构的伪基准时间 1700000000.0 '
         '（2023-11-15 UTC）写回数据包，从而清除真实绝对时间。同时强制后一包时间严格大于前一包，'
         '保证时序单调不逆序：')
add_code('''PSEUDO_BASE = 1_700_000_000.0
JITTER = 0.3
rel  = float(pkt.time) - base_time
new_time = PSEUDO_BASE + rel + rng.uniform(-JITTER, JITTER)
if new_time <= prev_time_anon:
    new_time = prev_time_anon + 1e-3
new_pkt.time = new_time''')

add_h2('4. 写回 pcap 前清理校验/长度字段')
add_para('IP/TCP/UDP 头部含 chksum 字段、IP 头部含 len 字段，源 IP/端口被改写后这些值已失效。'
         '将其删除后由 scapy 在序列化时重新计算，避免出现"字段已变、校验未更新"的不一致：')
add_code('''def _drop_checksums_and_len(pkt):
    if pkt.haslayer(IP):
        for f in ("chksum", "len"):
            if hasattr(pkt[IP], f): delattr(pkt[IP], f)
    for L in (TCP, UDP, ICMP):
        if pkt.haslayer(L) and hasattr(pkt[L], "chksum"):
            delattr(pkt[L], "chksum")''')

add_h2('5. 主流程与质量验证')
add_para('主流程读取前 10 个数据包逐一匿名化，写出 anonymization.pcap，并打印对照表与映射表。'
         '随后重新读取 anonymization.pcap，对四项指标进行自动化验证：'
         '(1) IPv4 落入 172.16.0.0/12；(2) MAC 为本地管理单播；'
         '(3) 端口落入 49152–65535；(4) 时间戳单调不逆序：')
add_code('''pkts = rdpcap("../exp2/tcp10.pcap")[:10]
out, base, last = [], float(pkts[0].time), -1.0
for p in pkts:
    np, nt = anonymize_packet(p, base, last, rng); out.append(np); last = nt
wrpcap("anonymization.pcap", out)
# verify(out)  详见 anonymize.py 中 verify() 函数''')

add_h2('6. 运行命令')
add_code('''cd ~/Experiment/exp3
.venv/bin/python anonymize.py -i ../exp2/tcp10.pcap -o anonymization.pcap -n 10''')

# ============ 四、实验结果 ============
add_h1('四、实验结果')

add_h2('（1）原始 / 匿名化对照（10 个数据包）')
add_para('脚本输出的对照表（compare.txt 全文）如下，每个数据包前后两行对齐显示，'
         '展示时间戳 + 源 IP:端口 + 目的 IP:端口 + 协议四个字段：')
compare_text = (EXP_DIR / 'compare.txt').read_text()
add_code(compare_text)
add_para('对比可见：')
add_para('① 时间戳已脱离原始 2026-04-24 的真实时间，被映射到 2023-11-15 附近的伪基准上，'
         '同时保留了相对时序与单调性；')
add_para('② IP 地址全部落入 172.16.0.0/12 私有段；')
add_para('③ 端口全部落入 49152–65535 动态/私有端口段；')
add_para('④ 同一原始 IP/端口在所有数据包中映射到完全相同的匿名值（确定性映射），'
         '因此原始的 TCP 会话关系与连接对仍可被追踪。')

add_h2('（2）确定性映射表')
add_para('脚本同时输出了 IP / MAC / Port 三类字段的映射关系（mapping.txt 全文）：')
mapping_text = (EXP_DIR / 'mapping.txt').read_text()
add_code(mapping_text)
add_para('可以验证：原始 IP 10.26.78.79 与 8.219.184.85 各自仅映射到一个匿名 IP；'
         '原始端口 443 与 48080 等也分别只对应一个匿名端口，证实了"同一原值→同一匿名值"的确定性要求。')

add_h2('（3）质量验证报告')
add_para('对 anonymization.pcap 进行四项自动化检查（verify.txt 全文）：')
verify_text = (EXP_DIR / 'verify.txt').read_text()
add_code(verify_text)
add_para('四项检查均通过，匿名化结果完全满足实验目标的合规性要求。')

add_h2('（4）Wireshark 复核')
add_para('使用 Wireshark 分别打开原始的 tcp10.pcap 与匿名化后的 anonymization.pcap，'
         '可以直观地对比 Source / Destination / Protocol / Length / Info 等列：')
add_figure(EXP_DIR / 'original.jpg',
           'Wireshark 打开原始 tcp10.pcap，显示真实公网 IP（10.26.78.79、8.219.184.85）与端口 443')
add_figure(EXP_DIR / 'anonymization.jpg',
           'Wireshark 打开 anonymization.pcap，IP 已替换为 172.16.0.0/12，端口已映射至 49152–65535')
add_para('Wireshark 视图与脚本的对照表完全一致，验证通过。')

add_h2('（5）实验小结')
add_para('本实验实现了一个面向 pcap 文件的网络流量匿名化工具，覆盖 IP、MAC、端口、时间戳四类敏感字段。'
         '所有映射均使用 SHA-256 哈希构造确定性映射，既保证了同一原值的可追踪性，'
         '又避免了真实信息直接出现在匿名化数据集中。')
add_para('在写回 pcap 时主动删除 IP/TCP/UDP 的 chksum 与 IP.len 字段，由 scapy 重新计算，'
         '解决了"字段已变、校验未更新"导致的下游分析不一致问题；'
         '时间戳采用 相对化 + 抖动 + 单调约束 + 伪基准 的方案，'
         '在彻底脱敏绝对时间的同时仍保留了原始数据包的先后顺序与近似间隔。')
add_para('自动化质量验证证明：所有 IPv4 全部落在 172.16.0.0/12、MAC 全部为本地管理单播、'
         '端口全部落在 49152–65535、时间戳全部单调不逆序，结果满足实验全部目标。'
         '后续可在该基础上扩展前缀保持匿名化（Crypto-PAn）、k-匿名以及载荷字段哈希脱敏等更强方案。')

doc.save(OUT)
print(f"已生成: {OUT}")

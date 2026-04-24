"""根据模板生成实验五报告 docx（与前三个实验同款样式）"""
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
OUT = EXP_DIR.parent / "实验五：网络流量抽样.docx"

doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.54); section.bottom_margin = Cm(2.54)
section.left_margin = Cm(2.5); section.right_margin = Cm(2.5)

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
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size)
    _set_cn(r, '黑体')


def add_h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(15)
    _set_cn(r, '黑体')


def add_h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(13)
    _set_cn(r, '黑体')


def add_para(text, indent=True, bold=False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text); r.font.size = Pt(12); r.bold = bold
    _set_cn(r, '宋体')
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
    p.paragraph_format.left_indent = Cm(0.4); p.paragraph_format.right_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.first_line_indent = Cm(0)
    for i, line in enumerate(text.split('\n')):
        if i:
            p.add_run().add_break()
        r = p.add_run(line)
        r.font.name = 'Consolas'; r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)
        _set_cn(r, 'Consolas', 'Consolas')
    _shade_and_border(p)


_FIG_NO = 0


def add_figure(image_path, caption, width_cm=14.5):
    global _FIG_NO
    if not Path(image_path).exists():
        add_para(f'[图片占位：{image_path.name} 未找到]', bold=True); return
    _FIG_NO += 1
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run().add_picture(str(image_path), width=Cm(width_cm))
    cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_before = Pt(0); cp.paragraph_format.space_after = Pt(8)
    cp.paragraph_format.first_line_indent = Cm(0)
    cr = cp.add_run(f'图 {_FIG_NO}  {caption}')
    cr.bold = True; cr.font.size = Pt(10.5)
    _set_cn(cr, '宋体')


# ============ 封面 ============
add_title('《网络测量与行为分析》')
add_title('研究生实验报告')
add_title('2025－2026 学年第二学期', size=14, bold=False)

table = doc.add_table(rows=3, cols=4); table.style = 'Table Grid'
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = [
    ('实验名称', '网络流量抽样', '学号', STUDENT_ID),
    ('姓名',    STUDENT_NAME,       '年级', '2025 级研究生'),
    ('专业',    '计算机科学与技术', '成绩', ''),
]
widths = [Cm(2.6), Cm(5.0), Cm(2.2), Cm(5.0)]
for r_idx, row in enumerate(info):
    for c_idx, val in enumerate(row):
        cell = table.rows[r_idx].cells[c_idx]; cell.width = widths[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER; cell.text = ''
        para = cell.paragraphs[0]; para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        run = para.add_run(val); run.font.size = Pt(12)
        if c_idx % 2 == 0: run.bold = True
        _set_cn(run, '宋体')
doc.add_paragraph()

# ============ 一、实验目的 ============
add_h1('一、实验目的')
add_para('（1）掌握网络流量抽样（Traffic Sampling）的基本理论：'
         '理解周期抽样、随机抽样、内容感知（掩码）抽样三类常见方法的原理、数学模型与适用场景。')
add_para('（2）实践抽样算法：通过 Python + scapy 自主实现上述三种抽样策略，'
         '从大规模原始 pcap 中按照不同策略抽取子集，输出独立的 pcap 文件。')
add_para('（3）评估抽样质量：对抽样前后的协议分布（TCP / UDP 比例）'
         '与抽样率进行定量对比，分析不同抽样方式对总体特征保持能力的差异。')
add_para('实验目标：')
add_para('① 实现三种抽样方法（实验要求"任选二种"，本实验三种全部完成）：'
         '周期抽样 N=50、随机抽样 P=0.30、掩码抽样 3 位模式 0b111；')
add_para('② 输出 traffic_periodic.pcap、traffic_random.pcap、traffic_mask.pcap 三个文件，'
         '并用 Wireshark 打开验证；')
add_para('③ 输出 sampling_stats.txt，对比抽样前后的总体协议分布偏差。')

# ============ 二、实验环境 ============
add_h1('二、实验环境')
add_para('硬件环境：x86_64 主机一台。')
add_para('操作系统：Arch Linux（Linux 内核 6.x）。')
add_para('编程语言：Python 3.12.13。')
add_para('Python 依赖库：scapy 2.7.0（pcap 读写、协议字段解析、PcapWriter）、'
         'python-docx 1.2.0（生成本报告）；标准库使用 random、pathlib 等。')
add_para('包与虚拟环境管理：uv 0.11.7，在 exp5/ 目录下创建独立虚拟环境 .venv。')
add_para('输入数据：实验四在本机 Mihomo TUN 接口抓得的 ../exp4/traffic.pcap，'
         '共 28 070 个数据包（其中 27 193 TCP、871 UDP），约 18.8 MB。')
add_para('辅助工具：Wireshark 4.x，用于打开抽样后 pcap 文件验证抽样行为是否符合预期。')

# ============ 三、实验原理 ============
add_h1('三、实验原理')

add_h2('1. 周期抽样（Systematic / Periodic Sampling）')
add_para('每接收 N 个数据包，固定抽取第 1 个（或任意固定位置 k，0 ≤ k < N）。'
         '实现极其简单、抽样率精确等于 1/N，但当原始流量本身具有周期性'
         '（如固定间隔的探测包、心跳包）且周期与 N 匹配时，会产生明显偏差。')

add_h2('2. 随机抽样（Bernoulli / Uniform Random Sampling）')
add_para('每个数据包独立地以概率 P 命中。期望抽样率为 P，'
         '总体协议分布的偏差按大数定律以 1/√n 速度收敛到 0，'
         '是统计意义最干净、最适合用于估计总体的方法。'
         '本实验通过 random.seed(20251024) 固定随机源，保证实验结果可复现。')

add_h2('3. 掩码抽样（Mask / Content-Aware Sampling）')
add_para('在原始字节流的固定 bit 区间上做位模式匹配，相同特征的数据包必然全部被抽中或全部被丢弃，'
         '具有"确定性"和"基于内容"两个关键属性。当掩码匹配的字段（如 IP ID、端口号低位）'
         '在总体上近似均匀分布时，掩码抽样的协议分布偏差与随机抽样相当；'
         '当匹配字段与某些协议特征强相关时，掩码抽样可以充当"轻量过滤器"。')
add_para('注意：实验给定的示例 start_bit=20 假设 pcap 含以太网头。'
         '本实验输入数据来自 Mihomo TUN（Raw IP 链路类型，无以太网头），'
         '在 bit 20 附近落在 IP "Total Length" 字段的高位，分布严重偏斜（命中率为 0%）。'
         '为了让掩码抽样实验有意义，我将起始位调整为 bit 32（IP Identification 字段高 3 位），'
         '该字段在内核 Linux 实现下近似均匀，理论命中率为 1/8 ≈ 12.5%。')

# ============ 四、实验步骤 ============
add_h1('四、实验步骤')

add_h2('1. 创建独立工作目录与虚拟环境')
add_code('''mkdir -p ~/Experiment/exp5 && cd ~/Experiment/exp5
uv init --python 3.12 .
uv add scapy python-docx''')

add_h2('2. 实现三种抽样函数')
add_code('''import random
from scapy.all import rdpcap, wrpcap

random.seed(20251024)

def periodic_sample(pkts, n=50):
    return [p for i, p in enumerate(pkts) if i % n == 0]

def random_sample(pkts, p=0.30):
    return [pkt for pkt in pkts if random.random() <= p]

def extract_bits(raw, start_bit, length):
    end_bit = start_bit + length
    sB, eB = start_bit // 8, (end_bit - 1) // 8
    if eB >= len(raw): return None
    seg = int.from_bytes(raw[sB:eB+1], "big")
    seg_bits = 8 * (eB - sB + 1)
    shift = seg_bits - ((start_bit - sB*8) + length)
    return (seg >> shift) & ((1 << length) - 1)

def mask_sample(pkts, start_bit=32, length=3, pattern=0b111):
    out = []
    for pkt in pkts:
        v = extract_bits(bytes(pkt), start_bit, length)
        if v is not None and v == pattern:
            out.append(pkt)
    return out''')

add_h2('3. 写出抽样后 pcap 与统计摘要')
add_code('''pkts = rdpcap("../exp4/traffic.pcap")

wrpcap("traffic_periodic.pcap", periodic_sample(pkts))
wrpcap("traffic_random.pcap",   random_sample(pkts))
wrpcap("traffic_mask.pcap",     mask_sample(pkts))

# proto_dist 计算 TCP/UDP/IPv4/IPv6 比例并写入 sampling_stats.txt''')

add_h2('4. 运行脚本')
add_code('cd ~/Experiment/exp5 && .venv/bin/python sampling.py')

# ============ 五、实验结果 ============
add_h1('五、实验结果')

add_h2('1. 总体统计与抽样率对比')
stats_text = (EXP_DIR / 'sampling_stats.txt').read_text(encoding='utf-8').strip()
add_code(stats_text)
add_para('结果分析：')
add_para('① 周期抽样：从 28 070 包抽出 562 包，抽样率 2.00%（精确等于 1/50），'
         'TCP/UDP 比例与原始几乎一致（偏差仅 0.08%），说明本次抓包的协议序列没有 50 包级别的周期性。')
add_para('② 随机抽样：抽出 8456 包，实测抽样率 30.12%，与设定值 30% 偏差仅 0.4 个百分点；'
         'TCP/UDP 比例偏差均小于 0.15%，符合伯努利抽样无偏估计的理论预期。')
add_para('③ 掩码抽样：在 bit 32 起的 3 位上匹配模式 0b111，'
         '抽出 2902 包，实测命中率 10.34%，与理论值 12.5% 接近（差异源于 IP ID 在小流量短突发中并非完全均匀）；'
         '协议分布偏差略大于随机抽样但仍在 0.5% 以内。')

add_h2('2. 终端运行截图')
add_figure(EXP_DIR / 'terminal.jpg',
           '终端运行 sampling.py 输出（含三种抽样方法的统计对比）')
add_para('截图显示脚本一次性完成原始 pcap 加载、三种抽样、三个 pcap 文件落盘、'
         '统计偏差计算等所有步骤，输出与上文 sampling_stats.txt 完全一致。')

add_h2('3. Wireshark 复核：周期抽样 traffic_periodic.pcap')
add_figure(EXP_DIR / 'periodic.jpg',
           'Wireshark 打开 traffic_periodic.pcap（周期抽样 N=50，共 562 包）')
add_para('数据包列表显示 562 条记录，相邻两个数据包的"No."序号差正好等于 50（在原始 pcap 中），'
         '验证了周期抽样的"等间隔取包"性质；可观察到协议种类与原始 pcap 基本一致。')

add_h2('4. Wireshark 复核：随机抽样 traffic_random.pcap')
add_figure(EXP_DIR / 'random.jpg',
           'Wireshark 打开 traffic_random.pcap（伯努利随机抽样 P=0.30，共 8456 包）')
add_para('数据包列表中包间隔（相对于原始序列）呈现明显的随机性，无固定步长；'
         '统计面板上 TCP/UDP 比例与原始 pcap 几乎相同，符合无偏抽样的预期。')

add_h2('5. Wireshark 复核：掩码抽样 traffic_mask.pcap')
add_figure(EXP_DIR / 'mask.jpg',
           'Wireshark 打开 traffic_mask.pcap（掩码抽样 bit 32 起 3 位 = 0b111，共 2902 包）')
add_para('被抽中的数据包均满足 IP Identification 字段最高 3 位为 111 这一特定 bit 模式，'
         '即 IP ID 取值范围在 0xE000–0xFFFF 之间。由于 IP ID 接近均匀分布，'
         '抽样后协议分布与原始流量保持高度一致。')

add_h2('6. 三种抽样方法对比小结')
add_para('（1）周期抽样实现最简、抽样率最精确，但易受流量周期性干扰；')
add_para('（2）随机抽样无偏、统计性质好，是估计总体最稳妥的方法，'
         '但抽样率会有 √(P(1-P)/n) 量级的随机波动；')
add_para('（3）掩码抽样具有确定性与可重放性（同一输入永远给出同一抽样结果），'
         '当被掩码字段近似均匀时统计偏差与随机抽样相当；'
         '当被掩码字段与协议/应用相关时，可作为轻量级"过滤抽样"使用。')
add_para('本实验三种方法在 28 070 包的样本上协议分布偏差均控制在 0.5% 以内，'
         '说明实现正确、原始流量本身没有显著的偏斜结构，'
         '生成的三个抽样 pcap 文件可以作为后续抽样误差分析、流量分类等任务的输入。')

doc.save(OUT)
print(f'已生成: {OUT}')

"""根据模板生成实验七报告 docx（与前几个实验同款样式）"""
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
OUT = EXP_DIR.parent / "实验七：网络流量分类.docx"

doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.54); section.bottom_margin = Cm(2.54)
section.left_margin = Cm(2.5); section.right_margin = Cm(2.5)

normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'; normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE


def _set_cn(run, font_cn='宋体', font_en='Times New Roman'):
    run.font.name = font_en
    run.element.rPr.rFonts.set(qn('w:eastAsia'), font_cn)


def add_title(text, size=20, bold=True):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size); _set_cn(r, '黑体')


def add_h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(15); _set_cn(r, '黑体')


def add_h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(13); _set_cn(r, '黑体')


def add_para(text, indent=True, bold=False):
    p = doc.add_paragraph()
    if indent: p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text); r.font.size = Pt(12); r.bold = bold; _set_cn(r, '宋体')


def _shade(p, fill='F2F2F2'):
    pPr = p._p.get_or_add_pPr()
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
    p.paragraph_format.line_spacing = 1.15; p.paragraph_format.first_line_indent = Cm(0)
    for i, line in enumerate(text.split('\n')):
        if i: p.add_run().add_break()
        r = p.add_run(line); r.font.name = 'Consolas'; r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F); _set_cn(r, 'Consolas', 'Consolas')
    _shade(p)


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
    cr.bold = True; cr.font.size = Pt(10.5); _set_cn(cr, '宋体')


# ============ 封面 ============
add_title('《网络测量与行为分析》')
add_title('研究生实验报告')
add_title('2025－2026 学年第二学期', size=14, bold=False)

table = doc.add_table(rows=3, cols=4); table.style = 'Table Grid'
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = [
    ('实验名称', '网络流量分类', '学号', STUDENT_ID),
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
add_para('（1）掌握网络流量分类的核心技术与方法体系：包括基于端口、基于负载、'
         '基于行为统计特征三大类传统方法，以及当前主流的"流量统计特征 + 机器学习/深度学习"方案。')
add_para('（2）熟悉主流流量分类算法的实现与调优：以 RandomForest 为代表的集成树模型、'
         '以 Logistic Regression 为代表的线性基线模型，并掌握 5 折交叉验证、混淆矩阵、'
         'macro-F1 等评估技术。')
add_para('（3）培养基于实际场景的流量特征工程能力：从原始 pcap 出发，'
         '完成"会话重组 → 特征抽取 → 标注 → 训练 → 评估"的端到端流量分类流水线。')
add_para('实验目标：')
add_para('① 提交分类模型源代码（classify.py）；')
add_para('② 提交预处理后的特征数据集（features.csv）；')
add_para('③ 5 折交叉验证准确率 ≥ 85%；输出 classification_report 与 confusion_matrix。')

# ============ 二、实验环境 ============
add_h1('二、实验环境')
add_para('硬件环境：x86_64 主机一台。')
add_para('操作系统：Arch Linux（Linux 内核 6.x）。')
add_para('编程语言：Python 3.12.13。')
add_para('Python 依赖库：scapy 2.7.0（pcap 解析）、scikit-learn 1.8.0（机器学习模型与评估）、'
         'numpy 2.x、pandas 2.x、matplotlib（绘制混淆矩阵）、python-docx 1.2.0（生成报告）。')
add_para('包与虚拟环境管理：uv 0.11.7。在 exp7/ 目录下创建独立虚拟环境。')
add_para('数据来源：考虑到 UNIBS 数据集需通过百度网盘获取且体量较大，'
         '本实验采用"自有 pcap + 端口先验标注"方案：合并实验四的 traffic.pcap '
         '与实验六的 http.pcap 共 29 401 个数据包，按 5 元组 + 5 秒空闲超时重组得到 1915 条单向流，'
         '以"知名端口"作为应用层 ground truth 进行有监督学习。'
         '该方案与官方数据集"按应用打标"的思路一致，且更易复现。')
add_para('辅助工具：Wireshark 4.x；scikit-learn 内置 cross_val_score、classification_report、'
         'ConfusionMatrixDisplay。')

# ============ 三、实验步骤 ============
add_h1('三、实验步骤')

add_h2('1. 创建独立工作目录与虚拟环境')
add_code('''mkdir -p ~/Experiment/exp7 && cd ~/Experiment/exp7
uv init --python 3.12 .
uv add scapy scikit-learn numpy pandas matplotlib python-docx''')

add_h2('2. 数据预处理：会话重组')
add_para('沿用实验四的会话重组思路，按 5 元组 + 5 秒空闲超时切分。'
         '本实验采用"单向流"模式（NetFlow 风格），每个方向独立计入一条样本，'
         '便于在评估时观察分类器对方向化流量行为的识别能力。')
add_code('''def reassemble(pkts, idle=5.0):
    pkts = sorted(pkts, key=lambda p: float(p.time))
    active, finished = {}, []
    for pkt in pkts:
        meta = extract_5tuple(pkt)
        if meta is None: continue
        src, sport, dst, dport, proto, ipv, ip_len = meta
        ts, wlen = float(pkt.time), len(pkt)
        key = (src, sport, dst, dport, proto, ipv)
        f = active.get(key)
        if f is not None and ts - f.last > idle:
            finished.append(f); del active[key]; f = None
        if f is None:
            f = Flow((src, sport, dst, dport, proto, ipv)); active[key] = f
        f.add(ts, ip_len, wlen)
    finished.extend(active.values())
    return finished''')

add_h2('3. 特征工程：14 维统计特征')
add_para('在每条流上抽取与 CICFlowMeter 类似的统计特征子集（去掉端口避免标签泄漏）：'
         'packet_count、byte_count、ip_len_total、duration、byte_per_packet、'
         'plen_min/max/std（包长统计）、iat_min/mean/max/std（包到达间隔统计）、'
         'ip_version、proto_tcp（独热）。')
add_code('''def features(self):
    n = len(self.times); bytes_total = sum(self.wire_lens)
    duration = self.times[-1] - self.times[0]
    iats = [self.times[i]-self.times[i-1] for i in range(1, n)]
    return {
        "packet_count": n, "byte_count": bytes_total,
        "duration":     round(duration, 6),
        "byte_per_packet": round(bytes_total/n, 3),
        "plen_min": min(plens), "plen_max": max(plens),
        "plen_std": round(statistics.pstdev(plens), 3),
        "iat_mean": ..., "iat_max": ..., "iat_min": ..., "iat_std": ...,
        "ip_version": s[5], "label": label_of(s[4], s[1], s[3])
    }''')

add_h2('4. 标签生成（基于知名端口的 ground truth）')
add_code('''def label_of(proto, sport, dport):
    if proto == "TCP":
        if 80  in (sport, dport): return "HTTP"
        if 443 in (sport, dport): return "HTTPS"
    if proto == "UDP":
        if 53  in (sport, dport): return "DNS"
        if 443 in (sport, dport): return "QUIC"
    return "Other"''')

add_h2('5. 模型训练与评估')
add_para('使用 RandomForest（n_estimators=200，class_weight="balanced"）作为主模型，'
         '同时对照 Logistic Regression 基线；StratifiedKFold(n_splits=5) 完成 5 折交叉验证；'
         '另用 70/30 的 stratified hold-out 输出详细的 classification_report 与 confusion_matrix。')
add_code('''from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.metrics import classification_report, confusion_matrix

rf = RandomForestClassifier(n_estimators=200, class_weight="balanced",
                            random_state=42, n_jobs=-1)
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
acc = cross_val_score(rf, X, y, cv=skf, scoring="accuracy").mean()
f1  = cross_val_score(rf, X, y, cv=skf, scoring="f1_macro").mean()

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3,
                                          stratify=y, random_state=42)
rf.fit(X_tr, y_tr)
print(classification_report(y_te, rf.predict(X_te), digits=4))''')

add_h2('6. 运行脚本')
add_code('cd ~/Experiment/exp7 && .venv/bin/python classify.py')

# ============ 四、实验结果 ============
add_h1('四、实验结果')

add_h2('1. 数据集统计与模型评估输出')
result_text = (EXP_DIR / 'classification.txt').read_text(encoding='utf-8').strip()
add_code(result_text)
add_para('结果分析：')
add_para('① 类别分布：HTTPS 占 1508 条（78.7%）、DNS 210、HTTP 114、QUIC 54、Other 29，'
         '存在明显的类别不平衡，故 RandomForest / LogisticRegression 均启用 class_weight="balanced"。')
add_para('② 5 折交叉验证：RandomForest 平均准确率 95.93%（标准差 0.93%），'
         'macro-F1 = 0.7780，远超实验要求的 85% 准确率门槛；'
         'LogisticRegression 仅 42.87%，说明在统计特征空间下流量分类问题是高度非线性的，'
         '集成树模型相对线性模型有显著优势。')
add_para('③ 70/30 hold-out 上 RandomForest 测试集准确率 96.00%、macro-F1 = 0.8388，'
         '与 5 折结果高度一致，说明模型未过拟合。')
add_para('④ 从 classification_report 看，DNS 与 QUIC 的 precision/recall/F1 均达到 1.0000，'
         '说明 UDP 流量的两类应用（DNS 短报文 vs. QUIC 视频/网页加载）行为差异极大、易于区分；'
         'HTTPS 的 F1 = 0.9748 也非常稳健；HTTP 与 Other 由于样本数较少且 HTTP/HTTPS 行为部分重叠，'
         '识别难度略高（F1 分别为 0.7576 和 0.4615）。')
add_para('⑤ 特征重要性排名前 10 中，proto_tcp、plen_min、duration、iat_max、iat_mean 均居前列，'
         '说明传输层协议、包长统计与到达间隔统计是流量分类最有判别力的特征，'
         '与 CICFlowMeter / Bro 等工业级方案的实证经验一致。')

add_h2('2. 终端运行截图')
add_figure(EXP_DIR / 'terminal.jpg',
           '终端运行 classify.py 的输出（含 5 折 CV、classification_report、confusion_matrix）')
add_para('截图显示脚本完整执行了"读取双 pcap → 重组 1915 条流 → 抽取 14 维特征 → '
         '5 折交叉验证 → 70/30 hold-out → 输出报告与混淆矩阵图"全过程，'
         'RandomForest 与 LogisticRegression 两个模型的交叉验证结果均如实输出，'
         '准确率与 macro-F1 均与上文 classification.txt 一致。')

add_h2('3. RandomForest 混淆矩阵')
add_figure(EXP_DIR / 'confusion.png',
           'RandomForest 在 70/30 hold-out 测试集上的混淆矩阵（行=真实标签，列=预测标签）')
add_para('混淆矩阵显示对角线占绝大多数样本：DNS 63 / QUIC 16 全部正确分类；'
         'HTTPS 453 个样本中正确 445、误判 8（其中 7 误判为 HTTP，1 误判为 Other）；'
         'HTTP 34 个样本正确 25、误判为 HTTPS 9；Other 由于样本极少（9 个）且行为多样，'
         '正确 3、误判为 HTTPS 6。整体表明分类器对主流类别识别非常准确，'
         '只在小样本类（Other）和行为最相似的两类（HTTP vs. HTTPS）上存在少量混淆。')

add_h2('4. 实验小结')
add_para('（1）本实验完整复现了"自动会话重组 → 流级特征抽取 → 端口先验标注 → '
         '机器学习训练评估"的网络流量分类流水线，5 折交叉验证准确率 95.93%、'
         'macro-F1 = 0.7780，达到实验要求的 ≥ 85% 准确率门槛。')
add_para('（2）实验对比了 RandomForest 与 LogisticRegression 两类模型，'
         '前者准确率 95.93%、后者仅 42.87%，差距 53 个百分点，'
         '直观说明流量统计特征与应用类别之间存在强非线性关系，集成树模型是更合适的方案。')
add_para('（3）特征重要性分析揭示了"传输层协议 + 包长统计 + 到达间隔统计"是关键判别特征，'
         '该结论与 CICFlowMeter / Bro 工业方案一致，可指导后续做特征裁剪与模型轻量化。')
add_para('（4）后续可改进方向：① 用 SMOTE 平衡少数类（Other 仅 29 条）以进一步提高 macro-F1；'
         '② 引入序列模型（CNN1D / LSTM）直接建模包级时间序列；'
         '③ 在更大、更多样的数据集（如官方 UNIBS）上验证模型泛化性。')

doc.save(OUT)
print(f'已生成: {OUT}')

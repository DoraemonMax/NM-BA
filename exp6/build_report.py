"""根据模板生成实验六报告 docx（与前几个实验同款样式）"""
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
OUT = EXP_DIR.parent / "实验六：网络流量文件还原.docx"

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
    p.paragraph_format.line_spacing = 1.15; p.paragraph_format.first_line_indent = Cm(0)
    for i, line in enumerate(text.split('\n')):
        if i: p.add_run().add_break()
        r = p.add_run(line); r.font.name = 'Consolas'; r.font.size = Pt(10.5)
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
    cr.bold = True; cr.font.size = Pt(10.5); _set_cn(cr, '宋体')


# ============ 封面 ============
add_title('《网络测量与行为分析》')
add_title('研究生实验报告')
add_title('2025－2026 学年第二学期', size=14, bold=False)

table = doc.add_table(rows=3, cols=4); table.style = 'Table Grid'
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
info = [
    ('实验名称', '网络流量文件还原', '学号', STUDENT_ID),
    ('姓名',    STUDENT_NAME,         '年级', '2025 级研究生'),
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
add_para('（1）掌握多协议文件还原技术：从 HTTP 协议明文流量中识别响应消息、'
         '正确截取响应体并按 Content-Type 还原文件，重点支持图片（jpg、png、gif、ico、svg 等）。')
add_para('（2）理解网络取证核心流程：包括 TCP 字节流重组（按 Seq 排序拼接）、'
         '会话追踪、HTTP 报文边界检测、Transfer-Encoding: chunked 解码、'
         'Content-Encoding: gzip / deflate 解压等关键技术。')
add_para('（3）实践 Wireshark / tshark 的"导出 HTTP 对象"功能，并与自研脚本结果做对照验证。')
add_para('实验目标：编写脚本从 HTTP 流量中至少还原出图片文件（jpg、ico 等），'
         '保存到 extracted/ 目录；额外完成进阶要求，还原 html / css / js 等文本类文件。')

# ============ 二、实验环境 ============
add_h1('二、实验环境')
add_para('硬件环境：x86_64 主机一台。')
add_para('操作系统：Arch Linux（Linux 内核 6.x）。')
add_para('编程语言：Python 3.12.13。')
add_para('Python 依赖库：scapy 2.7.0（pcap 解析、TCP 字段访问）、'
         'python-docx 1.2.0（生成本报告）；'
         '标准库使用 gzip / zlib（解压响应体）、re（HTTP 起始行匹配）、collections 等。')
add_para('包与虚拟环境管理：uv 0.11.7。在 exp6/ 目录下创建独立虚拟环境。')
add_para('数据来源：以本机 Mihomo TUN 接口为采集口，使用 scapy.sniff 配合 BPF 过滤器 '
         '"tcp port 80" 抓 60 秒，期间用 curl 反复请求 books.toscrape.com、'
         'iana.org、neverssl.com、example.com 的页面与图片资源，'
         '总计抓得 1331 个数据包写入 http.pcap。')
add_para('辅助工具：Wireshark 4.x（File → Export Objects → HTTP）作为人工对照。')

# ============ 三、实验步骤 ============
add_h1('三、实验步骤')

add_h2('1. 创建独立工作目录与虚拟环境')
add_code('''mkdir -p ~/Experiment/exp6 && cd ~/Experiment/exp6
uv init --python 3.12 .
uv add scapy python-docx''')

add_h2('2. 采集 HTTP 流量')
add_para('开启 scapy 抓包后台进程，BPF 过滤 tcp port 80，'
         '同时反复 curl 多个 HTTP 站点的页面与静态资源，确保流量中包含真实可还原的图片：')
add_code('''.venv/bin/python -c "
from scapy.all import sniff, wrpcap
pkts = sniff(iface='Mihomo', filter='tcp port 80', timeout=60)
wrpcap('http.pcap', pkts)
print(len(pkts))" &

# 触发流量
for url in http://books.toscrape.com/ http://www.iana.org/ \\
           http://neverssl.com/ http://example.com/ ; do
    for i in 1 2 3; do curl -s -o /dev/null "$url" & done
done
# 抓取 books 首页里所有图片 URL 并请求
curl -s http://books.toscrape.com/ | grep -oE 'src="[^"]*\\.(jpg|png|gif)"' | \\
   sed 's/src="//;s/"//' | head -30 | while read s; do
       curl -s -o /dev/null "http://books.toscrape.com/$s" &
   done
wait''')

add_h2('3. TCP 字节流重组')
add_para('按"方向化 5-tuple"（src_ip, src_port, dst_ip, dst_port）建立桶，'
         '把每个含 payload 的 TCP 数据包按 Seq 升序排序，'
         '去掉同 Seq 的重传后拼接成完整字节流：')
add_code('''def reassemble_streams(pkts):
    streams = defaultdict(list)
    for pkt in pkts:
        if not (pkt.haslayer(IP) and pkt.haslayer(TCP)): continue
        ip, tcp = pkt[IP], pkt[TCP]
        payload = bytes(tcp.payload)
        if not payload: continue
        key = (ip.src, int(tcp.sport), ip.dst, int(tcp.dport))
        streams[key].append((int(tcp.seq), payload))
    out = {}
    for key, segs in streams.items():
        segs.sort(); buf = bytearray(); seen = set()
        for seq, data in segs:
            if seq in seen: continue
            seen.add(seq); buf.extend(data)
        out[key] = bytes(buf)
    return out''')

add_h2('4. 解析 HTTP 响应：起始行 + 头部 + 主体')
add_para('在每条流上反复扫描 "HTTP/1.x \\d{3} " 起始行，定位响应；'
         '解析头部直到 \\r\\n\\r\\n；按下面三种情况截取响应体：')
add_para('① Transfer-Encoding: chunked → 解 chunk；')
add_para('② Content-Length: N → 取后续 N 字节；')
add_para('③ 既无 chunked 也无 Content-Length（如 close 分隔）→ 取到下一个 HTTP 响应起始或流末尾。')
add_code('''HTTP_RESP_RE = re.compile(rb"HTTP/1\\.[01] \\d{3} ")

def parse_responses(stream):
    results = []; pos = 0
    while True:
        m = HTTP_RESP_RE.search(stream, pos)
        if not m: break
        start = m.start()
        hdr_end = stream.find(b"\\r\\n\\r\\n", start)
        if hdr_end == -1: break
        head = stream[start:hdr_end].decode("iso-8859-1", errors="replace")
        headers = {k.strip().lower(): v.strip()
                   for k, v in (l.split(":", 1) for l in head.split("\\r\\n")[1:] if ":" in l)}
        body_start = hdr_end + 4
        if headers.get("transfer-encoding", "").lower() == "chunked":
            body, body_end = _read_chunked(stream, body_start)
        elif headers.get("content-length", "").isdigit():
            n = int(headers["content-length"])
            body, body_end = stream[body_start:body_start+n], body_start + n
        else:
            nxt = HTTP_RESP_RE.search(stream, body_start)
            body_end = nxt.start() if nxt else len(stream)
            body = stream[body_start:body_end]
        results.append((headers, body))
        pos = body_end if body_end > pos else hdr_end + 4
    return results''')

add_h2('5. 解压与按 Content-Type 落盘')
add_para('对每个截到的响应体，按 Content-Encoding 头判断是否需要 gzip/deflate 解压；'
         '然后查 Content-Type → 扩展名映射表（image/jpeg→jpg、image/png→png、'
         'image/x-icon→ico、image/svg+xml→svg、text/html→html、'
         'text/css→css、application/javascript→js …），'
         '按 "{kind}_{idx:03d}.{ext}" 命名写入 extracted/ 目录。')
add_code('''def decompress(body, encoding):
    enc = encoding.lower()
    if enc == "gzip":    return gzip.decompress(body)
    if enc == "deflate":
        try:    return zlib.decompress(body)
        except: return zlib.decompress(body, -zlib.MAX_WBITS)
    return body''')

add_h2('6. 运行脚本')
add_code('cd ~/Experiment/exp6 && .venv/bin/python restore.py')

# ============ 四、实验结果 ============
add_h1('四、实验结果')

add_h2('1. 还原结果统计')
report_text = (EXP_DIR / 'report.txt').read_text(encoding='utf-8').strip()
add_code(report_text)
add_para('结果分析：从 1331 个 HTTP 数据包中重组得到 88 条单向 TCP 流，'
         '成功还原出 43 个文件，其中：')
add_para('① 图片 23 个：包括 books.toscrape.com 首页书籍封面 jpg 缩略图（如 image_003.jpg 等，'
         '均为 ~10 KB 的 progressive JPEG，103×154 像素）以及该站点的 16×16 ICO favicon；')
add_para('② HTML 页面 20 个：包括 example.com、neverssl.com、books.toscrape.com/index.html 等，'
         '其中 51 294 字节的 html_010 ~ html_019 经验证恰好等于 books 首页的 Content-Length，'
         '说明字节级完整还原成功；')
add_para('③ 已使用 Linux 的 file 命令验证主要图片文件的"魔数"，确实被识别为合法 JPEG/MS Icon，'
         '可在任何图片查看器中正常打开。')

add_h2('2. 终端运行截图')
add_figure(EXP_DIR / 'terminal.jpg',
           '终端运行 restore.py 的输出：完成抓包→重组→解析→落盘的完整流程')
add_para('截图显示脚本依次完成"读取 1331 个数据包 → 重组 88 条单向流 → 解析每条流中的 HTTP 响应 → '
         '按 Content-Type 命名写出 extracted/" 全过程，最终还原 43 个文件并打印分类计数。')

add_h2('3. 还原文件浏览截图')
add_figure(EXP_DIR / 'extracted.jpg',
           'exp6/extracted/ 目录下还原出的文件（含书籍封面 jpg 缩略图、favicon.ico 与 html 等）')
add_para('从缩略图视图可以直观看到还原出的 jpg 图片即为 books.toscrape.com 首页展示的书籍封面，'
         '内容清晰、未损坏；favicon.ico 为标准 16×16 32-bit Windows 图标。'
         '这与 Wireshark 的 "File → Export Objects → HTTP" 导出结果一致，'
         '证明本实验的脚本可以替代 Wireshark 的 GUI 导出功能完成 HTTP 文件还原任务。')

add_h2('4. 实验小结')
add_para('（1）HTTP 文件还原本质上是"TCP 重组 + HTTP 报文切分 + 编码解码"的组合：'
         'TCP 重组要按方向化 5-tuple 与 Seq 排序拼接（处理乱序与重传）；'
         'HTTP 切分要正确识别响应起始行和头部边界，并按 Content-Length / chunked 截取主体；'
         '编码解码要支持 gzip / deflate（也可扩展 brotli）。')
add_para('（2）本实验在自有 60 秒 HTTP 流量样本上成功还原 43 个文件（23 图片 + 20 HTML），'
         '其中图片均通过 file 命令的格式校验，与 Wireshark Export Objects 结果对照一致，'
         '说明实现完备且正确。')
add_para('（3）对于 HTTPS / TLS 加密流量，本脚本无法直接还原，'
         '需先借助浏览器 SSLKEYLOGFILE 或服务器私钥得到会话密钥才能解密成功，'
         '这也是真实网络取证场景中"明文采集"日益困难的根本原因。')

doc.save(OUT)
print(f'已生成: {OUT}')

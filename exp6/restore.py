"""实验六：网络流量文件还原

输入  : http.pcap (Mihomo 接口抓取 tcp port 80 流量, 60s)
输出  : extracted/   —— 还原出的文件目录（图片优先，包含 jpg/png/gif/svg/ico/html/css/js 等）
        report.txt   —— 还原过程统计

实现思路：
  1) 按 5-tuple 分会话；对每条 TCP 流按 Seq 排序后拼接 payload，得到完整字节流；
  2) 在每条流上反复扫描 HTTP/1.x 响应起始标志 "HTTP/1." 并解析响应头；
  3) 根据 Content-Length / Transfer-Encoding: chunked 截取响应体；
  4) 解 gzip / deflate；按 Content-Type 分类落盘到 extracted/。
"""
from __future__ import annotations

import gzip
import re
import zlib
from collections import defaultdict
from pathlib import Path

from scapy.all import IP, TCP, rdpcap

EXP_DIR = Path(__file__).parent
PCAP = EXP_DIR / "http.pcap"
OUT_DIR = EXP_DIR / "extracted"
OUT_DIR.mkdir(exist_ok=True)

EXT_BY_CT = {
    "image/jpeg": "jpg", "image/jpg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/svg+xml": "svg",
    "image/x-icon": "ico", "image/vnd.microsoft.icon": "ico",
    "image/webp": "webp",
    "text/html": "html",
    "text/css": "css",
    "text/javascript": "js", "application/javascript": "js",
    "application/json": "json",
    "text/plain": "txt",
    "application/xml": "xml", "text/xml": "xml",
}


def reassemble_streams(pkts):
    """按方向化 5-tuple 收集 TCP 流，返回 dict[(src,sport,dst,dport)] -> bytes（按 seq 排序去重拼接）。"""
    streams = defaultdict(list)
    for pkt in pkts:
        if not (pkt.haslayer(IP) and pkt.haslayer(TCP)):
            continue
        ip, tcp = pkt[IP], pkt[TCP]
        payload = bytes(tcp.payload)
        if not payload:
            continue
        key = (ip.src, int(tcp.sport), ip.dst, int(tcp.dport))
        streams[key].append((int(tcp.seq), payload))
    out = {}
    for key, segs in streams.items():
        segs.sort()
        # 按 seq 顺序拼接（简单去重相同 seq 的重传）
        buf = bytearray()
        seen_seq = set()
        for seq, data in segs:
            if seq in seen_seq:
                continue
            seen_seq.add(seq)
            buf.extend(data)
        out[key] = bytes(buf)
    return out


HTTP_RESP_RE = re.compile(rb"HTTP/1\.[01] \d{3} ")


def parse_responses(stream: bytes):
    """从单条流的字节序列中切出 HTTP 响应，返回 [(headers_dict, body_bytes), ...]"""
    results = []
    pos = 0
    while True:
        m = HTTP_RESP_RE.search(stream, pos)
        if not m:
            break
        start = m.start()
        # 找到 \r\n\r\n
        hdr_end = stream.find(b"\r\n\r\n", start)
        if hdr_end == -1:
            break
        head = stream[start:hdr_end].decode("iso-8859-1", errors="replace")
        headers = {}
        lines = head.split("\r\n")
        status_line = lines[0]
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        body_start = hdr_end + 4
        # 计算 body 长度
        te = headers.get("transfer-encoding", "").lower()
        cl = headers.get("content-length")
        if te == "chunked":
            body, body_end = _read_chunked(stream, body_start)
        elif cl and cl.isdigit():
            length = int(cl)
            body = stream[body_start:body_start + length]
            body_end = body_start + length
        else:
            # 无长度信息：取到下一个响应起始或流末尾
            next_m = HTTP_RESP_RE.search(stream, body_start)
            body_end = next_m.start() if next_m else len(stream)
            body = stream[body_start:body_end]
        results.append((status_line, headers, body))
        pos = body_end if body_end > pos else hdr_end + 4
    return results


def _read_chunked(stream: bytes, start: int):
    body = bytearray()
    pos = start
    while pos < len(stream):
        crlf = stream.find(b"\r\n", pos)
        if crlf == -1:
            break
        size_str = stream[pos:crlf].split(b";")[0].strip()
        try:
            size = int(size_str, 16)
        except ValueError:
            break
        pos = crlf + 2
        if size == 0:
            # 跳过 trailer
            end_trailer = stream.find(b"\r\n", pos)
            if end_trailer != -1:
                pos = end_trailer + 2
            break
        body.extend(stream[pos:pos + size])
        pos += size + 2  # 跳过结尾 \r\n
    return bytes(body), pos


def decompress(body: bytes, encoding: str):
    if not encoding:
        return body
    enc = encoding.lower()
    try:
        if enc == "gzip":
            return gzip.decompress(body)
        if enc == "deflate":
            try:
                return zlib.decompress(body)
            except zlib.error:
                return zlib.decompress(body, -zlib.MAX_WBITS)
        if enc == "br":
            try:
                import brotli
                return brotli.decompress(body)
            except Exception:
                return body
    except Exception:
        return body
    return body


def main():
    print(f"读取 {PCAP} ...")
    pkts = rdpcap(str(PCAP))
    print(f"共 {len(pkts)} 个数据包")

    streams = reassemble_streams(pkts)
    print(f"重组得到 {len(streams)} 条 TCP 单向流（带 payload）")

    saved = []
    by_kind = defaultdict(int)
    for key, data in streams.items():
        if b"HTTP/1." not in data[:1024] and b"HTTP/1." not in data:
            continue
        for status, hdr, body in parse_responses(data):
            ct = hdr.get("content-type", "").split(";")[0].strip().lower()
            if not ct:
                continue
            ext = EXT_BY_CT.get(ct)
            if ext is None:
                # 通用 image/* 兜底
                if ct.startswith("image/"):
                    ext = ct.split("/", 1)[1]
                else:
                    continue
            body = decompress(body, hdr.get("content-encoding", ""))
            if not body:
                continue
            kind = "image" if ct.startswith("image/") else ext
            idx = by_kind[kind]
            by_kind[kind] += 1
            fname = OUT_DIR / f"{kind}_{idx:03d}.{ext}"
            fname.write_bytes(body)
            saved.append((fname.name, ct, len(body), key))

    print(f"\n共还原出 {len(saved)} 个文件，分类计数：{dict(by_kind)}")

    lines = [
        f"输入 pcap: {PCAP}",
        f"原始数据包: {len(pkts)}",
        f"TCP 单向流: {len(streams)}",
        f"还原文件总数: {len(saved)}",
        f"分类计数: {dict(by_kind)}",
        "",
        "前 30 个还原文件：",
        f"{'fname':<22} {'content-type':<24} {'size(B)':>8}  src->dst",
    ]
    for n, ct, sz, key in saved[:30]:
        s, sp, d, dp = key
        lines.append(f"{n:<22} {ct:<24} {sz:>8}  {s}:{sp} -> {d}:{dp}")
    text = "\n".join(lines)
    (EXP_DIR / "report.txt").write_text(text + "\n", encoding="utf-8")
    print("\n" + text)


if __name__ == "__main__":
    main()

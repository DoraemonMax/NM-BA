"""实验三：网络流量匿名化

输入  : 原始 pcap（默认 ../exp2/tcp10.pcap）
输出  : anonymization.pcap        （匿名化后的 10 个数据包）
        compare.txt              （前后对照表，10 行）
        verify.txt               （匿名化质量验证报告）

匿名化策略：
1) IP   : 确定性 SHA-256 映射到 172.16.0.0/12
2) MAC  : 确定性 SHA-256 映射到本地管理单播 (U/L=1, I/G=0)，避免真实 OUI 暴露
3) Port : 确定性 SHA-256 映射到动态/私有端口区间 49152-65535
4) Time : 以首包为基准做相对化 + ±300ms 抖动，强制单调不逆序
5) 校验 : 删除 IP/TCP/UDP 的 chksum 与 IP.len，由 scapy 重新计算
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import os
import random
from pathlib import Path

from scapy.all import (
    IP, IPv6, TCP, UDP, Ether, ICMP, Raw, conf, rdpcap, wrpcap,
)

# ---------- 确定性映射表 ----------
ip_mapping: dict[str, str] = {}
mac_mapping: dict[str, str] = {}
port_mapping: dict[int, int] = {}

PRIVATE_BASE = ipaddress.ip_network("172.16.0.0/12")  # RFC1918
PORT_LOW, PORT_HIGH = 49152, 65535
JITTER_SEC = 0.3


def _sha256_int(s: str | bytes) -> int:
    if isinstance(s, str):
        s = s.encode("utf-8")
    return int.from_bytes(hashlib.sha256(s).digest(), "big")


def map_ip(ip_str: str) -> str:
    if ip_str in ip_mapping:
        return ip_mapping[ip_str]
    x = _sha256_int(ip_str)
    fake_int = int(PRIVATE_BASE.network_address) + (x % PRIVATE_BASE.num_addresses)
    fake = str(ipaddress.IPv4Address(fake_int))
    ip_mapping[ip_str] = fake
    return fake


def map_mac(mac_str: str) -> str:
    if mac_str in mac_mapping:
        return mac_mapping[mac_str]
    h = hashlib.sha256(mac_str.encode("utf-8")).digest()
    b = bytearray(h[:6])
    b[0] = (b[0] & 0b1111_1100) | 0b0000_0010  # U/L=1, I/G=0
    fake = ":".join(f"{x:02x}" for x in b)
    mac_mapping[mac_str] = fake
    return fake


def map_port(port: int | None) -> int | None:
    if port is None:
        return None
    if port in port_mapping:
        return port_mapping[port]
    x = _sha256_int(str(port))
    fake = PORT_LOW + (x % (PORT_HIGH - PORT_LOW + 1))
    port_mapping[port] = fake
    return fake


def _drop_checksums_and_len(pkt):
    """删除可能失效的校验/长度字段，便于 scapy 重新计算并写出。"""
    if pkt.haslayer(IP):
        ip = pkt[IP]
        for f in ("chksum", "len"):
            if hasattr(ip, f):
                delattr(ip, f)
    if pkt.haslayer(IPv6):
        if hasattr(pkt[IPv6], "plen"):
            delattr(pkt[IPv6], "plen")
    for L in (TCP, UDP, ICMP):
        if pkt.haslayer(L):
            if hasattr(pkt[L], "chksum"):
                delattr(pkt[L], "chksum")


def anonymize_packet(pkt, base_time: float, prev_time_anon: float, rng: random.Random):
    """对单个数据包做匿名化，返回 (新数据包, 该包的匿名时间戳)。"""
    # 用 raw bytes 复制一份，避免修改原始引用
    new_pkt = pkt.__class__(bytes(pkt))

    # MAC
    if new_pkt.haslayer(Ether):
        e = new_pkt[Ether]
        e.src = map_mac(e.src)
        e.dst = map_mac(e.dst)

    # IPv4
    if new_pkt.haslayer(IP):
        ip = new_pkt[IP]
        ip.src = map_ip(ip.src)
        ip.dst = map_ip(ip.dst)
    # IPv6 (本实验数据集为 v4，这里仅保留兼容)
    if new_pkt.haslayer(IPv6):
        ip6 = new_pkt[IPv6]
        ip6.src = map_ip(ip6.src)
        ip6.dst = map_ip(ip6.dst)

    # L4 端口
    if new_pkt.haslayer(TCP):
        l4 = new_pkt[TCP]
        l4.sport = map_port(l4.sport)
        l4.dport = map_port(l4.dport)
    if new_pkt.haslayer(UDP):
        l4 = new_pkt[UDP]
        l4.sport = map_port(l4.sport)
        l4.dport = map_port(l4.dport)

    # 时间戳：相对化 + 抖动 + 单调约束
    # 以一个虚构的"匿名基准时间"代替真实绝对时间（清除绝对时间戳）
    # 这里使用 1700000000.0 (2023-11-15 UTC) 作为伪基准，便于 Wireshark 显示合理时间
    PSEUDO_BASE = 1700000000.0
    rel = float(pkt.time) - base_time
    jitter = rng.uniform(-JITTER_SEC, JITTER_SEC)
    new_time = PSEUDO_BASE + rel + jitter
    if new_time <= prev_time_anon:
        new_time = prev_time_anon + 1e-3
    new_pkt.time = new_time

    _drop_checksums_and_len(new_pkt)
    return new_pkt, new_time


def fmt_row(idx, pkt):
    """提取 (timestamp, src_ip, dst_ip, sport, dport, proto) 用于对照打印。"""
    ts = f"{float(pkt.time):.6f}"
    src = dst = "-"
    if pkt.haslayer(IP):
        src, dst = pkt[IP].src, pkt[IP].dst
    elif pkt.haslayer(IPv6):
        src, dst = pkt[IPv6].src, pkt[IPv6].dst
    sport = dport = "-"
    proto = pkt.lastlayer().name
    if pkt.haslayer(TCP):
        sport, dport, proto = pkt[TCP].sport, pkt[TCP].dport, "TCP"
    elif pkt.haslayer(UDP):
        sport, dport, proto = pkt[UDP].sport, pkt[UDP].dport, "UDP"
    elif pkt.haslayer(ICMP):
        proto = "ICMP"
    return f"[{idx:2d}] ts={ts} {src:>15s}:{str(sport):>5s} -> {dst:>15s}:{str(dport):>5s} {proto}"


def verify(out_pcap: Path) -> str:
    """质量验证：检查 IP/MAC/Port/时间戳是否符合匿名化规范。"""
    pkts = rdpcap(str(out_pcap))
    issues = []
    last_t = -1.0
    for i, p in enumerate(pkts, 1):
        # IP 必须落在 172.16.0.0/12
        if p.haslayer(IP):
            for f in ("src", "dst"):
                addr = ipaddress.IPv4Address(getattr(p[IP], f))
                if addr not in PRIVATE_BASE:
                    issues.append(f"包 {i} {f}={addr} 不在 172.16.0.0/12")
        # MAC 必须 U/L=1 且 I/G=0
        if p.haslayer(Ether):
            for f in ("src", "dst"):
                mac = getattr(p[Ether], f)
                first = int(mac.split(":")[0], 16)
                if not (first & 0b10) or (first & 0b01):
                    issues.append(f"包 {i} {f}={mac} 不是本地管理单播")
        # 端口必须落在 [49152, 65535]
        for L in (TCP, UDP):
            if p.haslayer(L):
                for f in ("sport", "dport"):
                    port = getattr(p[L], f)
                    if not (PORT_LOW <= port <= PORT_HIGH):
                        issues.append(f"包 {i} {f}={port} 不在动态端口范围")
        # 时间戳单调
        t = float(p.time)
        if t < last_t:
            issues.append(f"包 {i} 时间戳 {t} 小于前一包 {last_t}（逆序）")
        last_t = t

    lines = [
        f"匿名化质量验证报告  (共 {len(pkts)} 个数据包)",
        "=" * 60,
        f"(1) IPv4 是否全部落在 172.16.0.0/12  : {'是' if not any('172' in x or '不在 172' in x for x in issues if 'src' in x or 'dst' in x) else '否'}",
        f"(2) MAC 是否全部为本地管理单播          : {'是' if not any('单播' in x for x in issues) else '否'}",
        f"(3) 端口是否全部落在 49152-65535       : {'是' if not any('动态端口' in x for x in issues) else '否'}",
        f"(4) 时间戳是否单调不逆序                : {'是' if not any('逆序' in x for x in issues) else '否'}",
        "",
        "详细问题清单：" + ("无" if not issues else ""),
    ]
    lines.extend(f"  - {x}" for x in issues)
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-i", "--input", default="../exp2/tcp10.pcap",
                    help="输入 pcap，默认使用实验二的 tcp10.pcap")
    ap.add_argument("-o", "--output", default="anonymization.pcap")
    ap.add_argument("-n", "--count", type=int, default=10)
    ap.add_argument("--seed", type=int, default=20260424,
                    help="抖动随机种子，固定后结果可复现")
    args = ap.parse_args()

    in_path = Path(args.input).resolve()
    out_path = Path(args.output).resolve()
    print(f"读取输入：{in_path}")
    pkts = rdpcap(str(in_path))[: args.count]
    print(f"共读取 {len(pkts)} 个数据包")

    rng = random.Random(args.seed)
    base_time = float(pkts[0].time)
    out = []
    last_t = -1.0
    for p in pkts:
        np, nt = anonymize_packet(p, base_time, last_t, rng)
        out.append(np)
        last_t = nt

    wrpcap(str(out_path), out)
    print(f"已写出：{out_path}  ({len(out)} 包)")

    # ---- 对照输出 ----
    cmp_lines = ["原始 / 匿名化 数据包对照（时间戳 + IP + 端口 + 协议）",
                 "=" * 78]
    for i, (o, n) in enumerate(zip(pkts, out), 1):
        cmp_lines.append("原始 " + fmt_row(i, o))
        cmp_lines.append("匿名 " + fmt_row(i, n))
        cmp_lines.append("-" * 78)
    cmp_text = "\n".join(cmp_lines)
    print("\n" + cmp_text)
    Path("compare.txt").write_text(cmp_text + "\n", encoding="utf-8")

    # ---- 映射表打印（确认确定性） ----
    map_lines = ["\n确定性映射表（同一原值 -> 同一匿名值）",
                 "-" * 60,
                 "[IP]"]
    for k, v in ip_mapping.items():
        map_lines.append(f"  {k:>15s}  ->  {v}")
    map_lines.append("[MAC]")
    for k, v in mac_mapping.items():
        map_lines.append(f"  {k}  ->  {v}")
    map_lines.append("[Port]")
    for k, v in port_mapping.items():
        map_lines.append(f"  {k:>5d}  ->  {v}")
    map_text = "\n".join(map_lines)
    print(map_text)
    Path("mapping.txt").write_text(map_text + "\n", encoding="utf-8")

    # ---- 验证 ----
    report = verify(out_path)
    print("\n" + report)
    Path("verify.txt").write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

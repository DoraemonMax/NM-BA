"""实验五：网络流量抽样

实现三种抽样方法（实验要求"任选二种"，本实验全部完成）：
  1) 周期抽样 (Periodic):  每 N 个数据包取 1 个
  2) 随机抽样 (Random):    伯努利抽样，每包独立以概率 P 命中
  3) 掩码抽样 (Mask):      在原始字节流的指定 bit 区间上做位模式匹配

输入  : ../exp4/traffic.pcap   (28 070 个数据包)
输出  : traffic_periodic.pcap, traffic_random.pcap, traffic_mask.pcap
        sampling_stats.txt    —— 抽样前后协议分布对比
"""
from __future__ import annotations

import random
from pathlib import Path

from scapy.all import IP, IPv6, TCP, UDP, rdpcap, wrpcap

random.seed(20251024)  # 复现实验

EXP_DIR = Path(__file__).parent
SRC = EXP_DIR.parent / "exp4" / "traffic.pcap"

PERIODIC_N = 50
RANDOM_P = 0.30
MASK_START_BIT = 32   # 本实验 traffic.pcap 为 Raw-IP 链路层（Mihomo TUN 无以太网头），
                      # bit 32 起的 3 位落在 IP Identification 字段高位，分布近似均匀，
                      # 适合演示掩码抽样；理论命中率约 1/8 ≈ 12.5%
MASK_LEN = 3
MASK_PATTERN = 0b111


def extract_bits(raw: bytes, start_bit: int, length: int):
    """从 raw 中提取 [start_bit, start_bit+length) 这 length 位（高位在前）。"""
    end_bit = start_bit + length
    start_byte = start_bit // 8
    end_byte = (end_bit - 1) // 8
    if end_byte >= len(raw):
        return None
    segment = raw[start_byte:end_byte + 1]
    seg_int = int.from_bytes(segment, byteorder="big")
    seg_bits = 8 * len(segment)
    offset_in_seg = start_bit - start_byte * 8
    shift = seg_bits - (offset_in_seg + length)
    return (seg_int >> shift) & ((1 << length) - 1)


def periodic_sample(pkts, n=PERIODIC_N):
    return [p for i, p in enumerate(pkts) if i % n == 0]


def random_sample(pkts, p=RANDOM_P):
    return [pkt for pkt in pkts if random.random() <= p]


def mask_sample(pkts, start_bit=MASK_START_BIT, length=MASK_LEN, pattern=MASK_PATTERN):
    out = []
    for pkt in pkts:
        v = extract_bits(bytes(pkt), start_bit, length)
        if v is not None and v == pattern:
            out.append(pkt)
    return out


def proto_dist(pkts):
    n = len(pkts)
    tcp = sum(1 for p in pkts if p.haslayer(TCP))
    udp = sum(1 for p in pkts if p.haslayer(UDP))
    v4 = sum(1 for p in pkts if p.haslayer(IP))
    v6 = sum(1 for p in pkts if p.haslayer(IPv6))
    other = n - tcp - udp
    return {
        "total": n,
        "tcp": tcp, "udp": udp, "other": other,
        "ipv4": v4, "ipv6": v6,
        "tcp_ratio": tcp / n if n else 0.0,
        "udp_ratio": udp / n if n else 0.0,
    }


def fmt_dist(name, d):
    return (f"{name:<14} 包数={d['total']:>6}  "
            f"TCP={d['tcp']:>5} ({d['tcp_ratio']*100:5.2f}%)  "
            f"UDP={d['udp']:>5} ({d['udp_ratio']*100:5.2f}%)  "
            f"其他={d['other']:>4}  IPv4={d['ipv4']}  IPv6={d['ipv6']}")


def main():
    print(f"读取原始 pcap: {SRC}")
    pkts = rdpcap(str(SRC))
    orig = proto_dist(pkts)
    print(f"原始数据包数: {orig['total']}")

    print(f"\n[1] 周期抽样 N={PERIODIC_N} ...")
    p_pkts = periodic_sample(pkts)
    wrpcap(str(EXP_DIR / "traffic_periodic.pcap"), p_pkts)
    p_d = proto_dist(p_pkts)

    print(f"[2] 随机抽样 P={RANDOM_P} (seed=20251024) ...")
    r_pkts = random_sample(pkts)
    wrpcap(str(EXP_DIR / "traffic_random.pcap"), r_pkts)
    r_d = proto_dist(r_pkts)

    print(f"[3] 掩码抽样 start_bit={MASK_START_BIT}, mask_len={MASK_LEN}, pattern=0b{MASK_PATTERN:0{MASK_LEN}b} ...")
    m_pkts = mask_sample(pkts)
    wrpcap(str(EXP_DIR / "traffic_mask.pcap"), m_pkts)
    m_d = proto_dist(m_pkts)

    lines = [
        f"输入 pcap: {SRC}",
        f"抽样配置: 周期 N={PERIODIC_N};  随机 P={RANDOM_P} (seed=20251024);  "
        f"掩码 start_bit={MASK_START_BIT} length={MASK_LEN} pattern=0b{MASK_PATTERN:0{MASK_LEN}b}",
        "",
        fmt_dist("原始", orig),
        fmt_dist("周期抽样", p_d),
        fmt_dist("随机抽样", r_d),
        fmt_dist("掩码抽样", m_d),
        "",
        "抽样率与协议分布偏差：",
        f"  周期: 抽样率 {p_d['total']/orig['total']*100:5.2f}%  "
        f"TCP 偏差 {abs(p_d['tcp_ratio']-orig['tcp_ratio'])*100:5.2f}%  "
        f"UDP 偏差 {abs(p_d['udp_ratio']-orig['udp_ratio'])*100:5.2f}%",
        f"  随机: 抽样率 {r_d['total']/orig['total']*100:5.2f}%  "
        f"TCP 偏差 {abs(r_d['tcp_ratio']-orig['tcp_ratio'])*100:5.2f}%  "
        f"UDP 偏差 {abs(r_d['udp_ratio']-orig['udp_ratio'])*100:5.2f}%",
        f"  掩码: 抽样率 {m_d['total']/orig['total']*100:5.2f}%  "
        f"TCP 偏差 {abs(m_d['tcp_ratio']-orig['tcp_ratio'])*100:5.2f}%  "
        f"UDP 偏差 {abs(m_d['udp_ratio']-orig['udp_ratio'])*100:5.2f}%",
    ]
    text = "\n".join(lines)
    print("\n" + text)
    (EXP_DIR / "sampling_stats.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

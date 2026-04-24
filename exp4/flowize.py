"""实验四：网络流量会话重组

输入  : traffic.pcap (28k+ 数据包)
输出  : flows.csv  —— 流特征数据集（每行一条流），≥1000 条记录
        summary.txt —— 总体统计与示例流

组流算法:
  - 五元组定义: (src_ip, src_port, dst_ip, dst_port, l4_proto, ip_version)
  - 双向流: 同一对端点的正反向五元组归并到同一会话；
            采用规范化键 (min(ep1,ep2), max(ep1,ep2), proto, ipv) 做字典 key
  - 空闲超时: 30 s，超过该阈值则该会话终止，新到达的同五元组数据包归入新会话
  - 仅处理 TCP / UDP，IPv4 / IPv6 双协议栈

每条流输出特征:
  src_ip, src_port, dst_ip, dst_port, proto, ip_version,
  packet_count, byte_count, duration, byte_per_packet,
  iat_mean, iat_max, iat_std, ip_len_total
"""
from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

from scapy.all import IP, IPv6, TCP, UDP, rdpcap

IDLE_TIMEOUT = 30.0  # seconds


def extract_5tuple(pkt):
    """抽取 (src_ip, sport, dst_ip, dport, proto, ipv, ip_len)；不是 TCP/UDP 返回 None。"""
    if pkt.haslayer(IP):
        ipv = 4
        l3 = pkt[IP]
        ip_len = int(l3.len)
    elif pkt.haslayer(IPv6):
        ipv = 6
        l3 = pkt[IPv6]
        ip_len = int(l3.plen) + 40  # 40 字节固定头 + payload
    else:
        return None
    if pkt.haslayer(TCP):
        l4 = pkt[TCP]
        proto = "TCP"
    elif pkt.haslayer(UDP):
        l4 = pkt[UDP]
        proto = "UDP"
    else:
        return None
    return (str(l3.src), int(l4.sport), str(l3.dst), int(l4.dport), proto, ipv, ip_len)


def canonical_key(src, sport, dst, dport, proto, ipv):
    """正反向 5-tuple 归并：以 (ip,port) 元组的字典序确定方向。"""
    a = (src, sport)
    b = (dst, dport)
    if a <= b:
        return (a, b, proto, ipv)
    return (b, a, proto, ipv)


class Flow:
    __slots__ = ("key", "first_pkt_5tuple", "times", "ip_lens", "wire_lens")

    def __init__(self, key, first_5tuple):
        self.key = key
        self.first_pkt_5tuple = first_5tuple
        self.times = []
        self.ip_lens = []
        self.wire_lens = []

    def add(self, ts, ip_len, wire_len):
        self.times.append(ts)
        self.ip_lens.append(ip_len)
        self.wire_lens.append(wire_len)

    @property
    def last_time(self):
        return self.times[-1]

    def features(self):
        n = len(self.times)
        bytes_total = sum(self.wire_lens)
        ip_len_total = sum(self.ip_lens)
        duration = self.times[-1] - self.times[0]
        bpp = bytes_total / n if n else 0.0
        if n >= 2:
            iats = [self.times[i] - self.times[i - 1] for i in range(1, n)]
            iat_mean = sum(iats) / len(iats)
            iat_max = max(iats)
            iat_std = statistics.pstdev(iats)
        else:
            iat_mean = iat_max = iat_std = 0.0
        s = self.first_pkt_5tuple
        return {
            "src_ip": s[0], "src_port": s[1],
            "dst_ip": s[2], "dst_port": s[3],
            "proto":  s[4], "ip_version": s[5],
            "packet_count":   n,
            "byte_count":     bytes_total,
            "ip_len_total":   ip_len_total,
            "duration":       round(duration, 6),
            "byte_per_packet": round(bpp, 3),
            "iat_mean":       round(iat_mean, 6),
            "iat_max":        round(iat_max, 6),
            "iat_std":        round(iat_std, 6),
        }


def reassemble(pkts, idle_timeout=IDLE_TIMEOUT, bidirectional=True):
    """主组流过程：按时间顺序遍历数据包，根据空闲超时切分会话。

    bidirectional=True : 双向归并（会话流，CIC/Bro 风格）
    bidirectional=False: 单向流（NetFlow / IPFIX 风格，每方向独立）
    """
    pkts = sorted(pkts, key=lambda p: float(p.time))
    active: dict[tuple, Flow] = {}
    finished: list[Flow] = []

    for pkt in pkts:
        meta = extract_5tuple(pkt)
        if meta is None:
            continue
        src, sport, dst, dport, proto, ipv, ip_len = meta
        ts = float(pkt.time)
        wire_len = len(pkt)
        if bidirectional:
            key = canonical_key(src, sport, dst, dport, proto, ipv)
        else:
            key = (src, sport, dst, dport, proto, ipv)

        flow = active.get(key)
        if flow is not None and ts - flow.last_time > idle_timeout:
            finished.append(flow)
            flow = None
            del active[key]

        if flow is None:
            flow = Flow(key, (src, sport, dst, dport, proto, ipv))
            active[key] = flow
        flow.add(ts, ip_len, wire_len)

    finished.extend(active.values())
    return finished


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-i", "--input", default="traffic.pcap")
    ap.add_argument("-o", "--output", default="flows.csv")
    ap.add_argument("--idle", type=float, default=IDLE_TIMEOUT)
    ap.add_argument("--unidirectional", action="store_true",
                    help="按 5-tuple 单向分流（NetFlow 风格）；默认双向归并")
    args = ap.parse_args()

    print(f"读取 {args.input} ...")
    pkts = rdpcap(args.input)
    print(f"共 {len(pkts)} 个数据包")

    flows = reassemble(pkts, idle_timeout=args.idle,
                       bidirectional=not args.unidirectional)
    mode = "单向 5-tuple" if args.unidirectional else "双向会话"
    print(f"重组得到 {len(flows)} 条{mode}流（空闲超时 {args.idle}s）")

    fields = ["src_ip", "src_port", "dst_ip", "dst_port", "proto", "ip_version",
              "packet_count", "byte_count", "ip_len_total", "duration",
              "byte_per_packet", "iat_mean", "iat_max", "iat_std"]
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for fl in flows:
            w.writerow(fl.features())
    print(f"已写出 CSV: {args.output}")

    # 总体统计
    tcp_flows = [f for f in flows if f.first_pkt_5tuple[4] == "TCP"]
    udp_flows = [f for f in flows if f.first_pkt_5tuple[4] == "UDP"]
    v4_flows = [f for f in flows if f.first_pkt_5tuple[5] == 4]
    v6_flows = [f for f in flows if f.first_pkt_5tuple[5] == 6]
    total_pkts = sum(len(f.times) for f in flows)
    total_bytes = sum(sum(f.wire_lens) for f in flows)

    summary = [
        f"输入 pcap: {args.input}",
        f"原始数据包总数: {len(pkts)}",
        f"参与组流的 TCP/UDP 数据包: {total_pkts}",
        f"重组得到的会话流数: {len(flows)}",
        f"  TCP 流: {len(tcp_flows)}",
        f"  UDP 流: {len(udp_flows)}",
        f"  IPv4 流: {len(v4_flows)}",
        f"  IPv6 流: {len(v6_flows)}",
        f"总字节数: {total_bytes}",
        f"空闲超时阈值: {args.idle}s",
        f"组流模式: {mode}",
        "",
        "Top 10 流（按字节数排序）：",
    ]
    flows_by_bytes = sorted(flows,
                             key=lambda f: sum(f.wire_lens),
                             reverse=True)[:10]
    summary.append(f"{'src':<22} {'dst':<22} {'proto':<5} {'pkts':>6} {'bytes':>10} {'dur(s)':>8}")
    for fl in flows_by_bytes:
        s = fl.first_pkt_5tuple
        d = fl.times[-1] - fl.times[0]
        b = sum(fl.wire_lens)
        n = len(fl.times)
        summary.append(f"{s[0]+':'+str(s[1]):<22} {s[2]+':'+str(s[3]):<22} "
                        f"{s[4]:<5} {n:>6} {b:>10} {d:>8.3f}")

    text = "\n".join(summary)
    print("\n" + text)
    Path("summary.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

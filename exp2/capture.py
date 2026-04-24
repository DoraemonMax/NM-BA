"""实验二：网络流量采集
完成四个目标：
 1) 列出网络接口及其参数
 2) 采集指定 IP 的数据包 -> host.pcap
 3) 采集端口 80 的数据包 -> port80.pcap
 4) 采集 10 个 TCP 数据包 -> tcp10.pcap
"""

import argparse
import sys

import netifaces
from scapy.all import IP, IPv6, TCP, UDP, ICMP, conf, get_if_list, sniff, wrpcap


def list_interfaces():
    """目标(1)：打印所有网络接口及其 IP/掩码/MAC 等信息。"""
    print("=" * 60)
    print("目标(1) 可用网络接口：")
    print("=" * 60)
    for iface in get_if_list():
        print(f"\n接口名: {iface}")
        try:
            addrs = netifaces.ifaddresses(iface)
        except ValueError as e:
            print(f"  无法获取参数: {e}")
            continue

        if netifaces.AF_LINK in addrs:
            mac = addrs[netifaces.AF_LINK][0].get("addr", "N/A")
            print(f"  MAC : {mac}")
        if netifaces.AF_INET in addrs:
            for a in addrs[netifaces.AF_INET]:
                print(f"  IPv4: {a.get('addr')}  掩码: {a.get('netmask')}"
                      f"  广播: {a.get('broadcast', 'N/A')}")
        else:
            print("  IPv4: 无")
        if netifaces.AF_INET6 in addrs:
            for a in addrs[netifaces.AF_INET6]:
                print(f"  IPv6: {a.get('addr')}")

    # scapy 的 conf.ifaces 包含更友好的描述
    print("\n--- scapy conf.ifaces ---")
    print(conf.ifaces)


def _print_packet_ports(packets, title):
    """打印前 10 个数据包的源/目的端口。"""
    print(f"\n>>> {title}：前 10 个数据包的端口信息")
    for i, pkt in enumerate(packets[:10], 1):
        sport = dport = "-"
        if pkt.haslayer(TCP):
            sport, dport = pkt[TCP].sport, pkt[TCP].dport
            proto = "TCP"
        elif pkt.haslayer(UDP):
            sport, dport = pkt[UDP].sport, pkt[UDP].dport
            proto = "UDP"
        else:
            proto = pkt.lastlayer().name
        src = pkt[IP].src if pkt.haslayer(IP) else (pkt[IPv6].src if pkt.haslayer(IPv6) else "?")
        dst = pkt[IP].dst if pkt.haslayer(IP) else (pkt[IPv6].dst if pkt.haslayer(IPv6) else "?")
        print(f"  [{i:2d}] {proto:4s}  {src}:{sport}  ->  {dst}:{dport}")


def capture_host(iface, target_ip, count=20):
    """目标(2)：抓取与 target_ip 相关的包。"""
    print("\n" + "=" * 60)
    print(f"目标(2) 抓取 host {target_ip} 的数据包 (count={count}) -> host.pcap")
    print("=" * 60)
    flt = f"host {target_ip}"
    pkts = sniff(iface=iface, filter=flt, count=count, promisc=True)
    wrpcap("host.pcap", pkts)
    print(f"已保存 {len(pkts)} 个数据包至 host.pcap")
    _print_packet_ports(pkts, "host.pcap")


def capture_port80(iface, count=20):
    """目标(3)：抓取端口 80 的包。"""
    print("\n" + "=" * 60)
    print(f"目标(3) 抓取端口 80 的数据包 (count={count}) -> port80.pcap")
    print("=" * 60)
    flt = "tcp port 80 or udp port 80"
    pkts = sniff(iface=iface, filter=flt, count=count, promisc=True)
    wrpcap("port80.pcap", pkts)
    print(f"已保存 {len(pkts)} 个数据包至 port80.pcap")
    _print_packet_ports(pkts, "port80.pcap")


def capture_tcp10(iface):
    """目标(4)：抓取 10 个 TCP 包，输出长度和协议。"""
    print("\n" + "=" * 60)
    print("目标(4) 抓取 10 个 TCP 数据包 -> tcp10.pcap")
    print("=" * 60)
    pkts = sniff(iface=iface, filter="tcp", count=10, promisc=True)
    wrpcap("tcp10.pcap", pkts)
    print(f"已保存 {len(pkts)} 个数据包至 tcp10.pcap")
    print("\n>>> 数据包长度与协议：")
    for i, pkt in enumerate(pkts, 1):
        proto = "TCP"
        if pkt.haslayer(IP):
            l3 = pkt[IP]
            proto_num = l3.proto
            proto_map = {6: "TCP", 17: "UDP", 1: "ICMP"}
            proto = proto_map.get(proto_num, str(proto_num))
        print(f"  [{i:2d}] 长度={len(pkt):4d} 字节  协议={proto}  摘要={pkt.summary()}")


def main():
    parser = argparse.ArgumentParser(description="实验二：网络流量采集")
    parser.add_argument("-i", "--iface", default="enp3s0", help="抓包网卡 (默认 enp3s0)")
    parser.add_argument("--ip", default="180.101.50.242",
                        help="目标(2) 抓取的 host IP，默认 baidu.com 的 IP")
    parser.add_argument("--count", type=int, default=20,
                        help="目标(2)(3) 抓包数量上限，默认 20")
    parser.add_argument("--task", choices=["all", "1", "2", "3", "4"], default="all")
    args = parser.parse_args()

    if args.task in ("all", "1"):
        list_interfaces()
    if args.task in ("all", "2"):
        capture_host(args.iface, args.ip, args.count)
    if args.task in ("all", "3"):
        capture_port80(args.iface, args.count)
    if args.task in ("all", "4"):
        capture_tcp10(args.iface)


if __name__ == "__main__":
    try:
        main()
    except PermissionError:
        print("需要 root 权限运行：sudo -E .venv/bin/python capture.py", file=sys.stderr)
        sys.exit(1)

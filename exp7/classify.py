"""实验七：网络流量分类

数据来源：实验四 exp4/traffic.pcap + 实验六 exp6/http.pcap，合并后重新组流。
标注规则（基于"知名端口"，作为有监督学习的 ground truth）：
    - HTTP   : TCP/80
    - HTTPS  : TCP/443
    - DNS    : UDP/53
    - QUIC   : UDP/443
    - Other  : 其余
特征工程：在每条单向流上抽取 12 维统计特征（Bro/CIC 风格的子集）。
模型：RandomForest（主模型）+ LogisticRegression（基线）；5 折交叉验证。
评估：分类准确率、macro-F1、classification_report、confusion_matrix。

输出：
    features.csv       —— 带 label 列的特征数据集
    classification.txt —— 模型评估结果
    confusion.png      —— 混淆矩阵图（RandomForest）
"""
from __future__ import annotations

import statistics
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scapy.all import IP, IPv6, TCP, UDP, rdpcap
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report, confusion_matrix, f1_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

EXP_DIR = Path(__file__).parent
SRC_PCAPS = [
    EXP_DIR.parent / "exp4" / "traffic.pcap",
    EXP_DIR.parent / "exp6" / "http.pcap",
]
IDLE_TIMEOUT = 5.0


def label_of(proto, sport, dport):
    if proto == "TCP":
        if 80 in (sport, dport):  return "HTTP"
        if 443 in (sport, dport): return "HTTPS"
    if proto == "UDP":
        if 53 in (sport, dport):  return "DNS"
        if 443 in (sport, dport): return "QUIC"
    return "Other"


def extract_5tuple(pkt):
    if pkt.haslayer(IP):
        ipv, l3, ip_len = 4, pkt[IP], int(pkt[IP].len)
    elif pkt.haslayer(IPv6):
        ipv, l3 = 6, pkt[IPv6]; ip_len = int(l3.plen) + 40
    else:
        return None
    if pkt.haslayer(TCP):
        l4, proto = pkt[TCP], "TCP"
    elif pkt.haslayer(UDP):
        l4, proto = pkt[UDP], "UDP"
    else:
        return None
    return (str(l3.src), int(l4.sport), str(l3.dst),
            int(l4.dport), proto, ipv, ip_len)


class Flow:
    __slots__ = ("five", "times", "ip_lens", "wire_lens")

    def __init__(self, five):
        self.five = five
        self.times = []; self.ip_lens = []; self.wire_lens = []

    def add(self, ts, ip_len, wire_len):
        self.times.append(ts); self.ip_lens.append(ip_len); self.wire_lens.append(wire_len)

    @property
    def last(self):
        return self.times[-1]

    def features(self):
        n = len(self.times)
        bytes_total = sum(self.wire_lens)
        ip_len_total = sum(self.ip_lens)
        duration = self.times[-1] - self.times[0]
        bpp = bytes_total / n
        if n >= 2:
            iats = [self.times[i] - self.times[i-1] for i in range(1, n)]
            iat_mean = sum(iats)/len(iats); iat_max = max(iats)
            iat_min = min(iats); iat_std = statistics.pstdev(iats)
        else:
            iat_mean = iat_max = iat_min = iat_std = 0.0
        plens = self.wire_lens
        plen_min, plen_max = min(plens), max(plens)
        plen_std = statistics.pstdev(plens) if n > 1 else 0.0
        s = self.five
        return {
            "src_port": s[1], "dst_port": s[3], "proto": s[4], "ip_version": s[5],
            "packet_count": n, "byte_count": bytes_total, "ip_len_total": ip_len_total,
            "duration": round(duration, 6), "byte_per_packet": round(bpp, 3),
            "plen_min": plen_min, "plen_max": plen_max, "plen_std": round(plen_std, 3),
            "iat_mean": round(iat_mean, 6), "iat_max": round(iat_max, 6),
            "iat_min": round(iat_min, 6), "iat_std": round(iat_std, 6),
            "label": label_of(s[4], s[1], s[3]),
        }


def reassemble(pkts, idle=IDLE_TIMEOUT):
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
    return finished


def build_dataset():
    all_pkts = []
    for p in SRC_PCAPS:
        if p.exists():
            print(f"读取 {p} ...")
            all_pkts.extend(rdpcap(str(p)))
    print(f"合并后数据包: {len(all_pkts)}")
    flows = reassemble(all_pkts)
    rows = [f.features() for f in flows]
    df = pd.DataFrame(rows)
    print(f"重组得到 {len(df)} 条流，类别分布：\n{df['label'].value_counts()}")
    df.to_csv(EXP_DIR / "features.csv", index=False)
    print(f"已写出 features.csv（{len(df)} 行）")
    return df


def evaluate(df: pd.DataFrame):
    feature_cols = [c for c in df.columns
                    if c not in ("label", "proto", "src_port", "dst_port")]
    df = df.copy()
    df["proto_tcp"] = (df["proto"] == "TCP").astype(int)
    feature_cols += ["proto_tcp"]

    X = df[feature_cols].values.astype(float)
    y = df["label"].values
    classes = sorted(set(y))
    print(f"\n特征列 ({len(feature_cols)}): {feature_cols}")
    print(f"标签 ({len(classes)}): {classes}")

    out = []
    out.append(f"样本数: {len(df)}, 特征数: {len(feature_cols)}, 类别: {classes}")
    out.append(f"类别分布: {dict(Counter(y))}")
    out.append("")

    rf = RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                random_state=42, n_jobs=-1)
    lr = Pipeline([("sc", StandardScaler()),
                   ("clf", LogisticRegression(max_iter=2000,
                                              class_weight="balanced"))])

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for name, clf in [("RandomForest", rf), ("LogisticRegression", lr)]:
        acc_scores = cross_val_score(clf, X, y, cv=skf, scoring="accuracy", n_jobs=-1)
        f1_scores = cross_val_score(clf, X, y, cv=skf, scoring="f1_macro", n_jobs=-1)
        line = (f"[5-fold CV] {name:<20} "
                f"accuracy={acc_scores.mean()*100:6.2f}% (+/-{acc_scores.std()*100:.2f}%)  "
                f"macro-F1={f1_scores.mean():.4f}")
        print(line); out.append(line)

    # 70/30 split + classification_report + confusion matrix on RF
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y)
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    out.append("")
    out.append(f"[70/30 hold-out, RandomForest]")
    out.append(f"  accuracy = {accuracy_score(y_test, y_pred)*100:.2f}%")
    out.append(f"  macro-F1 = {f1_score(y_test, y_pred, average='macro'):.4f}")
    out.append("")
    out.append("classification_report:")
    out.append(classification_report(y_test, y_pred, digits=4))

    cm = confusion_matrix(y_test, y_pred, labels=classes)
    out.append("confusion_matrix (rows=truth, cols=pred):")
    out.append("         " + "  ".join(f"{c:>8}" for c in classes))
    for i, c in enumerate(classes):
        out.append(f"{c:>8} " + "  ".join(f"{v:>8}" for v in cm[i]))

    # 特征重要性
    importances = rf.feature_importances_
    idx_sorted = np.argsort(importances)[::-1]
    out.append("")
    out.append("RandomForest 特征重要性 Top10：")
    for i in idx_sorted[:10]:
        out.append(f"  {feature_cols[i]:<20} {importances[i]:.4f}")

    text = "\n".join(out)
    print("\n" + text)
    (EXP_DIR / "classification.txt").write_text(text + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    disp = ConfusionMatrixDisplay(cm, display_labels=classes)
    disp.plot(ax=ax, cmap="Blues", values_format="d", colorbar=False)
    ax.set_title("RandomForest Confusion Matrix (70/30 hold-out)")
    plt.xticks(rotation=30); plt.tight_layout()
    plt.savefig(EXP_DIR / "confusion.png", dpi=140)
    print(f"已保存混淆矩阵图: {EXP_DIR/'confusion.png'}")


def main():
    df = build_dataset()
    evaluate(df)


if __name__ == "__main__":
    main()

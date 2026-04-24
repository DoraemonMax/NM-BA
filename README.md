# 网络测量与行为分析 — 实验代码集

> 《网络测量与行为分析》课程 6 个实验（流量采集 / 匿名化 / 会话重组 / 抽样 / 文件还原 / 分类）的完整代码 + 报告生成脚本。
>
> 平台：**Arch Linux**，Python 3.12，[uv](https://github.com/astral-sh/uv) 管理虚拟环境，所有抓包基于 [scapy](https://scapy.net)。

---

## 📁 目录结构

```
.
├── exp2/   实验二：网络流量采集（接口枚举 / sniff / BPF 过滤）
├── exp3/   实验三：网络流量匿名化（IP 前缀保持 + 端口随机化）
├── exp4/   实验四：网络流量会话重组（5-tuple 单/双向流，超时切流）
├── exp5/   实验五：网络流量抽样（周期 / 随机 / 哈希掩码）
├── exp6/   实验六：网络流量文件还原（TCP 重组 + HTTP body 解码）
├── exp7/   实验七：网络流量分类（CIC 风格统计特征 + RandomForest）
├── .gitignore
└── README.md
```

每个 `expN/` 内部均为独立 Python 项目（`pyproject.toml` + `uv.lock`），互不耦合。

---

## 🛠 环境准备

### 1. 安装系统依赖

```bash
sudo pacman -S python uv libpcap tcpdump wireshark-cli
```

### 2. 抓包权限（一次性）

scapy 抓包需 raw socket 权限。推荐给 Python 解释器加 capability，避免 `sudo`：

```bash
# 找到 uv 管理的解释器路径
PYBIN=$(uv python find 3.12)
sudo setcap cap_net_raw,cap_net_admin=eip "$PYBIN"
```

### 3. 设置个人信息（可选）

报告生成脚本会从环境变量读取学号 / 姓名，未设置时使用占位 `<your-id>` / `<your-name>`：

```bash
export STUDENT_ID="20240001"
export STUDENT_NAME="张三"
```

可加入 `~/.bashrc` / `~/.zshrc` 持久化。

---

## 🚀 各实验运行方式

每个实验都遵循相同模式：

```bash
cd expN
uv sync                        # 安装依赖
.venv/bin/python <main>.py     # 执行实验主脚本
.venv/bin/python build_report.py   # 生成 docx 报告
```

### 实验二 · 网络流量采集

```bash
cd exp2 && uv sync
.venv/bin/python capture.py --task 1            # 接口枚举
.venv/bin/python capture.py --task 2 --iface <IFACE> --count 10
.venv/bin/python capture.py --task 3 --iface <IFACE> --count 15
.venv/bin/python build_report.py
```

### 实验三 · 流量匿名化

```bash
cd exp3 && uv sync
.venv/bin/python anonymize.py --in ../exp2/host.pcap --out anonymization.pcap
.venv/bin/python build_report.py
```

### 实验四 · 会话重组

```bash
cd exp4 && uv sync
# 先抓 120s 流量
.venv/bin/python -c "from scapy.all import sniff,wrpcap; wrpcap('traffic.pcap', sniff(iface='<IFACE>', timeout=120))"
.venv/bin/python flowize.py --in traffic.pcap --out flows.csv --unidirectional --idle 5
.venv/bin/python build_report.py
```

### 实验五 · 流量抽样

```bash
cd exp5 && uv sync
.venv/bin/python sampling.py --in ../exp4/traffic.pcap     # 输出三个 _periodic/_random/_mask.pcap
.venv/bin/python build_report.py
```

### 实验六 · HTTP 文件还原

```bash
cd exp6 && uv sync
# 抓 60s HTTP 明文流量
.venv/bin/python -c "from scapy.all import sniff,wrpcap; wrpcap('http.pcap', sniff(iface='<IFACE>', filter='tcp port 80', timeout=60))"
.venv/bin/python restore.py --in http.pcap --out extracted/
.venv/bin/python build_report.py
```

### 实验七 · 流量分类

```bash
cd exp7 && uv sync
.venv/bin/python classify.py    # 用 ../exp4/traffic.pcap + ../exp6/http.pcap 提特征 + 训练
.venv/bin/python build_report.py
```

最佳模型 **RandomForest** 5 折交叉验证准确率 **~96%**。

---

## 📌 注意事项

### TUN 代理接口（重要）

本仓库示例中常出现接口名 **`Mihomo`**，这是本机 [Mihomo / Clash Meta](https://github.com/MetaCubeX/mihomo) TUN 代理虚拟接口（`198.18.0.1/30`）。在该接口上抓 HTTP 走代理的流量可看到明文（不经过 TLS）。

**你需要把所有 `--iface Mihomo` 替换成你自己的接口名**（如 `wlan0` / `eth0` / `enp3s0`）。命令行均通过 `--iface` 参数传入。

### 链路层类型

Mihomo TUN 是 **Raw IP**（无以太网头，linktype 12），实验五 `mask` 抽样的位偏移 `MASK_START_BIT=32` 即为适配 Raw IP；如使用 `Ethernet` 接口需把该偏移改为 `46`（`exp5/sampling.py`）。

### 抓包数据未入库

为避免泄露真实访问域名 / IP，所有 `*.pcap` 已在 `.gitignore` 中排除，请按上述流程自行采集。

### 报告字号统一

生成的 `.docx` 统一遵循：标题黑体、正文宋体小四、代码 Consolas + 灰底、行距 1.5、图片居中 + 加粗题注 "图 N 说明"。

---

## 📜 License

仅供学习参考。课程题目 PDF 与模板版权归原作者 / 授课教师所有，本仓库不分发原始题目。

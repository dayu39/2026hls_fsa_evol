from pathlib import Path as P
import shutil
p=P('模型说明.md')
s=p.read_text().replace('本模型需要同规格 H1 校准。','四档命中 4/4，胜过固定双组的 509 拍只出现在开发档 II=2。独立档 1/1 命中，和固定双组打平。本模型需要同规格 H1 校准。')
s+="""
## 冻结版本和证据来源

A 使用原下界点估计。B、C 使用同一 v2。若下界小于 F 且 Ipe 大于 1，令 II预测=ceil(下界/Ipe)×Ipe，其他情况沿用下界。这来自 A 中 HLS 200-875 对启动间隔兼容性的约束，假设重叠时编译器按共享调用周期安排固定间隔。独立档前未增加按 K 特调的等待项。A、B、C 三批通过工作站清单校验的时间分别为 14:58:30、15:38:20、16:20:44。C 规则在 H1 启动前锁定，运行记录见 C_locked.txt。首次 direct 失误和 PE8 修订登记原文保留在 evidence/history。

|目标|H1 报告 PE 延迟 / 间隔|反馈假设区间 / 点|H1 PV 最小实际接受间隔|H1 QK II|HLS C / RTL C|仅计反馈与 PE 时 Ksat|
|---:|---|---|---:|---:|---|---:|
|5|9 / 5|9–10 / 10|10|10|11 / 12|2|
|2|5 / 2|5–6 / 6|6|6|9 / 10|3|
|10|19 / 10|19–20 / 20|20|20|21 / 22|2|
|3|5 / 3|5–6 / 6|6|6|8 / 9|2|

区间以 PE 延迟为参考下端，同档单链间隔为上端，假定交接最多再花一拍。四档 H1 的 pv_row_sum 均有跨迭代 RAW 证据。工具会为兼容性抬高间隔，单凭 H1 握手无法把交接路径中每一级延迟单独辨认。模型的反馈点是可被新调度推翻的假设。资源数、QK、PV 与约束告警见各档 evidence/i目标k1 下的 hw.json 与 hls.log。

## 历史自检与限制

PE8 的历史 L8 每对节省 1275。PE16 的历史 L16、L17、L33 非 causal 与 causal 各有 1、4、9、6 对，分别节省 1915、7660、17235、11490。PE16 的 H1/H3 静态 PV 循环为 3841/1926，RTL 模块跨度为 3842/1927。历史五组 C 和邻行归约改变了状态存储或共享 PE，不能直接套用同一候选模型。历史逐 key row 的原始报告为 evidence/history/runQueryBlock_0_Pipeline_VITIS_LOOP_368_33_csynth.rpt。完整误差及反证设计见 [研究报告](研究报告.md)。
"""
p.write_bytes(s.encode())
p=P('复现.md')
s=p.read_text().replace('gates.py 从实际','gates_final.py 从实际').replace('python3 audit_v2.py','python3 audit_final.py').replace('保留 src、predictions','重跑硬件时仅带上 evidence/history 历史材料，不要复制现有单点 evidence 子目录。保留 src、predictions')
s+="""
## 解析版本和校验

原始冻结文件由 crosscheck.py 回读 SHA-256。A 采集后修正了读取器中临时变量重名及 K3 非 0 且非 1 的选择条件。B 的写使能被提取为独立 ap_condition 信号，对应 analysis_v2.py。C 的 K3/4 在写使能下改为从 pe_result_out_accType 寄存器接收 PE 结果。旧读法出现 0/224 的解析断言。final_reader.py 生成 gates_final.py 与 audit_final.py，补识别该写法，保留同样的 224 次门控要求。以上均为测量侧调整。复现直接用定稿的 offline.py，无需依次执行开发期间的修改脚本。

根目录 SHA256SUMS 用于核对包内文件。Linux 可用 sha256sum -c SHA256SUMS。离线校验在单独空副本展开五份原始归档，重新生成的六张 CSV 和九个图文件逐字节核对。offline_check.log 保存完成日志。
"""
p.write_bytes(s.encode())
p=P('研究报告.md')
p.write_bytes(p.read_bytes().replace('打破解平'.encode(),'打破平局'.encode()))
for pat in ['2026-11-19_PV*/*邻行*/综合报告.md','2026-11-18_PV五*/验证报告.md','2026-12-01_H2多*/验收报告.md','2026-12-11_L33*/B与H1*.md']:
 for f in P('..').glob(pat):shutil.copy(f,'evidence/history')

# 2026-12-22 工作站连接诊断

14:20:50 +08:00，最后一次成功读取 H4 四份综合日志，H4-D 的两 worker PV Final II=1、A/B/C 分别为4/2/2。H4-D 的 QK Final II=5，其他三版 QK=6。此时各点在 RTL 模型/报告生成阶段，未取得最终报告，不作为本轮已完成 CSynth 结果。H4 四点远端 regression 与 multi CSim 已结束且 run_point 已进入 synth。H3 完整归档已回收核对。本地12点全部通过。

14:22 后，新的 ProxyJump SSH 出现 Connection timed out during banner exchange 和 Connection closed by UNKNOWN port 65535。Tailscale status 显示 tailBox (JUMP_HOST) 在线，SSH echo ready 成功；在 tailBox 上 Test-NetConnection FPGA_HOST -Port 22 结果 TcpTestSucceeded=False，SourceAddress=JUMP_LAN_HOST，ICMP 也超时。直接以本机 SSH 禁用 ProxyJump 同样超时。由此只能定位到跳板机与工作站间（或目标机状态）的连通性问题，尚无法确认物理工作站是否掉线。原批次是 nohup 后台，不能从新连接失败推断任务失败或完成。

已通知用户确认目标机状态。继续定时尝试，不重复启动任何已提交作业。
14:31:19 连接恢复，确认 H4 四点继续运行，H4-D 14:32 后完整退出码为0，所下载归档 SHA-256 与工作站一致。

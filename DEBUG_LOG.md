# 版本调试与排查记录 (Debug & Troubleshooting Log)

本文件专门用于记录各版本开发过程中遇到的技术问题、排查思路和最终解决方案。
**重要说明**：当由于上下文 Token 耗尽或其他原因需要切换 AI 助手（如切换至 Claude Code 等等）时，请参考本文件以快速接手工作，防止重复踩坑。

---

## 对应版本: v3.x (AMQP) 调试记录

### 问题 1: AMQP 连接一直认证失败 ("The connection frame does not contain valid credentials")
- **症状**: AMQP 连接虽然能够建立 TCP/TLS 通道（状态为 CONNECTIED），但在认证阶段被阿里云 Server 拒绝。
- **排查过程**:
  1. 最初尝试使用 `python-qpid-proton` 库和 5671 端口，一直报认证失败。
  2. 查阅阿里云官方 AMQP Python 客户端接入文档后，发现其推荐使用的是 `stomp.py` 库。
  3. 进一步核对认证参数逻辑，确认为 `username` 和 `password` 计算格式问题。正确格式的 `username` 必须包含类似 `authMode=aksign,signMethod=hmacsha1` 等多个附加参数。
  4. 发现关键区别点：阿里云**免费实例**的接入点是 `${uid}.iot-amqp.${region}.aliyuncs.com`；但本项目的实例为**企业版/公共实例高级版**，接入点实际上是 `${iotInstanceId}.amqp.iothub.aliyuncs.com`。同时，在认证的 Username 字符串中，企业实例必须携带额外参数 `iotInstanceId=${iotInstanceId}`，否则认证必定报错。
- **最终解决发现**:
  - 采用 `stomp.py` 替代 `proton`，使用 61614 或 5671 端口。
  - 添加代码专门使用 `iot_instance_id` 处理认证。
  - **关键低级错误修复**: 排查时发现本地代码中把实例 ID `ict-06z00fqquq2d0a7` 手滑错拼成了 `ict-06200fqquq2d0a7` (字母 `z` 写成了数字 `2`，字母 `o` 看成 `0`)。修复这处 Typo 后，AMQP 瞬间认证成功！并立刻开始接收设备推送！

### 问题 2: Flask 端口 5000 冲突引起进程挂起 ("Address already in use")
- **症状**: 在每次服务器 `systemctl restart iot-server` 部署重启时，服务启动失败，报 5000 端口被占用。
- **排查过程**:
  - `Flask-SocketIO` 可能因为处理 websocket 长连接没有被正常销毁，导致上一个 server 进程成了僵尸进程(Zombie Process)。 
- **最终解决发现**:
  - 重启服务前，需要使用 `fuser -k 5000/tcp` 或 `kill -9 $(lsof -t -i:5000)` 强制清理 5000 端口的残留进程才能确保启动成功。

### 问题 3: 设备离线时，网页 UI 一直显示卡死的“获取中...” 
- **症状**: 增加了 Websocket 推送后，页面初始化或者设备断电离线时，UI 上当前颜色始终显示“获取中...”文字（没有变成“未知”）。
- **排查过程**:
  - 设备断电离线时，阿里云 API `QueryDeviceDetail` 以及各种属性查询接口往往无法获取到最新颜色值，返回到后台的 `current_color` 就是 `null` 或是空值。
  - 修改 `control-panel-v2.html` 前端 JS 时发现，若获取到 `null` 则原有代码里的 `if (colorCode !== null)` 会直接跳过文字渲染语句，使得该文字卡在一个半吊子的初始态。
- **最终解决发现**:
  - 后端新增 `/force_status` 接口。前端 `window.onload` 时首先强制调用一次，确保即使设备离线页面也能拿到基本状态。
  - 优化前端 `updateUI(online, colorCode)` 逻辑：添加了 `else` 判断。当 `online` 为 `false` 且颜色值为空时，强制将对应 DOM 文字更改为 `未知 (离线)`；若在线但找不到颜色则显示 `未知`，防止卡在加载状态造成假死错觉。

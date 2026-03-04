# AtomS3-Lite IoT 控制中心 - 研发与版本进度

本文档用于记录该项目的目标功能及研发版本进度。

## 项目目标
实现一套实时、稳定的前端网页控制端，通过阿里云 IoT 平台对 M5Stack AtomS3 Lite RGB 设备进行控制与状态监听。

---

## 版本演进记录

### v3.x (当前阶段) - AMQP 服务端订阅架构重构
**研发重点**：解决“同一设备在短时间内只能保持单一 MQTT 连接、网页直连 MQTT 会踢掉物理设备”的核心痛点，并实现真正的全通道状态实时同步。
- **架构重构**:
  - 弃用 MQTT 设备端身份直接连接，改用阿里云 AMQP 服务端订阅长连接，互不干扰物理设备通信。
  - 基于 `stomp.py` 实现服务端对阿里云 AMQP (5671/61614 端口) 的订阅监听。
- **实时通信完善**:
  - 服务端使用 `Flask-SocketIO` 与前端网页建立长连接。
  - 前端 HTML 页面初始化时，通过新的 HTTP 接口 `/force_status` 强制查询阿里云设备最新属性，避免显示脏数据。
  - 服务端监听到设备在线/离线、属性(灯光颜色)变更时，立刻通过 WebSocket 频道下发给所有已连接页面。
- **文件调整**: 统一合并至 `server/server.py` 与 `web/index.html`，使用 Git 替代文件名的手动维护机制。

### v2.0 - WebSocket 实时通信基础版
**研发重点**：摆脱纯 HTTP 轮询，尝试通过 WebSocket 与前端建立实时双向通信通道。
- **功能特性**:
  - 引入 `Flask-SocketIO` 实现服务器与浏览器通信。
  - 尝试使用 `paho-mqtt` 让服务端连接阿里云。

### v1.0 - HTTP API 基础控制版
**研发重点**：前后端分离的基础架构搭建。
- **功能特性**:
  - 基础的 Python Flask API 后端。
  - 提供 `/setColor` (调用阿里云 `SetDeviceProperty` API 下发指令) 和 `/getStatus` (调用 `QueryDeviceDetail` 接口) 的基础 HTTP RESTful 接口。
  - 基于原生 Fetch 调用的静态 HTML 控制面板界面。

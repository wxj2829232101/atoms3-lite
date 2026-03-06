# 🎨 AtomS3 Lite IoT 项目

> **[🤖 AI Assistant Rules] CRITICAL DIRECTIVE:**
> 1. **代码变更必须先备份**：在对本项目任何代码文件做修改前，你必须先执行 `git add -A && git commit -m "snapshot: [change description]"` 保存当前状态快照。
> 2. **文档同步更新**：随着项目进展，任何新功能、配置变动或完成的关键节点，必须同步更新到 `docs/` 目录下的相关说明文档及进度文档中。未执行这两步要求将视为严重违规！

基于 M5Stack AtomS3 Lite 的完整 IoT 解决方案，包含设备固件、云端服务和 Web 控制面板。

## 📁 项目结构（Monorepo）

```
atoms3-lite/
├── firmware/          # 设备固件代码
├── server/            # 后端服务代码
├── web/               # 前端控制面板
├── docs/              # 项目文档
└── README.md          # 本文件
```

## 🚀 快速开始

### 1. 设备固件开发

```bash
cd firmware
platformio run --target upload
```

详见：[firmware/README.md](firmware/README.md)

### 2. 启动后端服务

```bash
cd server
# Node.js 版本
node proxy-server.js

# Python 版本（即将推出）
python server.py
```

详见：[server/README.md](server/README.md)

### 3. 访问控制面板

打开浏览器访问：`http://localhost:3000`

详见：[web/README.md](web/README.md)

## 📚 文档

- [配置指南](docs/CONFIG_GUIDE.md) - 设备配置和阿里云设置
- [LED 颜色说明](docs/LED_COLORS.md) - 支持的颜色列表
- [手机访问指南](docs/MOBILE_GUIDE.md) - 如何在手机上使用

## 🛠️ 技术栈

- **设备端**: ESP32-S3 + Arduino + PlatformIO
- **云平台**: 阿里云 IoT 平台
- **服务端**: Node.js / Python (Flask)
- **前端**: HTML + JavaScript + CSS

## 📊 系统架构

```
┌─────────────┐
│ Web 控制面板 │
└──────┬──────┘
       │ HTTP
       ↓
┌─────────────┐
│ 后端服务器   │
└──────┬──────┘
       │ API
       ↓
┌─────────────┐
│ 阿里云 IoT   │
└──────┬──────┘
       │ MQTT
       ↓
┌─────────────┐
│ AtomS3 设备 │
└─────────────┘
```

## 🎯 功能特性

- ✅ 10 种颜色 LED 控制
- ✅ Web 远程控制
- ✅ 按键事件上报
- ✅ 实时状态监控
- ✅ 手机端支持

## 📝 开发日志

查看 [CHANGELOG.md](CHANGELOG.md)

## 📄 许可证

MIT License

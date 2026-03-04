# 🌐 Web 控制面板

AtomS3 设备的 Web 控制界面。

## 📁 文件说明

```
web/
├── control-panel-v2.html      # 主控制面板（推荐）
├── control-panel.html         # 旧版控制面板
├── mobile-control.html        # 移动端优化版本
├── websocket-control.html     # WebSocket 版本（实验性）
└── README.md                  # 本文件
```

## 🚀 使用方法

### 方法 1：通过后端服务访问（推荐）

1. 启动后端服务：
   ```bash
   cd ../server
   node proxy-server.js
   ```

2. 打开浏览器访问：
   ```
   http://localhost:3000/mobile
   ```

### 方法 2：直接打开 HTML 文件

```bash
open control-panel-v2.html
```

**注意**：直接打开会因为 CORS 限制无法调用阿里云 API，需要配合后端服务使用。

## 📱 手机访问

1. 确保手机和电脑在同一 WiFi 网络
2. 查看后端服务显示的 IP 地址
3. 在手机浏览器打开：`http://<服务器IP>:3000/mobile`

详见：[手机访问指南](../docs/MOBILE_GUIDE.md)

## 🎨 功能特性

- ✅ 10 种颜色按钮
- ✅ 实时状态显示
- ✅ 操作日志记录
- ✅ 移动端适配
- ✅ 美观的 UI 设计

## 🔧 自定义

### 修改颜色

编辑 HTML 文件中的颜色映射：

```javascript
const colorMap = {
    0: { name: '关灯', icon: '⚫' },
    1: { name: '红灯', icon: '🔴' },
    // ...
};
```

### 修改样式

编辑 `<style>` 标签中的 CSS。

## 📚 相关文档

- [LED 颜色说明](../docs/LED_COLORS.md)
- [手机访问指南](../docs/MOBILE_GUIDE.md)

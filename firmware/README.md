# 🔧 AtomS3 Lite 固件

M5Stack AtomS3 Lite 设备固件代码。

## 📁 目录结构

```
firmware/
├── src/
│   └── main.cpp       # 主程序代码
├── platformio.ini     # PlatformIO 配置
└── README.md          # 本文件
```

## 🚀 快速开始

### 1. 安装 PlatformIO

```bash
# 如果使用 VS Code
# 安装 PlatformIO IDE 扩展
```

### 2. 配置设备信息

编辑 `src/main.cpp`，修改以下配置：

```cpp
#define WIFI_SSID "你的WiFi名称"
#define WIFI_PASSWD "你的WiFi密码"
#define PRODUCT_KEY "你的产品Key"
#define DEVICE_NAME "你的设备名称"
#define DEVICE_SECRET "你的设备密钥"
```

### 3. 编译和上传

```bash
# 编译
platformio run

# 上传到设备
platformio run --target upload

# 查看串口日志
platformio device monitor --baud 115200
```

## 🎨 功能说明

### LED 颜色控制

设备支持 10 种颜色，通过 `LightSwitch` 属性控制：

| 值 | 颜色 |
|----|------|
| 0  | 关灯 |
| 1  | 红灯 |
| 2  | 绿灯 |
| 3  | 蓝灯 |
| 4  | 黄灯 |
| 5  | 紫灯 |
| 6  | 青灯 |
| 7  | 白灯 |
| 8  | 橙灯 |
| 9  | 粉灯 |

### 按键功能

按下设备按键会触发 `ErrorLog` 事件上报到云端。

## 🔍 串口日志

查看设备运行状态：

```bash
platformio device monitor --baud 115200
```

## 📚 相关文档

- [配置指南](../docs/CONFIG_GUIDE.md)
- [LED 颜色说明](../docs/LED_COLORS.md)

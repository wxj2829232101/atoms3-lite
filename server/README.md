# 🖥️ 后端服务

IoT 控制面板的后端服务，提供 HTTP API 连接阿里云 IoT 平台。

## 📁 目录结构

```
server/
├── proxy-server.js    # Node.js 代理服务器
├── package.json       # Node.js 依赖配置
├── server.py          # Python 服务器（即将推出）
└── README.md          # 本文件
```

## 🚀 快速开始

### Node.js 版本

#### 1. 安装依赖

```bash
npm install
```

#### 2. 启动服务

```bash
node proxy-server.js
```

服务将在 `http://localhost:3000` 启动。

### Python 版本（即将推出）

```bash
pip install -r requirements.txt
python server.py
```

## 📡 API 接口

### 设置设备颜色

```
GET /setColor?value=0-9
```

**参数**：
- `value`: 颜色值（0-9）

**响应**：
```json
{
  "success": true,
  "message": "设置成功"
}
```

### 获取设备状态

```
GET /getStatus
```

**响应**：
```json
{
  "success": true,
  "data": {
    "deviceName": "atoms3-lite-001",
    "status": "ONLINE"
  }
}
```

## 🌐 部署到云服务器

### 1. 上传代码

```bash
scp -r server/ root@your-server-ip:/root/iot-server/
```

### 2. 安装依赖

```bash
ssh root@your-server-ip
cd /root/iot-server
npm install
```

### 3. 启动服务

```bash
node proxy-server.js
```

### 4. 配置开机自启（可选）

使用 PM2：

```bash
npm install -g pm2
pm2 start proxy-server.js --name iot-server
pm2 save
pm2 startup
```

## 🔧 配置说明

服务器配置在代码中：

```javascript
const config = {
    accessKeyId: '你的 AccessKey ID',
    accessKeySecret: '你的 AccessKey Secret',
    regionId: 'cn-shanghai',
    productKey: '你的产品 Key',
    deviceName: '你的设备名称'
};
```

## 📚 相关文档

- [配置指南](../docs/CONFIG_GUIDE.md)

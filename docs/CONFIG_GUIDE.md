# M5Stack AtomS3 Lite 配置指南

## 📋 配置清单

在开始之前，您需要准备以下信息：

### 1️⃣ WiFi 信息
- [ ] WiFi 名称（SSID）
- [ ] WiFi 密码

### 2️⃣ 阿里云 IoT 平台信息
- [ ] ProductKey（产品密钥）
- [ ] DeviceName（设备名称）
- [ ] DeviceSecret（设备密钥）

### 3️⃣ 阿里云百炼大模型信息 (用于语音控制)
- [ ] DashScope API Key (百炼 API Key)

---

## 🌐 步骤一：获取 WiFi 信息

### Mac 系统查看当前连接的 WiFi
1. 点击菜单栏的 WiFi 图标
2. 查看当前连接的网络名称（这就是 SSID）
3. WiFi 密码需要您自己记得，或者：
   - 打开 **钥匙串访问**（Keychain Access）
   - 搜索您的 WiFi 名称
   - 双击找到的项目，勾选"显示密码"

> [!IMPORTANT]
> 确保您的 WiFi 是 2.4GHz 频段，ESP32-S3 不支持 5GHz WiFi。

---

## ☁️ 步骤二：在阿里云 IoT 平台创建产品和设备

### 2.1 登录阿里云控制台

访问：https://iot.console.aliyun.com/

如果还没有账号，需要先注册阿里云账号。

### 2.2 创建产品

1. 进入 **设备管理** → **产品** → 点击 **创建产品**

2. 填写产品信息：
   ```
   产品名称：AtomS3Device（可自定义）
   所属品类：自定义品类
   节点类型：直连设备
   联网方式：WiFi
   数据格式：ICA 标准数据格式（Alink JSON）
   认证方式：设备密钥
   ```

3. 点击 **确认** 创建产品

### 2.3 配置物模型

1. 进入刚创建的产品详情页
2. 点击 **功能定义** → **编辑草稿**

#### 添加属性：LightSwitch

```
标识符：LightSwitch
数据类型：int32（整型）
取值范围：0-1
读写类型：读写
描述：控制灯光开关（0=红灯，1=绿灯）
```

点击 **添加** 保存。

#### 添加事件：ErrorLog

```
标识符：ErrorLog
事件类型：信息
```

添加输出参数：
```
标识符：value
数据类型：int32
描述：错误日志值
```

点击 **添加** 保存。

3. 配置完成后，点击 **发布上线**

### 2.4 添加设备并获取三元组

1. 进入 **设备管理** → **设备** → 点击 **添加设备**

2. 填写设备信息：
   ```
   产品：选择刚才创建的 AtomS3Device
   DeviceName：atom_001（可自定义，建议使用英文数字）
   ```

3. 点击 **确定**

4. **重要！** 在弹出的窗口中，您会看到设备的三元组信息：
   ```
   ProductKey: a1xxxxxxxxx
   DeviceName: atom_001
   DeviceSecret: xxxxxxxxxxxxxxxxxxxxxxxx
   ```

5. **务必复制保存这些信息**，关闭窗口后 DeviceSecret 将无法再次查看！

> [!CAUTION]
> DeviceSecret 只会显示一次，请务必保存好！如果丢失，需要删除设备重新创建。

---

## ✏️ 步骤三：填写配置信息到代码

打开 `src/main.cpp` 文件，找到第 5-9 行：

```cpp
#define WIFI_SSID "TODO"
#define WIFI_PASSWD "TODO"
#define PRODUCT_KEY "TODO"
#define DEVICE_NAME "TODO"
#define DEVICE_SECRET "TODO"
```

将 `TODO` 替换为您的实际信息：

```cpp
#define WIFI_SSID "您的WiFi名称"
#define WIFI_PASSWD "您的WiFi密码"
#define PRODUCT_KEY "a1xxxxxxxxx"
#define DEVICE_NAME "atom_001"
#define DEVICE_SECRET "xxxxxxxxxxxxxxxxxxxxxxxx"
```

### 示例：

```cpp
#define WIFI_SSID "MyHome-WiFi"
#define WIFI_PASSWD "mypassword123"
#define PRODUCT_KEY "a1AbCdEfGhI"
#define DEVICE_NAME "atom_001"
#define DEVICE_SECRET "1234567890abcdef1234567890abcdef"
```

### 3.2 填写服务器后台配置 (server.py)

为了支持语音控制功能，您还需要在 `server/server.py` 文件中配置阿里云百炼 API Key：

1. 打开 `server/server.py` 文件，找到第 47-58 行附近的 `CONFIG` 字典。
2. 将其中的 `dashscope_api_key` 的值替换为您申请的百炼 API Key：

```python
# 百炼 API Key 配置 (优先读取此配置，其次读取环境变量)
'dashscope_api_key': '您的大模型_API_KEY_在这里'
```

> [!WARNING]
> 请确保引号内的信息准确无误，任何空格或拼写错误都会导致连接失败。

---

## 🚀 步骤四：编译和上传

配置完成后，在终端执行：

```bash
cd /Users/wuxiaojie/git/github/atoms3-lite

# 安装依赖库
pio lib install

# 编译项目
pio run

# 上传到设备
pio run --target upload

# 查看串口日志
pio device monitor
```

---

## ✅ 步骤五：验证连接

### 查看串口日志

上传成功后，串口日志应该显示：

```
=== M5Stack AtomS3 启动 ===
连接 WiFi: MyHome-WiFi
.....
WiFi 已连接
IP 地址: 192.168.1.100
阿里云 IoT 初始化完成
```

### 在阿里云控制台验证

1. 进入 **设备管理** → **设备**
2. 找到您的设备（atom_001）
3. 查看 **设备状态** 是否显示为 **在线**

---

## 🧪 功能测试

### 测试 1：云端控制设备（下行）

1. 进入设备详情 → **物模型数据** → **运行状态**
2. 找到 `LightSwitch` 属性，点击 **设置**
3. 输入 `1`，点击确定 → 设备应该亮**绿灯**
4. 输入 `0`，点击确定 → 设备应该亮**红灯**

### 测试 2：设备上报事件（上行）

1. 按下 AtomS3 设备上的按键
2. 观察设备：应该看到**蓝灯闪烁两次**
3. 在阿里云控制台 → 设备详情 → **物模型数据** → **事件管理**
4. 应该能看到新的 `ErrorLog` 事件记录

---

## ❓ 常见问题

### WiFi 连接失败
- 确认 WiFi 是 2.4GHz 频段（不支持 5GHz）
- 检查 SSID 和密码是否正确
- 确认 WiFi 信号强度足够

### 阿里云连接失败
- 检查三元组信息是否完全正确
- 确认物模型已发布上线
- 检查设备是否已在控制台添加

### 串口无法连接
- 确认设备已插入 `/dev/cu.usbmodem2101`
- 尝试重新插拔 USB 线
- 检查是否有其他程序占用串口

---

## 📞 需要帮助？

配置完成后，告诉我您遇到的任何问题，我会帮您解决！

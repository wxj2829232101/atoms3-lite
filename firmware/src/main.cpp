#include <AliyunIoTSDK.h>
#include <FastLED.h>
#include <M5AtomS3.h>
#include <WiFi.h>

// WiFi 和阿里云设备信息
#define WIFI_SSID "xinyuan_asus"
#define WIFI_PASSWD "5330077xy"
#define PRODUCT_KEY "idti6KEQn8J"
#define DEVICE_NAME "atoms3-lite-001"
#define DEVICE_SECRET "282232436308bdbe56346db82585d18b"
#define REGION_ID_SHANGHAI "cn-shanghai"

// WiFi 客户端实例
WiFiClient espClient;

// FastLED 配置
#define LED_PIN 35
#define NUM_LEDS 1
CRGB leds[NUM_LEDS];

// 云端属性回调函数：监听 LightSwitch
void powerCallback(JsonVariant p) {
  int lightSwitch = p["LightSwitch"];

  switch (lightSwitch) {
  case 0:
    leds[0] = CRGB::Black;
    Serial.println("[云端控制] 关灯");
    break;
  case 1:
    leds[0] = CRGB::Red;
    Serial.println("[云端控制] 红灯亮起");
    break;
  case 2:
    leds[0] = CRGB::Green;
    Serial.println("[云端控制] 绿灯亮起");
    break;
  case 3:
    leds[0] = CRGB::Blue;
    Serial.println("[云端控制] 蓝灯亮起");
    break;
  case 4:
    leds[0] = CRGB::Yellow;
    Serial.println("[云端控制] 黄灯亮起");
    break;
  case 5:
    leds[0] = CRGB::Purple;
    Serial.println("[云端控制] 紫灯亮起");
    break;
  case 6:
    leds[0] = CRGB::Cyan;
    Serial.println("[云端控制] 青灯亮起");
    break;
  case 7:
    leds[0] = CRGB::White;
    Serial.println("[云端控制] 白灯亮起");
    break;
  case 8:
    leds[0] = CRGB::Orange;
    Serial.println("[云端控制] 橙灯亮起");
    break;
  case 9:
    leds[0] = CRGB::Pink;
    Serial.println("[云端控制] 粉灯亮起");
    break;
  default:
    leds[0] = CRGB::Green; // 默认绿灯
    Serial.printf("[云端控制] 未知值 %d，使用默认绿灯\n", lightSwitch);
    break;
  }

  FastLED.show();

  // 关键步骤：硬件执行完成后，将最新属性状态上报给阿里云
  AliyunIoTSDK::send("LightSwitch", lightSwitch);
  Serial.printf("[状态上报] 已同步颜色值 %d 到阿里云\n", lightSwitch);
}

void setup() {
  // 初始化 M5AtomS3
  M5.begin();

  // 启动串口
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n=== M5Stack AtomS3 启动 ===");

  // 初始化 FastLED
  FastLED.addLeds<WS2812, LED_PIN, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(20);

  // 连接 WiFi
  Serial.print("连接 WiFi: ");
  Serial.println(WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi 已连接");
  Serial.print("IP 地址: ");
  Serial.println(WiFi.localIP());

  // 初始化阿里云 IoT 连接
  AliyunIoTSDK::begin(espClient, PRODUCT_KEY, DEVICE_NAME, DEVICE_SECRET,
                      REGION_ID_SHANGHAI);

  // 绑定云端属性回调
  AliyunIoTSDK::bindData("LightSwitch", powerCallback);

  Serial.println("阿里云 IoT 初始化完成");

  // 上报当前连接的 WiFi SSID
  AliyunIoTSDK::send((char *)"WiFiSSID", (char *)WiFi.SSID().c_str());
  Serial.printf("[状态上报] 已同步 WiFi SSID: %s 到阿里云\n",
                WiFi.SSID().c_str());

  // 初始状态：绿灯常亮（表示设备正常运行）
  leds[0] = CRGB::Green;
  FastLED.show();
  Serial.println("[系统] 默认绿灯已点亮");
}

void loop() {
  // 保持阿里云连接心跳
  AliyunIoTSDK::loop();

  // 更新按键状态
  M5.update();

  // 检测按键按下
  if (M5.BtnA.wasPressed()) {
    // 闪烁蓝灯
    leds[0] = CRGB::Blue;
    FastLED.show();
    delay(200);
    leds[0] = CRGB::Black;
    FastLED.show();
    delay(200);
    leds[0] = CRGB::Blue;
    FastLED.show();
    delay(200);
    leds[0] = CRGB::Black;
    FastLED.show();

    // 发送事件到云端
    AliyunIoTSDK::sendEvent("ErrorLog", "{\"errorValue\":1}");
    Serial.println("[按键触发] 已发送 ErrorLog 事件到云端");
  }

  delay(100);
}

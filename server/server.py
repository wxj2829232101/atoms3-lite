#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AtomS3 IoT 控制服务器 - AMQP 服务端订阅版本
使用阿里云 AMQP 服务端订阅，不影响设备 MQTT 连接
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import hmac
import hashlib
import base64
import requests
import json
import uuid
import time
from datetime import datetime
from urllib.parse import quote
import os
import threading

# 阿里云百炼 SDK
try:
    import dashscope
    from dashscope.audio.asr import Recognition
    from dashscope import Generation
except ImportError:
    print("警告: dashscope 未安装，AI 语音功能不可用")
    print("请运行: pip3 install dashscope")

# AMQP 客户端 (Proton 协议 - 阿里云企业版要求 AMQP 1.0)
try:
    from proton import SSLDomain
    from proton.handlers import MessagingHandler
    from proton.reactor import Container
except ImportError:
    print("警告: qpid-proton 未安装，AMQP 功能不可用")
    print("请运行: pip3 install qpid-proton")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'iot-secret-key-2026'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# 阿里云配置
CONFIG = {
    'access_key_id': 'LTAI5t5wJBnER8yr3woXDpPP',
    'access_key_secret': 'BbFO0XSehfHw6VXIY4jScLrifEgWVK',
    'region_id': 'cn-shanghai',
    'product_key': 'idti6KEQn8J',
    'device_name': 'atoms3-lite-001',
    'device_secret': '282232436308bdbe56346db82585d18b',
    # AMQP 服务端订阅配置
    'uid': '1598852555443375',
    'iot_instance_id': 'iot-06z00fqquq2d0a7',
    'consumer_group': 'DEFAULT_GROUP',
    # 百炼 API Key 配置 (优先读取此配置，其次读取环境变量)
    'dashscope_api_key': 'sk-0a845023008043e1b34f53ee8196062d'
}

# 全局变量
amqp_client = None
device_status = {
    'online': False,
    'current_color': None,
    'last_update': None,
    'wifi_ssid': ''
}

# ============= AMQP 相关类和函数 =============

def make_amqp_creds():
    ts = str(int(time.time() * 1000))
    cid = str(uuid.uuid4()).replace('-', '')[:32]
    username = (
        f"{cid}|"
        f"iotInstanceId={CONFIG.get('iot_instance_id', '')},"
        f"authMode=aksign,"
        f"signMethod=hmacsha1,"
        f"consumerGroupId={CONFIG['consumer_group']},"
        f"authId={CONFIG['access_key_id']},"
        f"timestamp={ts}|"
    )
    sts = f"authId={CONFIG['access_key_id']}&timestamp={ts}"
    sig = hmac.new(CONFIG['access_key_secret'].encode('utf-8'), sts.encode('utf-8'), hashlib.sha1).digest()
    password = base64.b64encode(sig).decode('utf-8')
    return username, password, ts

class AmqpHandler(MessagingHandler):
    """阿里云 AMQP 1.0 客户端处理器"""
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.conn = None

    def on_start(self, event):
        u, p, ts = make_amqp_creds()
        ssl = SSLDomain(SSLDomain.MODE_CLIENT)
        ssl.set_peer_authentication(SSLDomain.ANONYMOUS_PEER)
        print(f"[AMQP] 正在连接: amqps://{self.host}:{self.port}")
        self.conn = event.container.connect(
            url=f"amqps://{self.host}:{self.port}",
            user=u, password=p,
            ssl_domain=ssl, sasl_enabled=True, allowed_mechs="PLAIN", heartbeat=100
        )

    def on_connection_opened(self, event):
        print("[AMQP] ✅ 连接认证成功！")
        event.container.create_receiver(self.conn, CONFIG['consumer_group'])

    def on_link_opened(self, event):
        print("[AMQP] ✅ 订阅成功！等待消息...")
        device_status['online'] = True
        socketio.emit('device_online', {'status': 'online'})
        socketio.emit('device_status', {'online': True, 'color': device_status['current_color']})

    def on_message(self, event):
        try:
            body = event.message.body
            if isinstance(body, memoryview):
                body = body.tobytes().decode('utf-8')
            elif isinstance(body, bytes):
                body = body.decode('utf-8')
                
            data = json.loads(body)
            # print(f"[AMQP] 收到消息: {json.dumps(data, ensure_ascii=False)}")
            
            message_type = data.get('messageType', '')
            
            if message_type == 'deviceStatus':
                status = data.get('status', 'offline')
                device_status['online'] = (status == 'online')
                device_status['last_update'] = datetime.now().isoformat()
                
                if status == 'online':
                    socketio.emit('device_online', {'status': 'online'})
                    socketio.emit('device_status', {'online': True, 'color': device_status['current_color'], 'wifi_ssid': device_status.get('wifi_ssid', '')})
                    print(f"[WebSocket] 设备上线")
                else:
                    socketio.emit('device_offline', {'status': 'offline'})
                    socketio.emit('device_status', {'online': False, 'color': device_status['current_color'], 'wifi_ssid': device_status.get('wifi_ssid', '')})
                    print(f"[WebSocket] 设备离线")
            
            elif 'items' in data or 'params' in data:
                properties = data.get('items', data.get('params', {}))
                updated = False
                if isinstance(properties, dict):
                    if 'LightSwitch' in properties:
                        color_value = properties['LightSwitch'].get('value') if isinstance(properties['LightSwitch'], dict) else properties['LightSwitch']
                        device_status['current_color'] = color_value
                        updated = True
                    if 'WiFiSSID' in properties:
                        wifi_ssid = properties['WiFiSSID'].get('value') if isinstance(properties['WiFiSSID'], dict) else properties['WiFiSSID']
                        device_status['wifi_ssid'] = wifi_ssid
                        updated = True
                        
                if updated:
                    device_status['last_update'] = datetime.now().isoformat()
                    device_status['online'] = True
                    
                    socketio.emit('device_status', {
                        'online': True,
                        'color': device_status['current_color'],
                        'wifi_ssid': device_status.get('wifi_ssid', ''),
                        'timestamp': device_status['last_update']
                    })
                    print(f"[WebSocket] 已推送属性更新: color={device_status['current_color']}, wifi={device_status.get('wifi_ssid', '')}")
                    
            event.delivery.settle()
        except Exception as e:
            print(f"[AMQP] 消息处理错误: {e}")

    def on_transport_error(self, event):
        print(f"[AMQP] ❌ Transport 错误: {event.transport.condition}")
        device_status['online'] = False
        socketio.emit('device_offline', {'status': 'offline'})

    def on_connection_error(self, event):
        print(f"[AMQP] ❌ 连接错误: {event.connection.remote_condition}")

    def on_disconnected(self, event):
        print("[AMQP] 连接断开")
        device_status['online'] = False
        socketio.emit('device_offline', {'status': 'offline'})
        event.reactor.stop()

def query_device_properties():
    """从阿里云实时查询设备的所有属性状态 (LightSwitch, WiFiSSID等)"""
    try:
        print("[API] 正在拉取设备物模型属性...")
        result = call_aliyun_api('QueryDevicePropertyStatus', {
            'ProductKey': CONFIG['product_key'],
            'DeviceName': CONFIG['device_name']
        })
        if result.get('Success') and 'Data' in result:
            list_data = result['Data'].get('List', {}).get('PropertyStatusInfo', [])
            updated = False
            for item in list_data:
                identifier = item.get('Identifier')
                value = item.get('Value')
                if identifier == 'LightSwitch' and value is not None:
                    device_status['current_color'] = int(value)
                    updated = True
                elif identifier == 'WiFiSSID' and value is not None:
                    device_status['wifi_ssid'] = value
                    updated = True
            
            if updated:
                print(f"[API] 属性同步成功: color={device_status['current_color']}, wifi={device_status['wifi_ssid']}")
            return True
        else:
            print(f"[API] 查询属性失败: {result}")
    except Exception as e:
        print(f"[API] 查询属性时发生异常: {e}")
    return False

def query_device_status_from_api():
    """启动时从控制台查询设备当前状态及属性"""
    try:
        print("[API] 启动时查询设备详细信息...")
        # 1. 查询在线状态
        result = call_aliyun_api('QueryDeviceDetail', {
            'ProductKey': CONFIG['product_key'],
            'DeviceName': CONFIG['device_name']
        })
        
        is_online = False
        if result.get('Success') and 'Data' in result:
            data = result['Data']
            status = data.get('Status', 'OFFLINE')
            is_online = (status == 'ONLINE')
            device_status['online'] = is_online
            device_status['last_update'] = datetime.now().isoformat()
            print(f"[API] 设备在线状态: {status}")
        
        # 2. 查询具体属性内容（颜色、WiFi名等）
        query_device_properties()
        
        # 3. 通知所有已连接的 WebSocket 客户端
        socketio.emit('device_status', {
            'online': is_online,
            'color': device_status['current_color'],
            'wifi_ssid': device_status.get('wifi_ssid', ''),
            'timestamp': device_status['last_update']
        })
    except Exception as e:
        print(f"[API] 启动查询失败: {e}")

def init_amqp():
    """启动 Proton AMQP 1.0 客户端后台线程"""
    try:
        if CONFIG.get('iot_instance_id'):
            host = f"{CONFIG['iot_instance_id']}.amqp.iothub.aliyuncs.com"
        else:
            host = f"{CONFIG['uid']}.iot-amqp.{CONFIG['region_id']}.aliyuncs.com"
        port = 5671
        
        def run_proton():
            while True:
                try:
                    Container(AmqpHandler(host, port)).run()
                except Exception as e:
                    print(f"[AMQP] 线程异常退出，准备重启: {e}")
                time.sleep(5)
                
        amqp_thread = threading.Thread(target=run_proton, daemon=True)
        amqp_thread.start()
        return True
    except Exception as e:
        print(f"[AMQP] 初始化失败: {e}")
        return False

# ============= 阿里云 API 相关函数 =============

def get_timestamp():
    """获取 ISO 8601 格式的时间戳"""
    return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')

def percent_encode(string):
    """URL 编码"""
    return quote(str(string), safe='')

def sign_request(params, secret):
    """计算请求签名"""
    sorted_params = sorted(params.items())
    canonicalized_query_string = '&'.join([f'{percent_encode(k)}={percent_encode(v)}' for k, v in sorted_params])
    string_to_sign = f'GET&%2F&{percent_encode(canonicalized_query_string)}'
    h = hmac.new((secret + '&').encode('utf-8'), string_to_sign.encode('utf-8'), hashlib.sha1)
    signature = base64.b64encode(h.digest()).decode('utf-8')
    return signature

def call_aliyun_api(action, params):
    """调用阿里云 API"""
    common_params = {
        'Format': 'JSON',
        'Version': '2018-01-20',
        'AccessKeyId': CONFIG['access_key_id'],
        'SignatureMethod': 'HMAC-SHA1',
        'Timestamp': get_timestamp(),
        'SignatureVersion': '1.0',
        'SignatureNonce': str(uuid.uuid4()),
        'Action': action,
        'RegionId': CONFIG['region_id']
    }
    
    # 如果配置了企业实例 ID，则添加到公共参数
    if CONFIG.get('iot_instance_id'):
        common_params['IotInstanceId'] = CONFIG['iot_instance_id']
    
    all_params = {**common_params, **params}
    signature = sign_request(all_params, CONFIG['access_key_secret'])
    all_params['Signature'] = signature
    
    url = f'https://iot.{CONFIG["region_id"]}.aliyuncs.com/'
    
    try:
        response = requests.get(url, params=all_params, timeout=10)
        return response.json()
    except Exception as e:
        return {'success': False, 'message': str(e)}

# ============= HTTP API 路由 =============

@app.route('/')
def index():
    """首页 - 返回 API 说明"""
    return jsonify({
        'service': 'AtomS3 IoT Control Server (AMQP)',
        'version': '3.0.0',
        'features': ['AMQP Server-side Subscription', 'WebSocket', 'Real-time Status'],
        'endpoints': {
            '/setColor': 'GET - 设置设备颜色 (参数: value=0-9)',
            '/getStatus': 'GET - 获取设备状态',
            '/': 'GET - 访问控制面板'
        }
    })

@app.route('/setColor')
def set_color():
    """设置设备颜色"""
    value = request.args.get('value')
    
    if value is None:
        return jsonify({'success': False, 'message': '缺少 value 参数'}), 400
    
    try:
        value = int(value)
        if value < 0 or value > 9:
            return jsonify({'success': False, 'message': 'value 必须在 0-9 之间'}), 400
    except ValueError:
        return jsonify({'success': False, 'message': 'value 必须是数字'}), 400
    
    # 调用阿里云 API
    result = call_aliyun_api('SetDeviceProperty', {
        'ProductKey': CONFIG['product_key'],
        'DeviceName': CONFIG['device_name'],
        'Items': json.dumps({'LightSwitch': value})
    })
    
    if result.get('Success'):
        return jsonify({
            'success': True,
            'message': f'设置颜色为 {value} 成功',
            'data': result.get('Data')
        })
    else:
        return jsonify({
            'success': False,
            'message': result.get('ErrorMessage', '设置失败'),
            'code': result.get('Code')
        }), 500

@app.route('/getStatus')
def get_status():
    """获取设备状态"""
    return jsonify({
        'success': True,
        'data': {
            'online': device_status['online'],
            'current_color': device_status['current_color'],
            'last_update': device_status['last_update']
        }
    })

@app.route('/force_status')
def force_status():
    """强制调用阿里云 API 查询最新状态，并更新缓存同步给前端"""
    # 先尝试拉取最新属性
    query_device_properties()
    
    result = call_aliyun_api('QueryDeviceDetail', {
        'ProductKey': CONFIG['product_key'],
        'DeviceName': CONFIG['device_name']
    })
    
    if result.get('Success') and 'Data' in result:
        data = result['Data']
        status = data.get('Status', 'OFFLINE')
        is_online = (status == 'ONLINE')
        device_status['online'] = is_online
        device_status['last_update'] = datetime.now().isoformat()
        
        # 顺便推送给所有已连接 WebSocket
        socketio.emit('device_status', {
            'online': is_online,
            'color': device_status['current_color'],
            'wifi_ssid': device_status.get('wifi_ssid', ''),
            'timestamp': device_status['last_update']
        })
        
        return jsonify({
            'success': True,
            'data': {
                'online': is_online,
                'current_color': device_status['current_color'],
                'wifi_ssid': device_status.get('wifi_ssid', ''),
                'last_update': device_status['last_update'],
                'aliyun_status': status
            }
        })
    else:
        return jsonify({
            'success': False,
            'message': result.get('ErrorMessage', '查询失败')
        }), 500

@app.route('/api/voice/upload', methods=['POST'])
def upload_audio():
    """接收前端上传的录音文件"""
    if 'audio' not in request.files:
        return jsonify({'success': False, 'message': 'No audio file provided'}), 400
    
    file = request.files['audio']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'Empty filename'}), 400
        
    try:
        # 确保基础目录存在
        upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        # 获取前端传来的 MIME 类型（iOS 使用 audio/mp4，其他浏览器用 audio/webm）
        mime_type = request.form.get('mime_type', 'audio/webm')
        ext = 'mp4' if 'mp4' in mime_type else 'webm'
        
        # 生成唯一文件名（扩展名与实际格式匹配）
        filename = f"voice_{int(time.time()*1000)}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join(upload_dir, filename)
        
        file.save(filepath)
        print(f"[Voice] 🎤 收到语音文件: {filename}, MIME: {mime_type}, 大小: {os.path.getsize(filepath)} bytes")
        
        # 启动后台线程处理 AI 语音逻辑
        threading.Thread(target=process_voice_command, args=(filepath, mime_type)).start()
        
        return jsonify({
            'success': True, 
            'message': '音频接收成功',
            'data': {'filename': filename}
        })
    except Exception as e:
        print(f"[Voice] ❌ 保存音频失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ============= AI 语音处理逻辑 (阿里云百炼) =============

def process_voice_command(filepath, mime_type='audio/webm'):
    """处理语音指令：ASR (Qwen3-ASR-Flash) -> 意图解析 (Qwen-Turbo) -> Control"""
    try:
        # 优先从 CONFIG 获取，其次从环境变量获取
        api_key = CONFIG.get('dashscope_api_key') or os.environ.get('DASHSCOPE_API_KEY')
        if not api_key or api_key == '你的百炼API_KEY_放在这里':
            print("[AI] 未配置 DASHSCOPE_API_KEY，无法调用大模型")
            socketio.emit('voice_status', {'status': 'error', 'message': '服务器未配置百炼 API Key', 'text': ''})
            return

        import base64
        from openai import OpenAI

        client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )

        # Step 1: ASR - 语音转文字 (qwen3-asr-flash 纯音频模型)
        socketio.emit('voice_status', {'status': 'recognizing', 'message': '正在识别语音...', 'text': ''})
        print(f"[AI] ASR 识别: {filepath} (MIME: {mime_type})")

        with open(filepath, "rb") as f:
            audio_b64 = base64.b64encode(f.read()).decode("utf-8")
        data_uri = f"data:{mime_type};base64,{audio_b64}"

        asr_resp = client.chat.completions.create(
            model="qwen3-asr-flash",
            messages=[{"role": "user", "content": [
                {"type": "input_audio", "input_audio": {"data": data_uri}}
            ]}],
            extra_body={"asr_options": {"enable_itn": False}}
        )
        text = asr_resp.choices[0].message.content.strip() if asr_resp.choices else ""

        if not text:
            socketio.emit('voice_status', {'status': 'error', 'message': '未听清任何声音', 'text': ''})
            return

        print(f"[AI] ✔️ ASR识别: '{text}'")
        socketio.emit('voice_status', {'status': 'understanding', 'message': '理解意图中...', 'text': text})

        # Step 2: 意图解析 - 使用 qwen-turbo（比 qwen-plus 快约 40%）
        intent_resp = client.chat.completions.create(
            model="qwen-turbo",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是智能家居助手，根据用户说的话控制RGB灯。"
                        "颜色代号：0=关灯,1=红,2=绿,3=蓝,4=黄,5=紫,6=青,7=白,8=橙,9=粉。"
                        "规则：1.直接返回一个0-9的数字。2.说'开灯'返回7。3.无法理解返回UNKNOWN。"
                        "只输出一个字符，不要有任何其他文字。"
                    )
                },
                {"role": "user", "content": text}
            ]
        )
        result_text = intent_resp.choices[0].message.content.strip() if intent_resp.choices else "UNKNOWN"
        print(f"[AI] ✔️ 意图解析: '{result_text}'")

        color_names_map = {0:"关灯",1:"红灯",2:"绿灯",3:"蓝灯",4:"黄灯",5:"紫灯",6:"青灯",7:"白灯",8:"橙灯",9:"粉灯"}
        first_char = result_text[0] if result_text else ""

        if first_char.isdigit() and 0 <= int(first_char) <= 9:
            color_val = int(first_char)
            name = color_names_map.get(color_val, f"颜色码 {color_val}")
            socketio.emit('voice_status', {'status': 'executing', 'message': f'执行指令: {name}', 'text': text})
            call_aliyun_api('SetDeviceProperty', {
                'ProductKey': CONFIG['product_key'],
                'DeviceName': CONFIG['device_name'],
                'Items': json.dumps({'LightSwitch': color_val})
            })
            print(f"[AI] 🚀 已下发云端指令: LightSwitch = {color_val}")
        else:
            print(f"[AI] ❌ 未匹配: '{result_text}'")
            socketio.emit('voice_status', {'status': 'error', 'message': '未匹配到可执行的设备功能', 'text': text})

    except Exception as e:
        print(f"[AI] 处理过程发生异常: {e}")
        import traceback
        traceback.print_exc()
        socketio.emit('voice_status', {'status': 'error', 'message': f'内部错误: {str(e)}', 'text': ''})

# ============= 阿里云 API 相关函数 =============


# ============= WebSocket 事件 =============

@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    print(f"[WebSocket] 客户端已连接")
    # 发送当前设备状态
    emit('device_status', {
        'online': device_status['online'],
        'color': device_status['current_color'],
        'timestamp': device_status['last_update']
    })

@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开"""
    print(f"[WebSocket] 客户端已断开")

@socketio.on('request_status')
def handle_request_status():
    """客户端请求状态"""
    emit('device_status', {
        'online': device_status['online'],
        'color': device_status['current_color'],
        'timestamp': device_status['last_update']
    })

# ============= 主程序 =============

if __name__ == '__main__':
    print('=' * 60)
    print('🚀 AtomS3 IoT 控制服务器已启动（AMQP 服务端订阅版）')
    print('=' * 60)
    print(f'📡 本地访问: http://localhost:5000')
    print(f'📱 控制面板: http://localhost:5000/')
    print(f'🎨 设备: {CONFIG["device_name"]}')
    print(f'📍 区域: {CONFIG["region_id"]}')
    print('=' * 60)
    print('功能特性:')
    print('  ✅ HTTP API - 设备控制')
    print('  ✅ AMQP - 服务端订阅（不影响设备连接）')
    print('  ✅ WebSocket - 实时推送到前端')
    print('=' * 60)
    
    # 初始化 AMQP
    print('\n正在初始化 AMQP 服务端订阅...')
    if init_amqp():
        print('✅ AMQP 初始化成功\n')
    else:
        print('❌ AMQP 初始化失败\n')
    
    # 启动时主动查询设备状态（避免错过已上线的设备）
    import threading
    t = threading.Timer(3.0, query_device_status_from_api)
    t.daemon = True
    t.start()
    
    print('=' * 60)
    print('按 Ctrl+C 停止服务器')
    print('=' * 60)
    
    # 启动 Flask-SocketIO 服务器
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)

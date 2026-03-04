const http = require('http');
const https = require('https');
const crypto = require('crypto');
const url = require('url');

// 阿里云配置
const config = {
    accessKeyId: 'LTAI5t5wJBnER8yr3woXDpPP',
    accessKeySecret: 'BbFO0XSehfHw6VXIY4jScLrifEgWVK',
    regionId: 'cn-shanghai',
    productKey: 'idti6KEQn8J',
    deviceName: 'atoms3-lite-001',
    iotInstanceId: 'iot-06z00fqquq2d0a7'
};

// 生成签名
function generateSignature(params, method, path, secret) {
    const sortedParams = Object.keys(params).sort().map(key => {
        return `${encodeURIComponent(key)}=${encodeURIComponent(params[key])}`;
    }).join('&');

    const stringToSign = `${method}&${encodeURIComponent(path)}&${encodeURIComponent(sortedParams)}`;
    const hmac = crypto.createHmac('sha1', secret + '&');
    hmac.update(stringToSign);
    return hmac.digest('base64');
}

// 调用阿里云 API
function callAliyunAPI(action, params, callback) {
    const timestamp = new Date().toISOString();
    const nonce = Math.random().toString(36).substring(2, 15);

    const baseParams = {
        'Format': 'JSON',
        'Version': '2018-01-20',
        'AccessKeyId': config.accessKeyId,
        'SignatureMethod': 'HMAC-SHA1',
        'Timestamp': timestamp,
        'SignatureVersion': '1.0',
        'SignatureNonce': nonce,
        'Action': action,
        'RegionId': config.regionId,
        ...params
    };

    if (config.iotInstanceId) {
        baseParams.IotInstanceId = config.iotInstanceId;
    }

    const signature = generateSignature(baseParams, 'GET', '/', config.accessKeySecret);
    baseParams.Signature = signature;

    const queryString = Object.keys(baseParams).map(key =>
        `${encodeURIComponent(key)}=${encodeURIComponent(baseParams[key])}`
    ).join('&');

    const apiUrl = `https://iot.${config.regionId}.aliyuncs.com/?${queryString}`;

    https.get(apiUrl, (res) => {
        let data = '';
        res.on('data', chunk => data += chunk);
        res.on('end', () => {
            try {
                callback(null, JSON.parse(data));
            } catch (e) {
                callback(e);
            }
        });
    }).on('error', callback);
}

// 创建 HTTP 服务器
const server = http.createServer((req, res) => {
    // 设置 CORS 头
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    res.setHeader('Content-Type', 'application/json; charset=utf-8');

    // 处理 OPTIONS 预检请求
    if (req.method === 'OPTIONS') {
        res.writeHead(200);
        res.end();
        return;
    }

    const parsedUrl = url.parse(req.url, true);
    const pathname = parsedUrl.pathname;

    // 设置颜色
    if (pathname === '/setColor' && req.method === 'GET') {
        const colorValue = parsedUrl.query.value;

        if (colorValue === undefined) {
            res.writeHead(400);
            res.end(JSON.stringify({ success: false, message: '缺少 value 参数' }));
            return;
        }

        const items = JSON.stringify({ LightSwitch: parseInt(colorValue) });

        console.log(`[${new Date().toLocaleTimeString()}] 设置颜色: ${colorValue}`);

        callAliyunAPI('SetDeviceProperty', {
            'ProductKey': config.productKey,
            'DeviceName': config.deviceName,
            'Items': items
        }, (err, result) => {
            if (err) {
                console.error('API 调用失败:', err);
                res.writeHead(500);
                res.end(JSON.stringify({ success: false, message: err.message }));
                return;
            }

            console.log('API 响应:', result);
            res.writeHead(200);
            res.end(JSON.stringify({
                success: result.Success || false,
                message: result.ErrorMessage || 'OK',
                data: result
            }));
        });
    }
    // 获取设备状态
    else if (pathname === '/getStatus' && req.method === 'GET') {
        callAliyunAPI('QueryDeviceDetail', {
            'ProductKey': config.productKey,
            'DeviceName': config.deviceName
        }, (err, result) => {
            if (err) {
                res.writeHead(500);
                res.end(JSON.stringify({ success: false, message: err.message }));
                return;
            }

            res.writeHead(200);
            res.end(JSON.stringify({
                success: true,
                data: result
            }));
        });
    }
    // 移动端控制面板
    else if (pathname === '/mobile' && req.method === 'GET') {
        const fs = require('fs');
        const path = require('path');
        const htmlPath = path.join(__dirname, 'control-panel-v2.html');

        fs.readFile(htmlPath, 'utf8', (err, data) => {
            if (err) {
                res.writeHead(404);
                res.end('控制面板文件未找到');
                return;
            }

            res.setHeader('Content-Type', 'text/html; charset=utf-8');
            res.writeHead(200);
            res.end(data);
        });
    }
    else {
        res.writeHead(404);
        res.end(JSON.stringify({ success: false, message: '未找到接口' }));
    }
});

const PORT = 3000;
const HOST = '0.0.0.0';  // 监听所有网络接口

server.listen(PORT, HOST, () => {
    const os = require('os');
    const interfaces = os.networkInterfaces();
    let localIP = 'localhost';

    // 获取本机 IP 地址
    for (const name of Object.keys(interfaces)) {
        for (const iface of interfaces[name]) {
            if (iface.family === 'IPv4' && !iface.internal) {
                localIP = iface.address;
                break;
            }
        }
    }

    console.log('='.repeat(60));
    console.log('🚀 AtomS3 控制代理服务器已启动');
    console.log('='.repeat(60));
    console.log(`📡 本地访问: http://localhost:${PORT}`);
    console.log(`📱 手机访问: http://${localIP}:${PORT}`);
    console.log(`🎨 设备: ${config.deviceName}`);
    console.log(`📍 区域: ${config.regionId}`);
    console.log('='.repeat(60));
    console.log('可用接口:');
    console.log(`  GET  /setColor?value=0-9  - 设置灯光颜色`);
    console.log(`  GET  /getStatus           - 获取设备状态`);
    console.log('='.repeat(60));
    console.log('💡 手机使用步骤:');
    console.log(`  1. 确保手机和电脑在同一 WiFi 网络`);
    console.log(`  2. 在手机浏览器打开: http://${localIP}:${PORT}/mobile`);
    console.log('='.repeat(60));
    console.log('按 Ctrl+C 停止服务器');
    console.log('');
});

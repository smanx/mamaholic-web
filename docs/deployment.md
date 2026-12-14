# 部署说明

## 产物

`work/dist/` 是完整可部署目录，`work/dist.zip`（构建时生成）是打包版。
关键文件：

```
dist/
├── index.html           入口
├── renpy.wasm           WebAssembly 运行时（必须 application/wasm MIME）
├── renpy.data / renpy.js / renpy-pre.js
├── game.zip             游戏数据（渐进下载包）
├── manifest.json / service-worker.js / pwa_catalog.json   (PWA 离线缓存)
├── icons/               PWA 图标
└── web-presplash.jpg    加载画面
```

## 本地预览

```powershell
python build.py serve --port 8765
# 浏览器打开 http://localhost:8765/
```

不要用 `file://` 直接打开——WebAssembly + fetch 需要 HTTP(S)。

## 托管要求

1. **MIME**：`.wasm` 必须返回 `Content-Type: application/wasm`，否则加载变慢并告警。
   - Nginx: `types { application/wasm wasm; }`
   - 静态托管（Vercel/Netlify/GitHub Pages）：现代平台默认已配置。
2. **大小**：优化后约 XX MB（见构建日志）；浏览器对 >50MB 单文件不缓存。
   游戏采用渐进下载，首屏只需 index.html + wasm + 少量数据，体验可控。
3. **HTTPS**：PWA service worker 需要 HTTPS（localhost 例外）。

## 渐进下载与 PWA

构建时 Ren'Py 自动生成 `pwa_catalog.json` + `service-worker.js`。首次访问按需下载资源，
之后可离线运行。若部署在子路径，检查 `index.html` 中的资源引用是否为相对路径。

## 版权

原作 © Atelier Kaguya BARE & BUNNY（2020），中文汉化另有译者权益。
本产物仅供个人本地研究，禁止公开分发或商业使用。

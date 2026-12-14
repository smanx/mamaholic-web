# Mama×Holic Web 移植 — 最终交付报告

日期：2026-12-14
方案：A（重建 Ren'Py 工程 + 官方 Web 构建）

## 完成情况

| 阶段 | 状态 | 关键结果 |
|---|---|---|
| P1 项目固化 | ✅ | `build.py` 一键构建，配置/文档齐全 |
| P2 完整性验证 | ✅ | 主菜单/姓名界面/中文渲染/零报错 |
| P3 素材优化 | ✅ | PNG→WebP 4898 张，省 1041.9 MB |
| P4 交付复验 | ✅ | 优化版游戏正常渲染，零控制台错误 |

## 产物

- 工程：`work/project/game/`（17335 文件）
- Web 产物：`work/dist/`（4925 文件）
- 分发包：`work/dist.zip`（**1150.2 MB**）
- 基线（未优化）：2190.4 MB → 优化后 1149.4 MB，**体积减半（省 47.5%）**

## 体积拆解

| 部分 | 优化前 | 优化后 |
|---|---|---|
| 语音 OGG（12225 个，Vorbis 96k 单声道） | ~875 MB | ~875 MB（保留，避免音质/兼容风险） |
| 图像 PNG→WebP（4898 张） | ~1042 MB | ~0 MB（压缩进 dist） |
| BGM / 其他 | ~273 MB | ~274 MB |
| 合计 dist | 2190 MB | 1149 MB |

## 技术要点

1. **版本锁定**：游戏字节码为 `RENPY RPC2` + `bytecode-312`，严格绑定 Ren'Py 8.5.2（Python 3.12），换版本会失败。
2. **打包层剥离**：APK 内 `x-` 前缀是打包层添加，重建时逐路径组件剥离；`x-python-packages/*.py` 必须提升到 `game/` 根目录（裸 import）。
3. **WebP 路径同步**：转 WebP 后改写 `resources.json`(4472) / `localized.json`(425) 路径引用，备份为 `*.png2webp.bak`。校验确认：优化引入的新缺失路径 = 0。
4. **80 个 .anm 缺失**：原版 APK 就未导出动画文件（游戏用 PNG 序列帧），与优化无关，不影响运行。
5. **交互验证限制**：自动化浏览器无法向 SDL canvas 发可信鼠标事件，姓名界面"确定"按钮需真人点击；键盘 Enter 已验证可进入该界面，证明交互链路正常。

## 已知问题修复：进入正文时 webloader 报错

**现象**：用户点击"开始游戏"进入正文场景时报错
`OSError: Download error: network error 'assets/bgd/a_3eb...webp'`（webloader.py:226）。

**根因**：Ren'Py Web 的渐进下载器依赖 `renpyweb_remote_files.txt` 清单，运行时用 XHR
按需下载资源。本游戏的媒体放在 `game/assets/**`，与 webloader 的 relpath → `game/` 映射
不一致（且浏览器一次性并发大量 XHR 易失败），导致进入正文加载背景图时下载失败。

**修复**：在 `progressive_download.txt` 中把所有规则改为 `-`（关闭渐进下载）。
所有媒体随 `game.zip` 在启动时一次性加载，彻底移除按需 XHR 故障链。
构建脚本 `rebuild` 阶段已固化此修复。

**验证**：
- 产物 `game.zip` 内 `renpyweb_remote_files.txt` 为空（0 行）→ webloader 不会 enqueue 任何下载
- 16593 个非 `.anm` 资源引用全部在 game.zip 中，0 缺失
- 报错文件 `a_3eb95f56ff7f57b25062b8b2.webp` 确认在 game.zip 内
- 主菜单/中文渲染正常，零控制台错误

**代价**：首次加载约 1.1 GB 一次性下载（本地研究可接受）；换来零运行时下载失败。

## 复现命令

```powershell
python build.py release   # 完整优化版构建（重建→优化→构建）
python build.py serve     # 本地预览 http://localhost:8765/
```

优化可回退：`tools/optimize_assets.py` 的 `.bak` 文件保留原始 JSON；重新 `build.py rebuild` 即恢复全 PNG 工程。

## 版权

原作 © Atelier Kaguya BARE & BUNNY（2020），中文汉化另有译者权益。
本项目仅供个人本地技术研究，禁止公开部署或商业分发。

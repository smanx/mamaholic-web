# Mama×Holic Web 移植（A 方案）

将 `mamaholic.apk`（Ren'Py 8.5.2 / Kaguya 框架的中文视觉小说）移植为可在浏览器运行的 Web 版本。

## 原理

APK 内的游戏本体是一套完整的 Ren'Py 工程，只是被加了打包层的 `x-` 前缀并塞进了 `assets/x-game/`：

| APK 内路径 | 工程内路径 |
|---|---|
| `assets/x-game/x-runtime.rpyc` | `game/runtime.rpyc` |
| `assets/x-game/x-data/*.json` | `game/data/*.json` |
| `assets/x-game/x-assets/**` | `game/assets/**` |
| `assets/x-game/x-cache/*` | `game/cache/*` |
| `assets/x-game/x-fonts/*` | `game/fonts/*` |
| `assets/x-game/x-python-packages/*.py` | `game/*.py`（**裸 import 要求放根目录**） |

字节码为 `RENPY RPC2` + `bytecode-312`，与 **Ren'Py 8.5.2（Python 3.12）** 严格匹配，因此 `.rpyc` 可直接复用，无需反编译。

## 阶段状态

- [x] P1 项目固化：一键构建脚本、配置、文档
- [x] P2 完整性验证：主菜单 / 姓名设置交互 / 中文渲染 / 零报错（详见 docs/P2-validation.md）
- [x] P3 交付优化：PNG→WebP + OGG→Opus，JSON 路径同步改写 + 校验
- [x] P4 交付：优化版 dist 入库 + GitHub Pages 自动部署工作流

实测数据：原始 Web 产物 2190 MB → PNG→WebP 后 1149 MB → 再经 OGG→Opus 后约 450 MB（见构建日志）。

## 快速开始

```powershell
# 1. 推荐：完整优化版构建（重建 → PNG转WebP → 构建 Web）
python build.py release

# 2. 基线构建（不优化，用于对比）
python build.py all

# 3. 分阶段
python build.py rebuild     # 重建工程
python build.py optimize    # 素材瘦身
python build.py web         # 构建 Web

# 4. 本地预览
python build.py serve
```

配置见 `config.json`。APK 路径用环境变量 `MAMAHOLIC_APK` 指定，或把 `mamaholic.apk` 放到仓库根目录。SDK 与 Web 组件放在 `tools/`，首次构建自动下载。

## GitHub Pages 自动部署

构建产物 `work/dist2/` 已提交到仓库，push 到 `master` 会自动触发
`.github/workflows/deploy.yml` 发布到 GitHub Pages，无需服务器、无需 Python。

首次需在仓库 Settings → Pages → Build and deployment → Source 选择 **GitHub Actions**。
之后每次 push 到 master 都会自动重新部署。

站点为纯静态文件；唯一服务端要求是 `.wasm` 的 MIME 为 `application/wasm`
（GitHub Pages 已默认配置）。产物已关闭渐进下载，资源随 `game.zip` 一次性加载。

## 版权声明

原作 © Atelier Kaguya BARE & BUNNY（2020），中文版另有译者权益。请遵守当地法律与版权规定，
本仓库内容仅供技术手段研究，商用或公开分发前请自行确认授权。

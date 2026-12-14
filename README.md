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
- [x] P3 交付优化：PNG→WebP（样本省 90%），JSON 路径同步改写 + 校验
- [ ] P4 交付：优化版 dist 构建 + 浏览器复验 + 部署说明

实测数据：原始 Web 产物 2190 MB；PNG→WebP 优化后预计大幅下降（见构建日志）。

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

配置见 `config.json`。SDK 与 Web 组件放在 `tools/`，首次构建自动下载。

## 版权声明

原作 © Atelier Kaguya BARE & BUNNY（2020），中文版另有译者权益。本项目仅用于个人本地技术研究，不含任何分发行为。请勿公开部署或传播。

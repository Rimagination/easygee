# EasyGEE 使用指南

[返回首页](../README.md) · [English](./guide.en.md)

[选择客户端](#clients) · [安装与更新](#install) · [账号与项目](#auth) · [数据目录与地图](#catalog) · [下载与配额](#delivery) · [参考资料](#reference)

<a id="clients"></a>

## 选择客户端

EasyGEE 提供技能文件和本地 MCP 工具。能使用哪些功能，取决于 AI Agent 是否支持读取技能、启动本地进程或调用工具。只支持网页对话的客户端需要另行接入本地工具。

| 客户端 | 接入方式 |
| --- | --- |
| Codex、Claude Code | 安装器通过各自的插件命令注册。Codex 的本地插件目录需要位于用户主目录下，例如 `~/plugins/easygee`。 |
| Qoder | 安装器检测到 `~/.qoder` 后，将技能链接到其技能目录。 |
| 其他支持 `SKILL.md` 的 AI Agent | 用 `--skills-dir` 指定客户端读取技能的目录。 |
| 其他本地 MCP 客户端 | 在仓库根目录执行 `python scripts/install.py --print-mcp-config`，按客户端要求添加输出的配置。该命令只打印配置。 |

启动 MCP 服务只需要 Python 标准库。调用云端工具还需可用的 Earth Engine Python 环境。工具审批由客户端控制。

<a id="install"></a>

## 安装与更新

首次安装见[快速开始](../README.md#get-started)。准备 Git 和 Python 3.9 或更高版本。默认安装器会在 EasyGEE 用户目录中创建独立环境，优先使用 uv，安装 [earthengine-api 和 geemap](../requirements.txt)，并把解释器路径写入 `settings.json`。多个客户端可以复用同一个环境。

### 复用已有环境

如果已有可用的 geemap 环境，在仓库根目录运行以下命令，将引号里的路径替换成实际的 Python 可执行文件。

```bash
python scripts/install.py --skip-env --python "/path/to/python"
```

这会检查依赖并保存解释器路径。单独使用 `--python` 会将依赖安装到指定环境。只需修复解释器路径时，再加 `--hosts none`。

### 常用选项

| 选项 | 作用 |
| --- | --- |
| `--dry-run` | 先查看将执行的操作。 |
| `--hosts codex,claude,qoder` | 选择要注册的客户端，默认 `auto` 自动检测。 |
| `--hosts none --skills-dir "/path/to/skills"` | 跳过客户端注册，将技能链接到指定目录。 |
| `--skip-env` | 跳过依赖安装，适合只准备 Partner 申请材料。 |
| `--with-vector` | 一并安装[矢量化依赖](../requirements-vector.txt)。 |
| `--uninstall` | 取消注册。使用过自定义技能目录时请再次指定 `--skills-dir`。 |
| `--uninstall --purge` | 同时移除 EasyGEE 自建的 Python 环境。 |

更新源码后重新运行安装器。Windows 默认目录下的 `main` 分支可使用以下脚本更新并重新注册。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\plugins\easygee\scripts\install-easygee.ps1"
```

<details>
<summary>本机配置与插件更新机制</summary>

Windows 配置目录为 `%LOCALAPPDATA%\EasyGEE`，其他系统默认为 `~/.config/easygee`。在 `settings.json` 中设置工作区、缓存和解释器，或用 `EASYGEE_WORKSPACE`、`EASYGEE_CACHE_DIR`、`EASYGEE_PYTHON` 覆盖。显式环境变量优先。

Codex 通过 `plugin add` 刷新。技能目录使用链接时，安装器按 Git 跟踪的文件在 `.codex/bundles/` 生成独立副本，保留原链接。安装失败时恢复原 marketplace 文件。Claude Code 通过 `plugin update` 刷新并按版本缓存。同名 marketplace 指向其他来源时，安装器会提示冲突。

</details>

<a id="auth"></a>

## 账号与项目

- **首次授权**　让 AI Agent 检查 geemap 环境、当前账号和 Cloud 项目 ID。请在自己的浏览器中完成授权，避免将 OAuth 链接、验证码、令牌、凭据文件或密钥发到对话里。
- **切换项目**　确认当前身份有权访问目标项目。重新打开该项目的地图，核对工作台里的项目 ID 后再查看配额、资产和任务。
- **提交前**　检查账号、项目、数据范围、目标位置和权限变化。地图项目文件可能包含研究位置和本地路径，对外分享前先检查内容。

[授权排障](../skills/easygee/references/setup-auth.md) · [账号与脚本诊断](../skills/gee-doctor/SKILL.md)

<a id="catalog"></a>

## 数据目录与地图

无需连接 Earth Engine 就能检查内置目录。在仓库根目录运行下面的命令，首条结果应为 `JRC/GSW1_4/GlobalSurfaceWater`。

```bash
python skills/easygee/scripts/dataset_catalog_engine.py search "JRC 全球地表水" --catalog-mode curated --limit 1
```

`curated` 只查内置条目，`cached` 还可复用本地缓存。完整目录包括 5,000 多条官方和社区记录。缓存可能过期，正式导出前请在线核验数据集、版本、波段和覆盖时间。

[![在添加图层面板搜索 Sentinel-2，结果同时展示当前和已弃用的数据集。](../assets/readme/catalog.png)](../assets/readme/catalog.png)

<p align="center"><sub>点击名称查看详情，收藏常用条目，点加号添加图层。底图 © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap 贡献者</a></sub></p>

- **比较影像**　卷帘对比最上方两个可见栅格。图层带有不同的开始日期时，可以按时间浏览。查看器的像元值可能来自合成影像，请核对处理步骤、日期、尺度和掩膜。
- **保留视图**　工作台按本机用户和项目恢复地图视图、收藏、自定义底图和近期图层。支持 XYZ、TMS、ArcGIS、WMS、WMTS、栅格 PMTiles 与 COG，内置天地图预设。
- **交给其他工具**　核对导出文件、坐标系、分辨率和来源后，可以在 QGIS、GDAL、geemap 等工具里继续处理。

[工作台说明](../skills/easygee/references/browser-preview.md) · [地图技能](../skills/gee-map/SKILL.md)

<a id="delivery"></a>

## 下载与配额

先核对已有资产、云端结果和本地文件。相同区域、日期、版本、波段和网格的结果通过核验后可复用。

| 目标 | 推荐做法 |
| --- | --- |
| 预览或估算 | 用地图看覆盖范围，或用 `advise` 在本机估算未压缩数据量。估算 EECU 需要可比任务的实测记录。 |
| 样点表 | `points` 预览时在本地核对数量和重复点。执行时将去重后的坐标发给 Earth Engine。超过 1,000 个点或有多个日期时用批量表格导出。 |
| 原始像元 | `direct` 按原始像元边界向外对齐矩形，每个波段生成一个 GeoTIFF。保留有效值和各波段的二值有效掩膜。精确多边形裁切或重投影需另用导出脚本。 |
| 批量导出 | 核对一个样例再提交。保留任务编号，区分未提交、已失败和已完成的任务。下载 Drive 文件后核对字节数和 MD5。 |

直接下载和本地拼接需要 `rasterio`。直接读取像元会消耗交互计算额度。减少传输量不代表按相同比例减少 EECU。

**如何看余额？** 工作台按月上限减去同月最新的配额计数，月份以美国太平洋时间为准。已完成请求的月累计耗时和按 UTC 汇总的近期批任务小计各有统计范围，均不用于计算余额。缺少用量读数时，检查项目和 Cloud Monitoring 读取权限。

[下载与中断恢复](../skills/gee-download/SKILL.md) · [配额计量](../skills/easygee/references/quota-monitoring.md) · [Partner 申请与续期](../skills/gee-partner/SKILL.md)

<a id="reference"></a>

## 参考资料

- [工具参数与操作范围](../skills/easygee/references/operations.md) · [任务路由](../skills/easygee/SKILL.md) · [MCP 服务](../scripts/easygee_mcp_server.py)
- [GeoMaster](../extras/geomaster/) · [GEEer 成长日记方法库](../extras/gee-growth-diary/) · [GeoAI Encyclopedia](../skills/easygee/references/geoai-encyclopedia.md)
- [去云对照](../skills/easygee/references/cloud-mask-comparison-case.md) · [Landsat 与 Sentinel 对比](../skills/easygee/references/landsat-sentinel-comparison-case.md) · [Sentinel-1 SAR](../skills/easygee/references/sentinel1-sar-methods.md)
- [数据与实现来源](../skills/easygee/references/SOURCES.md) · [更新记录](../CHANGELOG.md) · [返回首页](../README.md)

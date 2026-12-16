<div align="center">

<img src="./assets/logo.png" alt="EasyGEE" width="76" height="76">

# EasyGEE

**AI Agent 原生的 Google Earth Engine 工作台插件**

用自然语言发起云端计算，在交互式地图上查看结果。

<p>
  <a href="./docs/guide.md#catalog"><img src="./assets/readme/badge-datasets.svg" alt="Datasets · 5,000+" width="109"></a>
  <a href="#skills"><img src="./assets/readme/badge-skills.svg" alt="Skills · 10" width="67"></a>
  <a href="./LICENSE"><img src="./assets/readme/badge-license.svg" alt="License · MIT" width="87"></a>
</p>

[插件简介](#overview) · [核心特性](#features) · [快速开始](#get-started) · [进阶使用](#advanced)<br>
[使用指南](./docs/guide.md) · [来源与致谢](#acknowledgements) · [作者名片](#author) · [English](./README_en.md)

</div>

<a id="overview"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-01-overview-dark.webp"><img src="./assets/readme/section-01-overview.webp" width="100%" alt="01 插件简介"></picture>

EasyGEE 是一款开源插件。你在地图上画出研究区，AI Agent 就能沿用这个范围筛选影像，调用 Google Earth Engine（GEE）在云端计算，再把结果叠加到同一张地图上。你还可以在对话里核对配额、跟进导出。

> 用 EasyGEE 打开杭州西湖的地图，我来画研究区。帮我找一份能看历史水面范围的数据，先别下载。

[![在 EasyGEE 地图工作台中，用七个顶点圈出杭州西湖附近的研究区。点击放大。](./assets/readme/west-lake.png)](./assets/readme/west-lake.png)

<p align="center"><sub>手绘研究区示例，蓝线表示选区。底图 © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap 贡献者</a></sub></p>

点「完成」后，可以接着问「哪些地方曾经出现过水？哪些地方经常有水？」[JRC 全球地表水 v1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater) 的 `max_extent` 和 `occurrence` 两个波段分别回答这两个问题，覆盖 1984 至 2021 年。

<a id="features"></a>
<a id="能力"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-02-features-dark.webp"><img src="./assets/readme/section-02-features.webp" width="100%" alt="02 核心特性"></picture>

### 从地图选区到云端计算

| 任务 | EasyGEE 能做什么 |
| --- | --- |
| 查找数据 | 从 5,000 多条官方和社区目录记录中检索，核对版本、波段、时间范围和弃用提示。[查看目录示例](./docs/guide.md#catalog) |
| 对比图层 | 手绘矩形或多边形，卷帘对比两个栅格，按日期浏览图层，指定尺度查询像元。 |
| 云端计算 | 按选区和日期筛选 Sentinel-2 影像，合成后计算归一化植被指数（NDVI），查看结果图层和区域均值。 |
| 整理资产 | 浏览文件夹和影像集合，预览入库、移动、复制和共享操作。 |
| 跟进导出 | 查看云端队列，排查失败原因，续传未完成的 Drive 文件，核对文件大小和 MD5。 |

### 按需要取数

> 我只要 400 个样点的水体出现频率。能给我一张 CSV 表吗？

先检查能否复用已有结果。只要样点时，提取指定波段即可，表格保留原始顺序和重复点，缺失值留空，真实的零值保留。单景影像在同一网格上一次最多可取 **1,000 个点**。

需要小范围的矩形影像时，可以按原始网格直接下载 GeoTIFF。对于跨年、大范围或需沿多边形边界裁切的任务，先核对一个样例，再分批导出。[下载方式与限制](./docs/guide.md#delivery)

<details>
<summary>实测对照 · 传输量少了 91.3%，等待时间也会缩短吗？</summary>

在昆明附近一个 512 × 512 像元的 JRC 地表水窗口，我们做了两组对照。

| 同一窗口 | 数组方式 | ZIP 方式 |
| --- | ---: | ---: |
| 两个波段的响应体 | 786,560 字节 | 68,112 字节 |
| 七个波段的完整耗时 | 5.42 秒 | 7.61 秒 |

两波段 ZIP 计入获取临时地址的响应。七波段对照中，有效值、掩膜和网格一致，数组方式更快。单次结果只适用于这次测试，无法据此推算其他数据的压缩率或 EECU 消耗。

[实测方法与数据](./skills/easygee/references/download-benchmark.md) · EC JRC/Google · [Pekel 等，2016](https://doi.org/10.1038/nature20584)

</details>

### 核对月配额，准备 Partner 申请

- **查额度**　在工作台刷新月配额，查看已用和剩余的 EECU 小时数及读数时间。上限来自 Cloud Quotas，用量来自 Cloud Monitoring。缺少用量读数时只显示上限。[查看计量口径](./skills/easygee/references/quota-monitoring.md)
- **核对档位**　按月上限显示对应档位，点击「在 Google Cloud 查看等级」核对正式等级。已完成请求的耗时和近期批任务小计单独列出。
- **申请提额**　[Partner 申请助手](./skills/gee-partner/SKILL.md) 根据你授权查阅的研究材料、代码和用量记录起草英文申请，只追问缺失的关键信息。收到拒信后可逐条修改，获批后可核对项目、额度和到期日，准备续期。提交前由申请人确认。

<a id="get-started"></a>
<a id="使用"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-03-quick-start-dark.webp"><img src="./assets/readme/section-03-quick-start.webp" width="100%" alt="03 快速开始"></picture>

### 1. 安装插件

把下面这句话发给能访问本机文件、运行命令的 AI Agent。

> 请从 https://github.com/Rimagination/easygee 安装 EasyGEE，优先复用已有的 geemap 环境。安装后检查能否检索数据目录。

也可以用 Git 和 Python 3.9 或更高版本手动安装。

```bash
git clone https://github.com/Rimagination/easygee.git "$HOME/plugins/easygee"
cd "$HOME/plugins/easygee"
python scripts/install.py
```

[客户端兼容性和 MCP 接入](./docs/guide.md#clients) · [安装参数与更新](./docs/guide.md#install)

### 2. 先查一次目录

> 用 EasyGEE 在内置目录里查 JRC 全球地表水，给我数据集 ID 和官方链接。先不用连接我的 GEE 项目。

确认结果中包含 `JRC/GSW1_4/GlobalSurfaceWater`。这一步可以在本地完成。在线核验、读取像元和导出前，请确认账号和项目。

### 3. 连接自己的项目

> 帮我检查当前 Earth Engine 账号和项目，确认可用后打开杭州西湖的地图工作台。先不要提交导出任务。

首次授权请在浏览器里完成。验证码、令牌和密钥留在本机。[授权与排障](./docs/guide.md#auth)

<a id="advanced"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-04-advanced-dark.webp"><img src="./assets/readme/section-04-advanced.webp" width="100%" alt="04 进阶使用"></picture>

### 沿用刚才的研究区

1. **选波段**　只看水体出现频率。用刚才画的范围预览 `occurrence`，告诉我它的单位和时间范围。
2. **查像元**　告诉我怎么在查看器里按 30 米尺度查询湖面和岸边的像元，怎么区分零值和无效像元。
3. **定范围**　我要保留多边形边界。先检查已有结果，再列出裁切方式、投影和预计数据量，等我确认。
4. **提交导出**　我已核对方案。按刚才确认的参数提交一份到 Google Drive，记下任务编号。
5. **取文件**　检查这次导出。先校验已有文件，再续传缺失的部分。

### 换一个任务

| 场景 | 可以直接发给 AI Agent 的话 |
| --- | --- |
| 云端计算 | 沿用刚才的选区，用 2024 年 6 至 8 月的 Sentinel-2 影像做中位数合成，再算 NDVI。把结果加到地图上，告诉我区域均值。 |
| 任务失败 | 帮我看上一次导出为什么失败，先区分内存、像元数和月配额问题。 |
| 共享资产 | 列出这个文件夹里要共享的资产和新增权限，先给我看变更清单。 |
| 拒后重申 | 对照上次的拒信、脚本和用量记录，改写 Partner 申请里的技术理由，标出还缺哪些证据。 |

<details>
<summary>查看全部 10 个技能</summary>

<a id="skills"></a>

| 你要完成的工作 | 插件内的技能 |
| --- | --- |
| 选择项目，衔接多个 GEE 操作 | [easygee](./skills/easygee/SKILL.md) |
| 检索数据集，核对波段、版本和迁移路径 | [gee-catalog](./skills/gee-catalog/SKILL.md) |
| 浏览、收藏、入库、批量整理和共享资产 | [gee-assets](./skills/gee-assets/SKILL.md) |
| 查看云端队列，排查失败和取消任务 | [gee-tasks](./skills/gee-tasks/SKILL.md) |
| 估算下载量与配额需求，按原始网格直下或分批导出 | [gee-download](./skills/gee-download/SKILL.md) |
| 绘制区域，卷帘对比，按时间查看图层，查询像元 | [gee-map](./skills/gee-map/SKILL.md) |
| 排查账号、权限和脚本错误，转换常用 EE 代码 | [gee-doctor](./skills/gee-doctor/SKILL.md) |
| 核对月配额、最新用量和近期批处理记录 | [gee-quota](./skills/gee-quota/SKILL.md) |
| 起草 Partner 申请、按拒信修改、核对批复或续期 | [gee-partner](./skills/gee-partner/SKILL.md) |
| 从影像提取边界，导出带坐标系的矢量文件 | [multimodal-geo-vector](./skills/multimodal-geo-vector/SKILL.md) |

</details>

<a id="acknowledgements"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-05-credits-dark.webp"><img src="./assets/readme/section-05-credits.webp" width="100%" alt="05 来源与致谢"></picture>

<table tabindex="0" aria-label="来源与致谢">
<thead><tr>
<th scope="col">平台与工具</th>
<th scope="col">数据目录</th>
<th scope="col">影像处理</th>
<th scope="col">案例与模型</th>
<th scope="col">地图与设计</th>
</tr></thead>
<tbody><tr>
<td valign="top" nowrap>

- [Google Earth Engine 官方文档](https://developers.google.com/earth-engine)<br><sub>认证、配额、云端计算与导出流程。</sub>
- [geemap](https://geemap.org/) 与 [项目源码](https://github.com/gee-community/geemap)<br><sub>Python 交互地图、数据浏览与导出工具。</sub>
- [GEEMu Skill](https://github.com/sadassimov/geemu-skill)<br><sub>本地知识检索、计算条件检查与导出预览。</sub>
- [一秋的 GeeZip 介绍](https://mp.weixin.qq.com/s?__biz=MzU3MTU5NDI2OQ%3D%3D&mid=2247483751&idx=1&sn=101197ab78ab14ad79d6ea62a28b11c9) 与 [GeeZip 项目](https://github.com/xulogin/GeeZip/tree/8b55dd0f9a22d2396de0184fc278430a61ad6940)<br><sub>按需取数、减少传输量的思路。</sub>

</td>
<td valign="top" nowrap>

- [Earth Engine Data Catalog](https://developers.google.com/earth-engine/datasets/)<br>[STAC Catalog](https://storage.googleapis.com/earthengine-stac/catalog/catalog.json)<br><sub>官方数据集索引和图层详情。</sub>
- [GEE Community Catalog](https://gee-community-catalog.org/)<br>[社区数据清单](https://github.com/sadassimov/geemu-skill/blob/main/awesome-gee-community-datasets/community_datasets.csv)<br><sub>社区数据集的检索与发现。</sub>
- [Qiusheng Wu 的<br>Earth-Engine-Catalog](https://github.com/giswqs/Earth-Engine-Catalog)<br><sub>轻量级数据目录索引。</sub>

</td>
<td valign="top" nowrap>

- [NASA HLS L30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSL30_v002) 与 [HLS S30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSS30_v002)<br><sub>跨传感器波段匹配与质量掩膜。</sub>
- [USGS CFMask](https://www.usgs.gov/landsat-missions/cfmask-algorithm)<br>[Landsat 云检测验证研究](https://www.usgs.gov/publications/cloud-detection-algorithm-comparison-and-validation-operational-landsat-data-products)<br><sub>Landsat 云掩膜的适用范围与验证。</sub>
- [Sentinel-1 Algorithms](https://developers.google.com/earth-engine/guides/sentinel1)<br><sub>SAR 预处理、极化与轨道筛选。</sub>
- [Earth Engine 影像合成与镶嵌](https://developers.google.com/earth-engine/guides/ic_composite_mosaic)<br>[qualityMosaic()](https://developers.google.com/earth-engine/apidocs/ee-imagecollection-qualitymosaic)<br><sub>时间合成与像元来源判断。</sub>

</td>
<td valign="top" nowrap>

- [GEEer成长日记](https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzkzNjMxNDk1NQ==&action=getalbum&album_id=2182256849633247236)<br><sub>中文遥感案例和常用 GEE 操作。</sub>
- [野火遥感Fire Centre](https://mp.weixin.qq.com/s/pEVuV8Q4dH2BWv_zQCDmZQ)<br><sub>野火遥感与灾害监测案例。</sub>
- [GeoAI Book](https://book.opengeoai.org/) 与 [配套代码](https://github.com/giswqs/GeoAI-Book)<br><sub>遥感模型方法与空间评估。</sub>
- [Segment Geospatial](https://samgeo.gishub.org/)<br><sub>地理影像的 SAM 分割流程。</sub>

</td>
<td valign="top" nowrap>

- [GeoAgent](https://github.com/opengeos/GeoAgent)、[GeoLibre](https://github.com/opengeos/GeoLibre)<br>[leafmap](https://leafmap.org/) 与 [anymap](https://github.com/opengeos/anymap)<br><sub>本地地图工作台和 Agent 交互设计。</sub>
- [Insight Maps](https://map.insightmaps.app/)<br><sub>地图工具栏与图层目录的交互设计。</sub>
- [EasyRAG](https://github.com/Rimagination/easyrag)<br><sub>README 的章节结构、<br>双语标题图风格与徽章布局。</sub>
- [LobsterAI](https://github.com/netease-youdao/LobsterAI)<br><sub>早期 README 的首页布局与语言切换。</sub>

</td>
</tr></tbody>
</table>

左右滑动查看全部 19 项来源。 [完整来源记录](./skills/easygee/references/SOURCES.md)

---

[使用指南](./docs/guide.md) · [工具参数](./skills/easygee/references/operations.md) · [更新记录](./CHANGELOG.md) · [MIT 许可](./LICENSE)

<a id="author"></a>

## 作者名片

<p align="center">
  <a href="./assets/readme/author-card.webp"><img src="./assets/readme/author-card.webp" width="800" alt="川柏同学的名片，含 GitHub 账号 Rimagination 和微信二维码。点击查看原图。"></a>
</p>

<a id="star-history"></a>

## Star History

<details open>
<summary>查看 EasyGEE 的 GitHub Star 变化</summary>

<p align="center">
  <a href="https://www.star-history.com/?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left&amp;theme=dark">
      <img src="https://api.star-history.com/svg?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left&amp;theme=light" alt="EasyGEE · GitHub Star History" width="720">
    </picture>
  </a>
</p>

</details>

[查看交互版 Star History](https://www.star-history.com/?repos=Rimagination%2Feasygee&type=date&legend=top-left)

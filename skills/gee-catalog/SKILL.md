---
name: gee-catalog
description: "Find Earth Engine collections, inspect bands and migrate retired IDs. 检索或比对 GEE 数据集，核验版本、可用性、波段、弃用状态，检查官方目录和政策更新。"
---

# EasyGEE Catalog

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 从用户的代码与上下文提取 ID、区域、时间范围和所需波段。用 `easygee_search_catalog` 或 `easygee_compare_datasets` 查找候选。离线优先 `catalog_mode=cached`，完全离线且没有缓存时可用 `curated`。说明来源和时间，不把社区记录直接当成官方确认。
2. 用 `easygee_catalog` 的 `inspect`，传 `params.target` 检查已有 ID。已知迁移包括 Sentinel-2 Harmonized 和部分 Landsat C01 SR。展示候选和官方链接，核对波段改名、比例、偏移、QA 和日期。未经核验不自动替换脚本。
3. 要求实际可读时，指定项目并调用 `bands`。这会访问 EE，集合只抽查首景。用 `easygee_verify_dataset` 的 `live` 选项单独确认资产。缺少权限和暂时不可达不能证明资产消失。按需核查目标时间、AOI 内的实际覆盖。
4. 用户要求更新时用 `refresh` 获取官方目录，用 `updates` 检查官方 API、权限和配额文档变动。首次检查建立本地基线。出现变化时打开返回的官方链接确认内容，页面变化不能直接解释成政策变化。保留缓存时间和失败项。

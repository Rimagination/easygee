---
name: gee-download
description: "Plan and recover Earth Engine exports and verify Drive GeoTIFFs. 为 GEE 影像创建 Drive 导出计划、按年分批、检查状态、恢复中断、下载分片、校验、拼接并交接给 GIS 工具。"
---

# EasyGEE Download

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 先从已有脚本和用户要求确认每个具体 Image ID、波段、范围、尺度与目标位置。对集合先用 `gee-catalog` 核验实际影像 ID 和年份，不能猜测年度命名或自行决定合成方法。仅支持矩形时说明裁切边界。复杂几何、表格、Cloud Storage 或资产目标交给现有 `plan_gee_export.py` 与 EE 导出脚本。
2. 用 `easygee_download` 的 `plan`。`params` 包含 `images` 或一个带 `{year}` 的已验证 `pattern` 和闭区间 `start_year`、`end_year`，还要有 `bbox=[西,南,东,北]` 和米制 `scale`。可选 `bands`、`crs`、`folder`、`file_dimensions`、`max_pixels`。分片边长取 256 的倍数。分片控制文件大小，不能绕过整幅影像的像元限制。
3. 核对地区、投影、目的文件夹、任务数与配额。先预览 `submit`，按授权用 `apply=true` 小批提交。`limit` 每次默认 3，最多 10。保存 `job`，用 `jobs` 找本地记录、`status` 查云端。同一计划已有记录时，使用 `resume` 分批继续未提交的项，复用未获响应的请求 ID。`retry` 仅重试服务器确认失败的条目。`resume` 和 `retry` 均可用 `index` 指定单项。保持同一个项目和账号。
4. 对成功项，按 `job` 和从 0 开始的 `index` 预览并执行 `fetch`。核对 Drive 权限，避免同名文件夹，下载中断可再次执行。只把通过字节数与 MD5 校验的分片标为已交付。Drive 索引可能延迟，核查预期覆盖，缺片时稍后再次读取。
5. 用户需要拼接时用 `mosaic`，需要当前 Python 已有 rasterio。只合并同一影像网格一致、连续且不重叠的分片。保留原始文件。用 `handoff` 重新校验并移交路径、来源和空间参数，在 QGIS、GDAL 或 geemap 中继续使用。

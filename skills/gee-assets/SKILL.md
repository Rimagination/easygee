---
name: gee-assets
description: "Browse and organize Earth Engine assets, storage and access. 管理 Earth Engine 资产、共享路径、文件夹、影像集合、入库和权限。用于 GEE 资产搜索、批量复制或移动、收藏和指定成员只读共享。"
---

# EasyGEE Assets

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 用 `easygee_assets` 的 `roots` 或 `list` 获取真实项目路径。`params` 可含 `parent`、`query`、`type`、`limit` 和 `page_token`。逐级进入 FOLDER 或 IMAGE_COLLECTION，传入已知共享路径也可读取。搜索范围是当前目录。有 `next_page_token` 时不要声称搜索完毕。
2. `info` 与 `permissions` 用 `target`。`quota` 返回项目资产数量和字节配额。`pin`、`unpin` 和 `favorites` 管理本机项目收藏。只向用户展示相关成员，不在共享报告暴露完整成员表。
3. 创建 `mkdir` 或 `collection` 用完整 `target`。`copy`、`move` 指定 `source` 和 `target`。`ingest` 使用已上传的 `gs://` 地址 `uri` 与 `kind=IMAGE` 或 `TABLE`，限 GeoTIFF、CSV、Shapefile 的 .shp 主文件及配套文件。本机文件可在 `params.file` 填相对路径，根目录是 `EASYGEE_IMPORT_DIR` 或工作区的 `imports`。明确授权后才上传到指定的暂存桶，预览包含文件大小、目标 URI 和 Shapefile 配套文件。暂存对象仅新建，保留在桶中，可能产生费用。上传后若入库失败，先核对已上传的对象，避免重复传输。入库提交后交给 `gee-tasks` 核验。
4. `share_reader` 仅添加指定 `user:邮箱`、`group:邮箱` 或 `serviceAccount:邮箱` 到目标资产。保留旧策略并使用 etag。检查权限继承和共享范围。不公开共享，不删除，不覆盖。
5. 批量变更用 `params.items`，每项独立填写，最多 50 项。先预览全部路径和成员，确认用户授权后用明确项目与 `apply=true`。按项报告成功、失败或已提交。部分失败只处理相应条目，网络中断先核对目标是否已存在。

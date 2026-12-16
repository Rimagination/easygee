---
name: gee-tasks
description: "Inspect the live Earth Engine queue and recover failed exports. 查询 GEE Tasks、运行队列、导出进度、失败原因和取消请求。用于区分本地记录与远端运行状态。"
---

# EasyGEE Tasks

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 用 `easygee_tasks` 的 `list`，可按 `params.state` 或 `query` 筛选，并以 `offset` 和 `limit` 分页。报告项目、可见范围、返回时间及状态。队列可能存在其他账号提交的任务。区分工作台本地记录和云端查询结果。
2. `status` 接收 `params.name`，必须是该项目完整的 `projects/.../operations/...` 名称。给出可用的时间、尝试次数、错误类别和处理建议。遇到未知错误时查任务详情，先去掉凭据和临时地址。
3. 用户要求取消时先核对任务描述和名称，预览 `cancel`。获得明确授权后使用 `apply=true`，再查状态。取消请求获接收后仍可能处于处理中。
4. 重试先匹配 `easygee_download` 的 `jobs` 与 `status`。只对有记录且远端 FAILED 的条目预览 `retry`，核对产生的新任务和可能用量。取消、正在运行和已成功的任务不自动重投。外部任务缺少配方时，先找原脚本和参数，无法恢复就明确指出缺失项。

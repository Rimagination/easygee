---
name: gee-quota
description: "Inspect Earth Engine quotas and partial batch EECU history. 查询 Earth Engine 项目配额、EECU 用量、历史、阈值和工作负载。区分项目上限、实测、可见任务小计和参考值。"
---

# EasyGEE Quota

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 用 `easygee_quota_summary` 核对项目、生效额度、数据来源和采样时间。区分默认参考值、实时配额、使用量和剩余量。授权不足或缺少监控样本时，明确标为未知。
2. 用 `easygee_quota` 的 `history`，传入 `params.month` 如 `2026-04`。按 UTC 结束日期汇总可见批任务 EECU 秒数并换算为小时。查看每日分布、工作负载、未结束、未标日期和用量缺失条目。覆盖范围有限，交互请求与更早任务可能缺失。
3. 仅在有已知预算或用户指定目标时传 `budget_hours` 与 `warn_percent`，默认阈值 80%。这是查询时的阈值提示。没有达到阈值也不能证明全项目余额充足。需要完整计量时按官方 Cloud Monitoring 指引复核账号、项目、时间窗和计算类型。
4. 申请、拒后重申、批复核对与续期交给 `gee-partner`。保留获批上限、到期日和项目实际注册状态，不能用一封邮件代替控制台生效核验。不要自行改动计费或限额。

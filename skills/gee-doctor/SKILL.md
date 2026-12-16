---
name: gee-doctor
description: "Diagnose Earth Engine access, code, APIs and project selection. 诊断 Earth Engine 项目、账号、授权、访问权限、脚本错误和性能，查 EE API，转换 Code Editor JavaScript 与 Python 片段。"
---

# EasyGEE Doctor

优先使用插件工具。缺少 MCP 时参照[共用调用方式](../easygee/references/operations.md)，在插件目录用已配置的 Python 运行。沿用用户明确的项目和账号，只补问影响操作的信息。

1. 用 `easygee_doctor` 的 `project` 看生效项目和来源。`accounts` 仅列出 gcloud 已登录身份，EE 默认凭据可能不同。用顶层 `account` 针对单次新工具调用选定身份，后续调用显式沿用。`switch` 只改 EasyGEE 默认项目。先预览，经授权后用 `apply=true`，随后核对环境变量是否覆盖默认值。
2. 用 `easygee_check_environment`、`easygee_auth_plan` 做本地检查。`probe` 进行小型在线计算，可通过 `params.target` 测试单个资产的读取。不要主动启动 OAuth，不要求粘贴验证码、令牌、密钥或凭据文件。
3. 对已脱敏报错用 `explain`，参数为 `params.text`。先区分账号、项目注册、API 启用、权限、配额、数据集、内存与网络问题，再做最小验证。无权读取可能表现为资源不存在。
4. `api` 用 `params.name` 如 `ee.Image.select` 检查本地版本和签名，当前行为以官方文档为准。`review` 静态检查 Python 片段的客户端与服务端混用、循环、像元规模、导出方式。只处理与 Earth Engine 有关的代码。
5. `to_python` 使用 geemap 转换 JS，`to_js` 只支持简单赋值、列表、字典和调用。均传 `params.text`。不执行用户片段，单独核对投影、波段、日期、掩膜、回调、初始化和导出语义。明确未验证环节。

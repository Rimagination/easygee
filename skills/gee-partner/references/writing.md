# 从研究材料写出可以递交的答案

## 选出申请的主线

优先从一份确有结果的工作反推申请理由。用一句话说清谁将用哪一项结果做什么决定，现有证据在哪里中断，增加月额度能完成哪一步。根据真实用途选保护、适应或减缓等当前表单类别。若实际用途偏离适用范围，坦白说明，不换词伪装。

| 可查材料 | 可写的事实 | 容易夸大的地方 |
|---|---|---|
| 论文、学位计划、课题说明 | 科学问题、研究区、方法与本人职责 | 把共同作者成果全算给申请人 |
| 仓库、提交记录、任务配置 | 过滤、共享合成、按区提取、缓存和增量更新的具体做法 | 只读到代码就称已全量运行或节省了某个百分比 |
| 输出表、执行日志、图层元数据 | 唯一站点数、有效时间覆盖、已验证与候选范围 | 用行数代替站点数，把候选边界写成实测样本 |
| 交付记录、合作方反馈、管理文件 | 谁在何时用过哪个版本，哪项决策发生改变 | 把意向、投稿或论文引用写成已经落地 |
| Cloud 月配额、监控、已完成任务记录 | 指定项目在对应时间段的上限与用量 | 把上限、预算、单次耗时或月初零值写成历史月消耗 |

记忆提到“有示范项目”时，先找实际图件、验收材料或对方反馈。找不到就在正文中使用预期用途，并针对性问“已经看到风险图和技术报告。管理单位是否实际使用过其中一项来确定巡查位置？若没有，我会保留预期用途的写法。” 不要求用户为了提高通过率补造合作关系。

## 算力与瓶颈

- 按 [官方用量监控](https://developers.google.com/earth-engine/guides/monitoring_usage) 查看可用的历史记录，区分项目、任务标签、批处理和交互、时间窗口及单位。EasyGEE 可用时按指定项目只读查 Cloud Quotas，确认来源是实时结果。默认参考表不能证明账户等级。月度非商业限额与每日限额分开读。EECU 秒除以 3,600 得 EECU 小时，已经是小时的数值不要再换算。
- 先查 [配额类型](https://developers.google.com/earth-engine/guides/usage) 和 [优化建议](https://developers.google.com/earth-engine/guides/best_practices)。月度用量高、受限模式或接下来有明确的大规模处理计划，可解释增额的作用。存储空间、单任务内存、并发、请求速率、客户端循环或超时各有处理办法。不要把所有慢任务归因于额度，或许诺单任务提速。
- 有代表性计量时，按同一传感器、分辨率、区域规模和流程分组。下月预计总量约为各组“每个独立处理单元消耗 × 计划单元数”之和，加上有依据的额外工作。共享预处理只计一次，缓存命中不再计算。列清月份、峰值、现有上限、预计总需求和差额，按字段区分总额和新增量。不能把整个项目总量写成每月需求。
- 例（虚构，仅演示单位）。近似批次每批 18,000 EECU 秒，每月 240 个新批次，含共享处理。对应 5 小时/批、1,200 小时/月。若当月上限为 1,000 小时，差额为 200 小时。仅在采样具有代表性时才这样外推。若日志是批次总用量，先除以实际批次数。
- 无实测时先找同项目既有账单、任务元数据、同类运行记录或可比的 [公开基准](https://developers.google.com/earth-engine/guides/computation_benchmarks)。用可解释的假设给出前瞻预算与范围，标为预计并说明不确定性。没有可信换算依据就写规模和工期，留出数字缺口。不能凭像元数、站点数、墙钟时间或他人批复编造 EECU。不要为申请额外跑耗费额度的基准。
- 技术正文用一句自然的预算表述即可。推导留在私人底稿。若历史用量低，要解释新阶段为何不同。避免暗示已经耗尽。

## 英文成稿

**Project / environmental and climate impact** 用申请人身份和具体问题开头。用一个可核查的阶段成果说明为什么能做，继而写下一步数据、时空范围、方法、质量控制。把成果交到具体使用者手中，说明他们能据此改变什么判断。已发生的应用给证据，计划用未来时。说明更大计算量能补上什么证据缺口。

**Technical details** 开头给下一阶段工作量、工期、当前限额和有依据的月需求。挑两三处对本课题确实有用的代码实现，说清减少了哪种重复计算。再写缓存或分区后仍需重新处理的影像及原因。结尾说明如何控制后续用量和复用产物。避免堆 API 名称，避免泛泛夸奖平台。

读完两段后检查能否直接回答“额度保持不变，哪项成果会推迟、缩小或降低质量？提额后哪一步能按期完成？”用已有工期与处理范围回答，不能只留一个差额让审核人猜。若没有依据，不能声称任务会完全停止。

以下是虚构的湿地项目写法，演示材料如何分配。不要复用示例事实。假定项目有两年试点图、保护区实际核查记录、已有缓存代码及上面的批次计量。

> I study how long restored marshes remain connected to the river during the dry season. Reserve staff used our two years of pilot maps to select sites for field checks. Those maps cover two unusually wet years. I plan to extend the record to include dry years and flag months with too few clear observations. The resulting maps will help staff distinguish recurring breaks in connectivity from gaps in satellite coverage when planning their next surveys.

> I expect to need about 1,200 EECU-hours per month during the archive build. The project currently has 1,000. I save one cloud-screened composite per basin and month and reuse it for all marshes in that basin. The earlier years have no cached composites yet. Comparable batches took about five EECU-hours each. The current allowance covers roughly 200 of the 240 new batches planned each month. The uplift would help me keep the dry-year maps on schedule for survey planning. Once the archive is complete, I will update only months with new imagery.

## 填表与交接

2026-12-16 已核对 [Google 申请表](https://docs.google.com/forms/d/e/1FAIpQLSfK_k2-Z-jFGr2ugjDtL2EhC2Njd3DA7nmliKwndxXSjYgMfw/viewform) 的题目。每次从官方帮助页复核入口，按当前页面的字段顺序和分支给答案。无法读表时按下表准备，不承诺题数固定。

| 表单部分 | 需要代办的内容 |
|---|---|
| Quota | 按实际需要及表单允许的选项选择 Partner EECU 或存储。若申请存储，分别核实资产个数、已用 GB、目标总 GB 和估算依据。没有存储申请时跳过该分支 |
| Basic information | 填姓名、登录邮箱、机构全称、个人机构邮箱和机构类型。二者相异时不要用一个邮箱覆盖另一个 |
| Academic information | 给出本人角色、导师、院系、院系网址及实验室网址。没查到实验室主页时保留缺口，不自行编造 |
| Basic information continued | 机构网址、实际使用地国家、同一项目的 ID 与编号、确有其事的 Google 员工联系经历 |
| Project / Use Case / Impact | 选真实适用类别，给完整英文影响说明。首投被拒且此前从未获批的项目，在“此前是否获批”选否。有过批准的同一项目按续期处理 |
| Renewal impact | 另写上轮成果、可量化覆盖、交付与应用、可分享的产出链接。不要用上一轮计划书代替实际进展 |
| Technical details | 给完整英文技术说明，包括当前处理、瓶颈如何影响项目交付、已执行哪些优化，以及下一步为何仍需提额。代码链接按需提供。没有独立 EECU 数字栏时，有依据的预算放进本段 |
| Keep in touch / Verification | 联系意愿和分享故事由本人决定。用项目状态核对非商业验证，不自动作出承诺 |

按“字段｜建议填写内容｜仅供本人核对的来源或缺口”整理，另附两段干净的英文正文。公开链接先核查可访问性，不能擅改权限。最终只追问未解决的关键事项。已有资料就能算出的数字自行计算。没有证据支持的选填声明就删去。

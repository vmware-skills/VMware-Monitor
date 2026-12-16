# 调查时间与来源契约

比较来源前先固定一个目标和包含起止端点的 UTC 数据窗口。返回窗口、源观测时间、
抓取时间、本地证据提交时间分别记录。历史窗口通过 Aria `get_resource_metrics` 的
`begin_time_ms`、`end_time_ms` 传入；raw 和 summary 都剔除该窗口外邻点，并返回
`excluded_outside_window`。统计描述返回的聚合点，保留首尾覆盖与分页缺口。

判断时钟偏移需比较同次调用附近的源时钟和客户端时钟。历史窗口结束到当前时刻的差值
是经过时间，不是时钟偏移。不得编造偏移量或精确到秒的抓取时间；使用真实工具/宿主
时间戳，否则记录未知。

每项事实署给真正包含它的响应，写明 skill、工具、准确参数和字段。调用过两个来源
不会让所有事实都成为双源证据。Monitor snapshot_count 与 Aria 建议文本不同；仅在
Aria 属性中出现的 MOID 不署给 Monitor。

Monitor `get_alarms` 描述当前 active/triggered 告警。Aria 当前告警和资源状态也无法
证明历史窗口没有告警、已恢复告警或事件。历史结论使用对应窗口事件及完整性证据，
否则保留历史缺口。当前空列表及未知 condition_now 不作为历史健康证据。

Debug 用本地提交时钟记录 `recorded_at`。`fetched_at_basis=caller_reported` 表示保留
调用者提供的 fetched_at，未独立核验。省略时 fetched_at 回退为提交时刻，并标记
`submission_time_fallback`，不写成此前源调用的时间。旧证据的来源和 recorded_at 为
null。`time_source` 写实际提供数据时间戳的时钟，不按产品名称猜测。交接时保留原响应
和源调用起止时间；时间与来源表述需对照原记录核查。

## 保留告警与宿主数据源可用性

Aria `list_alerts` 的 `coverage.collection_scope=retained_alert_records`。
`active_only=false` 移除仅活动告警的选择，不查询完整的历史开始/取消事件流。
`total`、`returned`、`truncated`、`next_offset` 只描述返回集合的分页。
保留时间窗、完整历史覆盖和取消事件覆盖均保持未知；翻页完成或空结果无法消除这些
缺口。只描述返回记录在所选时间段内显示的事实，完整历史仍未知；唯一返回记录早于
窗口开始时也一样。只有开始/更新时间，无法证明窗口内没有取消事件。

当前宿主工具面缺某工具，表示本次运行无法使用，不表示环境没有对应产品。例如写
“Log Insight 未接入本次运行宿主，此处无法取得其日志证据”，不写“无 Log Insight”。
配置或清单若已证明产品存在，保留这一事实及宿主访问缺口；没有部署证据时部署状态
为未知。不得由工具缺失推断安装、许可、健康状态或历史无事件。

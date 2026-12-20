# 结构化事件证据

`get_events` 新增 event_id（vCenter Event.key）、event_time_utc、event_time_basis、
entity_ref（源报告的对象ID/类型/名称）及 event_details。授权详情保留 principal、
当前/前一角色ID和传播标志；登录记录保留报告的对端IP，对端可能是代理。

字段从既有事件数据对象投影。缺少ID或对象时保留null；createdTime无时区时UTC基准未知。
托管对象引用读取本地ID，time保留源格式。

安全观察查询使用明确start/end、severity=info、include_routine=true，保留
read_truncated、折叠计数和源窗口，再将结果交Harden report security-events。SSH和
锁定模式按精确EventEx.eventTypeId匹配；PermissionAddedEvent的角色位于
RoleEventArgument，管理员分类需要明确角色ID上下文。失败登录记录失败事实，安全意图未知。

[字段与官方来源](event-evidence.md)。

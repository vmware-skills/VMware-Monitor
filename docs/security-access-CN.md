# 逐对象权限与有来源的暴露报告（候选）

[English 正本](security-access.md)

保留 access-info/get_access_info 的 root folder 诊断；新增 security access /
get_permission_exposure_report 只读选定 vCenter 对象和当前查询会话。候选尚未发布，使用审核绑定
的源码/wheel。

```sh
vmware-monitor inventory clusters --target vc91
vmware-monitor security access --target vc91 --entity-type ClusterComputeResource \
  --entity-id ACTUAL_CLUSTER_MOID --privilege System.View --format json
```

从第一条输出取准确 moid 替换占位，不用显示名或猜ID。还接受 VirtualMachine、Folder、Datacenter、
ComputeResource、HostSystem、Datastore、ResourcePool、Network。ID绑定本次观察的 vCenter UUID；
--expected-vcenter-uuid / --expected-subject 可拒绝不匹配。--privilege 可重复，未指定时仅检查
System.View，不推断其它操作。直接 ESXi 不调用这些 vCenter-only 方法，返回 unknown/error。

## 绑定与分层

先读取 currentSession，并用 SessionIsActive 验证 key/user；解析 typed MoID，通过对象属性读取
确认引用可用，随后只查询该实体/会话/权限集合。要求一个同对象响应、每权限恰好一个布尔答案；
对象权限查询结束再核当前会话/主体同值且仍 active；session.scope=effective_access_window
描述该窗口，effective_access单独记录观察UTC。输出目标/实例/对象/主体与会话证明范围，
不返回 session key 或其摘要。binding.subject仅为消毒/裁短显示；准确主体绑定见
binding.subject_identity，scheme为vcenter-uuid-userName-sha256-v1：规范vCenter UUID、NUL分隔符、
完整当前userName的UTF-8序列取SHA256。显示裁短/消毒后仍可区分。标识仅绑定时点用户名，
不充当不可变目录ID或成员证明。

完整有效 false 为 not_granted_on_entity；失效/更换/异主体会话和缺失/重复/错对象/非布尔响应
均 unknown。权限拒绝停止原路径，不重试凭据。SessionIsActive 需要 Sessions.ValidateSession；
没有该能力时返回 unknown/NoPermission，本功能不赋权。结果只描述观察时点。

RetrieveEntityPermissions(inherited=True) 与相关 role 定义单列为调用者可见的管理事实，保留定义
权限的实体引用、propagate/group，包含 complex entity 的父引用。缺响应/role定义保留 unknown，
不从枚举推导目录/嵌套组成员或全域权威性。枚举完成后单独核会话；枚举被拒绝、缺项或期间
会话变化时，该层为unknown且入口返回错误，保留此前已验证的对象权限事实及其时间。
不修改 grant、role、session 或 IdP。

官方契约：[AuthorizationManager](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.AuthorizationManager.html)、
[SessionManager](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.SessionManager.html)。

## 可选端点材料

--exposure-file FILE 接收显式本地 version-1 JSON（常规UTF-8文件，≤1MiB）；不探测端点/网段，
不改防火墙。同一逻辑内容可传 MCP 的 exposure_evidence。审计隐藏来源参数/路径，目标、实体类型/
ID、权限选择和预期绑定沿现有审计消毒。

```json
{
  "schema_version": 1,
  "endpoint_alias": "vc91",
  "observations": [{
    "source_id": "operator-export-1", "vantage_id": "admin-lan",
    "destination_alias": "vc91", "service": "vsphere-soap",
    "observed_at_utc": "2026-12-25T00:00:00Z",
    "reachable": true, "tls_verified": null, "path": "direct"
  }],
  "static_rules": [{
    "source_id": "firewall-export-1", "destination_alias": "vc91",
    "service": "vsphere-soap", "observed_at_utc": "2026-12-25T00:00:00Z",
    "decision": "unknown", "coverage": "selected_rule_only"
  }]
}
```

仅为 schema 示例，未执行这次网络观察。对象封闭；source/vantage/endpoint 是有界标识，不放URL/
秘密。service 为 vsphere-soap/mcp-http/mcp-https/management-https；reachable/tls_verified 为
布尔/null，path 为 direct/proxy/unknown；静态 decision 为 allow/deny/unknown，coverage 为
selected_rule_only/provided_rule_set_unknown_completeness。时间必须带时区，所有行的目标别名
必须一致。不同来源标签或两个 vantage 名不证明网络独立；输出保留逐行可达/TLS/规则，scope 为
provided_unverified_historical，多来源独立性和全局暴露保持 unknown。TLS失败不推导全域安全不可达。

## 入口与审计

CLI默认JSON，--format text保留同样事实/范围。对象查询完整时退出0，即使某权限未授予；
未确定/非法对象或会话证据、管理枚举缺项退出2。Policy拒绝沿既有退出1。MCP查询错误走既有 isError/共享错误视图，
实际已观测权限negative是成功诊断帧。每次入口沿既有Policy/审计，在连接前先判，不旁路只读/角色/
授权。旧root诊断单独保留；IdP与缺少的受限账号/TLS/网络来源明确unknown，安装/源码/依赖身份另核。

## 验收缺项与远程准备

只使用既有登记vc91/vc8test配置，由环境负责人提供有效账号和准确实体；不为测试改权限。
管理员当前会话可做正向对照；受限root/child覆盖、真实过期、IdP成员来源、严格CA/SAN/TLS负例、
服务端来源及独立网络vantage需预置。合成/SDK与这些真机门分列。本机profile缺对应目标/凭据时，
在已有配置的测试机运行固定材料。保留CLI stdout/stderr、SDK帧、UTC/退出/身份及匹配审计，
回传已审脱敏集合，不发凭据/配置。

IdP导入适配等待实际获准provider/导出契约，本切片保留unknown；独立网络来源认证尚未实现。

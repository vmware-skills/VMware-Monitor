<!-- mcp-name: io.github.vmware-skills/vmware-monitor -->

MCP 接入：[定位、连接方式、安全与审计指南](https://github.com/vmware-skills/marketplace/blob/main/docs/mcp-guide-CN.md)。

# VMware-Monitor

<!-- weekly-highlights:2026-12-07:start -->
## 本周更新 — 2026 年 12 月 7–13 日

以下区分截至本次更新时的主线改动与已发布内容。

- 发布 2.7.0：新增只读迁移评估，提供就绪状态、依赖与波次；快照读取失败保留为未测量，零主机集群的补丁合规保留为未知。
- 新增只读 HyperArmor 部署摘要，MCP 工具共 37 个。机群计数仅为上下文，不证明资产已受保护。
- 本周较早发布的 2.6.5 为健康事件补充对象，将成功 DRS 迁移归为信息级，不再仅因精简置备超配而告警。8.0.3 真机迁移检查覆盖 14 台 VM，目标平台兼容性和七项覆盖缺口仍单列。

详见[发布说明](RELEASE_NOTES.md)。
<!-- weekly-highlights:2026-12-07:end -->

VM 调查的事件时间线仅包含所选虚拟机的事件；关联主机、集群、数据存储的状态和告警仍保留。查看这些对象的事件历史时，请单独调查对应对象。

<a id="readme-overview"></a>

沿着证据，找到 VMware 基础设施中需要关注的对象。

[English](https://github.com/vmware-skills/VMware-Monitor/blob/main/README.md) · 简体中文

社区维护 · MIT 开源 · 非 VMware/Broadcom 官方产品。

[![24 秒调查示意演示](https://raw.githubusercontent.com/vmware-skills/marketplace/main/assets/demos/vmware-skills-zh.gif)](https://github.com/vmware-skills/marketplace/releases/download/demos-2026-11-13-operations/vmware-skills-zh.mp4)

GIF 使用合成数据；视频包含脱敏的历史截图。[下载家族 AI 配音介绍（约 3 分钟）](https://github.com/vmware-skills/marketplace/releases/download/demos-2026-11-13-operations/vmware-skills-zh.mp4)

<a id="readme-capabilities-and-workflows"></a>

## 能解决什么问题？

- 汇总集群与跨 vCenter 的关注优先级。
- 关联 VM、主机、数据存储和事件观测。
- 明确展示不可读取对象与证据缺口。
- 评估迁移前就绪度、声明式依赖与建议批次，不执行迁移。
- 从一个已配置的 Console 读取存储的 HyperArmor 部署摘要（固定只读路由，不访问 vSphere；本仓库未在真实 Console 上验证）。

<a id="readme-quick-start"></a>

## 快速开始

先从一个 vCenter 取得一次有用的只读结果：

```sh
uv tool install vmware-monitor==2.7.0
vmware-monitor init
vmware-monitor doctor
vmware-monitor attention
```

需要 uv 与 Python >=3.10。`init` 在本地询问目标与凭据、写入配置，并提供连接测试。使用授予 vCenter **Read-Only** 角色的专用账号，保持 TLS 验证开启并信任组织的 CA。已有配置会保留，除非你选择覆盖。

`doctor` 通过后，确认 `attention` 为预期目标返回可读取的事实。目标不可达或权限不足表示接入受阻，不代表环境健康。[配置与排障](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md#configuration)。

执行 `init` 后可一键安装：[Claude Desktop 扩展（.mcpb）](https://github.com/vmware-skills/VMware-Monitor/releases/download/v2.7.0/vmware-monitor-2.7.0.mcpb) · [在 VS Code 中安装](https://insiders.vscode.dev/redirect/mcp/install?name=vmware-monitor&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22vmware-monitor%3D%3D2.7.0%22%2C%22vmware-monitor-mcp%22%5D%7D)。两者运行同一个固定的 2.7.0 版本，读取 `init` 写入的配置。

Agent 宿主安装见本模块的[配置指南](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md)，以及 [Cursor、Codex、Gemini CLI、Cline 与本地模型示例](https://github.com/vmware-skills/marketplace/blob/main/docs/agent-hosts-CN.md)。WorkBuddy 用户可在 [SkillHub](https://skillhub.cn) 搜索 `vmware-monitor` 安装技能，并按 [WorkBuddy 说明](https://github.com/vmware-skills/marketplace/blob/main/docs/agent-hosts-CN.md#workbuddy) 注册 MCP。

选模型可用[共享模型自测流程](https://github.com/vmware-skills/marketplace/blob/main/model-fit/RUNNER-CN.md)：统一任务、复核质量与安全，再按任务组选择最小已测通过配置；不代表生产质量保证。

<a id="readme-safety-and-audit"></a>

## 使用边界

不提供修改 VMware 基础设施的工具。本地配置、审计与报告仍会写入文件；可选 daemon 和 webhook 行为另有说明。可选 HyperArmor Console 摘要只发起一次固定 HTTPS 请求，从不调用 vCenter/ESXi。

<a id="readme-mcp-configuration"></a> <a id="readme-troubleshooting"></a> <a id="readme-reference"></a>

## 详细文档

- [能力范围](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/capabilities.md)
- [CLI 用法](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/cli-reference.md)
- [Agent 使用约束](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/agent-guardrails.md)
- [详细用法与架构](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/detailed-guide-CN.md)
- [MCP 启动配置](https://github.com/vmware-skills/VMware-Monitor/blob/main/.mcp.json)
- [唯一技能指令正本](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/SKILL.md)

<a id="readme-companion-skills"></a>

属于 [VMware Skills 家族](https://github.com/vmware-skills/marketplace/blob/main/README-CN.md)：15 个 skill、14 个 MCP server 与一个共享 Policy 库。如果对你有用，欢迎 Star 家族门户。

<a id="readme-license"></a>

[分享接入进度或首次结果](https://github.com/vmware-skills/marketplace/issues/new?template=setup-feedback.yml) · [在团队中使用？](https://github.com/orgs/vmware-skills/discussions/71) · [报告问题](https://github.com/vmware-skills/VMware-Monitor/issues) · [MIT](https://github.com/vmware-skills/VMware-Monitor/blob/main/LICENSE)

## 本地安全态势候选（SP-1/2/3）

未发布本地候选，不是运行或完整漏洞覆盖结果。VMSA目录仍截至2026-10-19；未核得新官方响应矩阵，不编修复行，KEV/CVSS富化不推进该日期。保留matcher历史证据，另将未核时间区间/失败源的当前暴露标未知。覆盖列表仅目录条目/分支，不代表全公告或全资产，未知分母为null。

Harden additive `security_posture` 分开暴露、缓解、补丁、基线；`list_violations` summary/standard/full均保留状态、时间、源健康与缺口。CLI JSON/text/CSV带目录限制，不改旧历史证据。生产报告没有verified控制/进程证据输入，缓解/补丁保持unknown；仅明确核实的内部证据可判独立事实，任务成功/配置模式/build字符串/基线pass均不证明补丁正在运行。

Monitor复用已有compliance/last-apply及有界nested base_image/components。新增patch_evidence为unknown，因契约不证明有效进程。无新vSphere endpoint/refresh/check或写面。独立的HyperArmor部署摘要适配（SP-4）已在本仓库构建中提供；它只访问一个固定Console路由，且未在真实Console上验证。applied但旧进程仍在需准确应用及残留进程/重启证据才为pending，否则unknown。

坏富化cache或已记录失败更新保旧目录/cache并暴露失败健康。更新失败只记录本地非秘密状态，不覆盖旧cache或多发请求。不提供自动VMSA发布流程。真实host/权限/数据流/LivePatch仍NOT_TESTED，离线测试分列。本候选不授权安装、凭据、后端/模型、patch/reboot、push或发布。

事件显示关联对象；DRS 成功迁移按信息事件处理。置备超配仅作容量参考，实际使用率 >=90% 才触发本工具容量提示（不是 vCenter 告警）。增长率需要历史数据，不从单次快照推断。

测试：[本地测试与验收边界](TESTING-CN.md)。

## 结构化事件证据

[结构化事件证据](skills/vmware-monitor/references/event-evidence-CN.md).

[本地部署报告（候选）](docs/deployment-check-CN.md)：显式本地 manifest 与可选启动证据。

[逐对象安全报告（候选）](docs/security-access-CN.md)

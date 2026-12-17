# Mac订阅Claude前环境检查和清理

[English](README.md) · [SKILL 正文](skills/claude-environment-cleanup/SKILL.md) · [完整 Agent 任务](skills/claude-environment-cleanup/references/agent-prompt.zh-CN.md)

这是一个面向 macOS 的开源 Agent Skill，用来检查 Claude 缓存和旧登录，按授权清理本机数据，并留下能复查的操作记录。默认保护可用付费会话、项目、聊天、第三方 API 配置和其他服务授权。

## 最快的用法

把以下内容发给能够访问目标 Mac 的 Agent。

```text
请从 https://github.com/Maravetech/mac-claude-pre-subscription-check-and-cleanup
安装 skills/claude-environment-cleanup 目录中的技能，并阅读 SKILL.md。
先只读检查本机 Claude 缓存、浏览器资料和保存的登录，标出应保护的付费会话。
向我说明能清什么、会影响什么、还有什么没检查，先不要删除。
已有同名技能时先检查，不直接覆盖。
```

确认范围后，可使用[完整任务模板](skills/claude-environment-cleanup/references/agent-prompt.zh-CN.md)。模板包含清理旧登录的授权，默认保护仍可用的付费会话。安装技能本身不会清理电脑。

## 覆盖哪些维度

| 维度 | 处理内容 |
|---|---|
| 设备和运行状态 | 内存压力、相关进程、未保存内容，Stats 可选 |
| 浏览器资料 | 常见浏览器、独立资料和项目临时浏览器，按实际情况检查 |
| 浏览器存储 | Cookie、站点存储、IndexedDB、Service Worker、缓存及权限 |
| 桌面应用 | Claude、Claude-3p，区分用户内容和临时数据 |
| Claude Code | 默认和多配置，区分会员授权、托管身份和 API |
| 账号工具 | Quota、Science、Magpie 等保存登录与自动重连 |
| 钥匙串 | 选定登录凭据，保留共享加密项 |
| 扩展和外部授权 | 核对连接身份及其他服务 MCP OAuth |
| 受保护资料 | 付费会话、项目、聊天、API 设置、备份与其他设备 |
| 网络边界 | 默认只读，具体变更须单独授权 |
| 延迟清理 | 检查旧任务，不自动创建或重放后台删除 |
| 验收和记录 | 同范围复查，区分完成、部分完成、未核实和待处理 |

这些维度由技能指导 Agent 处理。自动脚本只覆盖其中一部分，不能把文档范围当作一键自动能力。

## 自动脚本做什么

- `inventory.py` 只读统计预设路径中的部分 Cookie、IndexedDB 和目录存在性，不读取认证值，不访问钥匙串。
- `cache.py` 默认只预览，可按授权删除 Claude、Claude-3p 的指定缓存及 Claude Code 的模型列表缓存。
- 浏览器站点移除、账号登出和长期凭据处理优先走应用原生入口，没有打包直接改写共享浏览器数据库的功能。
- 自动脚本不安装后台任务、不修改网络、不上传遥测。实际目录和进程名随版本变化，未覆盖项会明确说明。

精确路径、三组缓存、返回状态及失败处理见[清理细则](skills/claude-environment-cleanup/references/cleanup.md)。

## 安装与调用

真实清理需要 macOS，辅助脚本需要 Python 3.9+。浏览器和凭据操作还需要对应界面或受支持工具的访问权限。无需安装 Stats，运行时 Python 不依赖第三方包。

克隆仓库后，将整个 `skills/claude-environment-cleanup` 文件夹复制到 Agent 的技能目录。当前 Codex 用户级目录为 `~/.agents/skills/`。已有同名目录时先检查，避免覆盖或重复安装。

完整命令见 [English README 的安装部分](README.md#install-locally)。随后调用 `$claude-environment-cleanup`。其他兼容 Agent Skills 的客户端按各自文档安装，跨客户端的实际运行尚未逐一测试。

这是采用 [Agent Skills 开放格式](https://agentskills.io/specification)的独立技能仓库，尚未提交插件市场。

## 能保证什么

每次清理按具体对象、授权、前后结果和证据交付。占用、数据共用、关联授权、路径不明等情况会保留未完成项，避免把未知写成成功。

清理不能保证订阅成功，也无法解除服务端限制。一个账号的 Pro 生效不能证明另一个账号的 Team 恢复。配置文件被保留和第三方连接已经验证是两种不同结果。

## 测试和贡献

离线测试只操作临时合成资料，不清理真实账号。测试范围包括只读行为、域名边界、符号链接、硬链接、文件变化、进程占用和部分失败。CI 还校验元数据、资源链接及公开文件中的敏感内容模式。

开发命令见 [README](README.md#development-and-verification)，贡献要求见 [CONTRIBUTING.md](CONTRIBUTING.md)。报告问题前请脱敏，不上传真实浏览器数据库、令牌、个人清理记录或支付资料。

采用 [MIT 许可证](LICENSE)。这是独立社区项目，与 Anthropic 和 OpenAI 无隶属或背书关系。公开仓库仅包含通用流程和合成示例。

# Mac订阅Claude前环境检查和清理

Mac environment checks and cleanup before subscribing to Claude.

[简体中文](README.zh-CN.md) · [Agent instructions](skills/claude-environment-cleanup/SKILL.md) · [Copy-ready task](skills/claude-environment-cleanup/references/agent-prompt.zh-CN.md)

A community-maintained macOS Agent Skill for inspecting Claude caches, removing selected old logins, and documenting the result while preserving projects, chats, API configurations, and protected paid sessions.

The skill packages reusable instructions with optional Python helpers. The operational instructions and task template are in Chinese. Agents should report in the user's language. Script output uses English JSON keys.

## Start with your agent

Send this repository URL to an agent with access to the target Mac and ask it to install `skills/claude-environment-cleanup`. For a read-only first run, use this prompt.

```text
Install the claude-environment-cleanup skill from
https://github.com/Maravetech/mac-claude-pre-subscription-check-and-cleanup
using the skills/claude-environment-cleanup directory.
Read SKILL.md, inspect this Mac's Claude environment without deleting anything,
identify protected paid sessions, and report the proposed cleanup scope.
Do not overwrite an existing skill installation without inspecting it.
```

After reviewing scope, request the cleanup you need. The [copy-ready task](skills/claude-environment-cleanup/references/agent-prompt.zh-CN.md) includes explicit authorization for local old-login cleanup and preserves usable paid sessions by default.

## Install locally

Requires macOS for real cleanup, Python 3.9+ for helpers, and an agent with local filesystem access. Browser and account operations need the corresponding native UI or a supported authenticated tool. Stats is optional. Runtime scripts use the Python standard library and make no network requests.

Clone the repository, then copy the **skill directory**, including its scripts and references, into your agent's skill location. For current Codex user-scope discovery, use the following commands. The guarded copy refuses to overwrite an existing installation.

```bash
git clone https://github.com/Maravetech/mac-claude-pre-subscription-check-and-cleanup.git
cd mac-claude-pre-subscription-check-and-cleanup
mkdir -p "$HOME/.agents/skills"
if [ -e "$HOME/.agents/skills/claude-environment-cleanup" ] || [ -L "$HOME/.agents/skills/claude-environment-cleanup" ]; then
  printf '%s\n' 'Skill already exists. Inspect it before updating.'
else
  cp -R skills/claude-environment-cleanup "$HOME/.agents/skills/claude-environment-cleanup"
fi
```

Invoke `$claude-environment-cleanup`. Avoid installing the same skill name in multiple discovery locations. Other Agent Skills-compatible clients can use their documented installation location. Support depends on their local tools and permissions, and cross-client execution has not been tested.

The layout follows the [Agent Skills specification](https://agentskills.io/specification). See the [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills) for current installation and discovery behavior. This repository distributes a standalone skill and has not been submitted to a plugin marketplace.

## What is automated

| Area | Included automation | Agent-guided work |
|---|---|---|
| Chromium profiles | Partial Cookie counts, selected IndexedDB counts, extension-directory presence | Profile identity, site removal, cache management |
| Desktop and embedded browsers | Partial inventory at preset paths | Actual path verification, logout, native site controls |
| Claude Desktop / Claude-3p | Preview and deletion of listed reproducible caches | Account and user-content separation |
| Claude Code | Model-catalog cache preview and deletion, config-path presence | Per-config login status and logout |
| Quota, Science, Magpie | Selected path presence | Saved-login and linked-authorization review |
| Keychain | No script access | Selected credential removal after authorization |
| Safari / Atlas / Firefox | Some path-presence checks, no automated site cleanup | Native browser inspection |
| Deferred cleanup | No scheduler or background agent | Explicitly scoped, separately authorized handling |

See [the exact coverage and paths](skills/claude-environment-cleanup/references/cleanup.md). Preset browser paths can become outdated. Inventory does not enumerate every profile, scan every storage type, prove login status, or establish subscription eligibility.

## Preview and apply

From the skill directory, preview commands never delete files.

```bash
cd skills/claude-environment-cleanup
python3 -B scripts/inventory.py
python3 -B scripts/cache.py --group desktop
```

After authorizing that group and normally closing the relevant application, preview it again. Set `CLAUDE_CACHE_DIGEST` to the actual `digest` from that preview, then apply it.

```bash
python3 -B scripts/cache.py --group desktop --apply "${CLAUDE_CACHE_DIGEST:?set the current preview digest}"
python3 -B scripts/cache.py --group desktop
```

Groups are `desktop`, `desktop-3p`, and `code`. A changed snapshot, a detected running application, links, or unsafe entries blocks deletion. Partial completion is reported. The script preserves directories and has no rollback. Process and concurrent-change checks are best-effort, and the tool is intended for a trusted local account. Do not use sudo.

## Boundaries and privacy

- Cleanup starts with read-only scope identification. Installing or selecting the skill alone does not authorize deletion.
- Preserve paid sessions unless explicitly included, user content, API configurations, other services' OAuth, shared keys, password stores, backups, and other devices.
- Use native site controls and account logout. Shared browser databases are not directly edited by this skill.
- Network configuration is read-only unless a specific change is separately authorized. No device-identity changes, session copying, payment actions, or account deletion are included.
- Scripts send no telemetry. Reports can contain local operational metadata and should stay private. Do not attach credentials or real browser databases to issues.
- Cleanup cannot guarantee a successful subscription, remove service-side restrictions, or establish why a payment succeeds.

## Development and verification

```bash
python3 -B -m unittest discover -s tests -v
python3 -m pip install -r requirements-dev.txt
python3 -B tools/validate.py
```

Tests use synthetic temporary directories and databases. They exercise scope boundaries, read-only behavior, symlinks, hard links, changed snapshots, busy applications, and partial failures. CI runs synthetic tests on Linux and macOS. It does not delete real caches, authenticate accounts, test every browser version, or exercise every client UI.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before changing deletion targets, and [SECURITY.md](SECURITY.md) for reporting a vulnerability. The repository includes no personal cleanup logs, authentication artifacts, or billing examples.

## License and affiliation

MIT. Copyright 2026 Maravetech contributors. This is an independent community project. Claude and Anthropic are trademarks of their respective owners. This project is not affiliated with or endorsed by Anthropic or OpenAI.

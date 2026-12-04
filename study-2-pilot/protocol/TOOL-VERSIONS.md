# Tool versions

Recorded during the preflight on 2026-12-03. This list replaces `ENVIRONMENT.md`, the preflight record, which is not published because it describes the operator's machine and user configuration in detail. Other documents in this folder still refer to it by name.

| Item | Version |
|---|---|
| Operating system | macOS 27.0.1 (Apple silicon, arm64) |
| git | 2.54.0 (Apple Git-157) |
| Python | 3.9.6 (`/usr/bin/python3`, the system interpreter; the scripts use the standard library only) |
| Go | go1.27.4 darwin/arm64, used with `GOTOOLCHAIN=local` |
| C compiler | Apple clang 21.0.0 (needed by the SQLite driver) |
| Claude Code | 2.1.335, VS Code extension |
| Main model of every run | Claude Sonnet 5.5 (`claude-sonnet-5-5`), effort medium, auto mode for permissions |
| Reviewer agents in B runs | Claude Opus 5.5 (`claude-opus-5-5`), requested by the framework's configuration |
| DevHarness | 0.3.3-alpha, commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9` |
| gotify/server | v3.1.1, commit `e6361caa512547052b1013dbf4544e6d7ff32604` |

The user-level Claude Code configuration was the same for all four runs: a `~/.claude/CLAUDE.md` with six rules on commit and pull-request attribution, two user-level hooks of terminal and session-state tools, which were not observed to add text to a session, and user-level skills, none of them part of DevHarness. No plugin, MCP server or sandbox setting was enabled at user level in `settings.json`.

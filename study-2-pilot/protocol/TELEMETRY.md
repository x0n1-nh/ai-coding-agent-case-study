# Telemetry: what the transcripts contain and what the collector uses

Claude Code 2.1.335, VS Code extension (entrypoint `claude-vscode`), macOS. Every field below was observed in real transcripts on this machine:

- the preparation session's own transcript;
- for subagents and DevHarness hooks, an older DevHarness probe transcript of the owner's;
- for the duplicate property, a structural survey of all 158 local transcripts.

The survey read keys, counts and hook command strings only.

## Where the data is

| Store | Path | Used by the collector |
|---|---|---|
| Main transcript, one file per session | `~/.claude/projects/<workspace path with / replaced by ->/<sessionId>.jsonl` | yes |
| Subagent transcripts | `~/.claude/projects/<dir>/<sessionId>/subagents/agent-<agentId>.jsonl` | yes |
| Subagent metadata | `.../subagents/agent-<agentId>.meta.json` (`agentType`, `model`, `effort`, `toolUseId`, `description`, ...) | yes (model alias and agent type) |
| File history | `~/.claude/file-history/<sessionId>/` | captured, not used |
| Session environment | `~/.claude/session-env/<sessionId>/` | captured, not used |
| Running-session marker | `~/.claude/sessions/<pid>.json` | captured, not used |
| Prompt history | `~/.claude/history.jsonl` | does not exist on this machine |

`capture.sh` archives the project folder of the workspace, which holds the main transcripts and the subagent transcripts, together with the session-keyed stores.

## Records (one JSON object per line)

`type` takes these values: `user`, `assistant`, `system`, `attachment`, and bookkeeping types. The bookkeeping types are `queue-operation`, `api-request`, `api-request-blob`, `api-request-shape`, `data-flow-records`, `session-owner`, `last-prompt`, `ai-title`, `file-history-delta`, `file-history-snapshot`, `tools-used`, `atis-latch` and `derived-from`. Every record has `timestamp`, except some bookkeeping types. Most records have `uuid`, `sessionId` and `isSidechain`.

- **`assistant`**
  - Fields: `message.id` (the response identifier), `message.model` (the model that served the response), `message.usage` and `requestId`. The record also carries `requestedModel`, `effort` and `perTurnEffort`.
  - `message.usage` holds `input_tokens`, `output_tokens`, `cache_read_input_tokens` and `cache_creation_input_tokens`, plus `cache_creation`, `server_tool_use`, `service_tier` and similar.
  - API errors appear as `message.model == "<synthetic>"` with `isApiErrorMessage`.
- **`user`**
  - A message the person typed has `origin.kind == "human"` (and `turnOrigin == "human"`).
  - Tool results are `user` records whose content holds `tool_result` blocks. They carry `toolUseResult`, `permissionMode`, and, for Bash, `sandboxed`, `sandboxViolations` and `permissionDecision`.
  - The compaction summary is a `user` record with `isCompactSummary: true`. It also carries `turnOrigin == "human"` but has no `origin`. For that reason the collector does not use `turnOrigin`.
  - `isMeta` marks injected text.
  - A slash command the person typed is a `user` record whose text starts with `<command-name>/name</command-name>`, followed by `<command-args>`. It has no `origin`. Before it comes an `isMeta` `<local-command-caveat>` record, and after it a `<local-command-stdout>` record. A shell command typed with `!` is a `user` record starting with `<bash-input>`, followed by `<bash-stdout>` and `<bash-stderr>`. The probe's `/compact` was written this way (AM-11). The `bash-input` form comes from the format, not from the probe.
- **`system`**
  - `subtype` is one of `stop_hook_summary` (`hookInfos[{command, durationMs}]`, `hookErrors`, `preventedContinuation`), `compact_boundary` (`compactMetadata.trigger` = `manual` or `auto`, `preTokens`, ...), `local_command` (`commandRun.command`; read as a slash command for older transcripts, but the probe wrote none for its `/compact`), `informational`, and others.
- **`attachment`**
  - `attachment.type` is one of:
    - `hook_success`, with `hookEvent`, `hookName`, `command`, `exitCode`, `stdout`, `stderr` and `durationMs`;
    - `hook_system_message`;
    - `hook_additional_context`;
    - `hook_blocking_error`, with `blockingError`;
    - several context types.
  - SessionStart and Stop hook records are in the main transcript. SubagentStop hook records are in the subagent's own transcript.
- **Agent tool**
  - Input: `subagent_type`, `description`, `prompt`, optional `model`, `effort` and `run_in_background`.
  - Result `toolUseResult`: `agentId`, `resolvedModel`, `status`, `usage`, `totalTokens` and `totalDurationMs`.
  - `agentId` names the subagent transcript file.

## Duplicates and how they are removed

- One model response is written as several `assistant` records, one per content block (thinking, text, each tool call).
- The copies share `message.id` and `requestId` and carry identical `usage`. The survey found 19,644 assistant records, 8,176 distinct `message.id`, and 6,650 groups with more than one record. None of the groups had differing usage, and no `message.id` occurred in more than one file.
- The collector counts usage once per `message.id` across all files of a run, main and subagent together, and skips `<synthetic>` records.
- Tool calls are counted once per `tool_use.id`. Subagent launches are counted once per Agent `tool_use.id`.
- On this session's transcript: 314 assistant records, 118 responses counted, 196 duplicates removed. On the older probe: 41 responses (39 main, 2 subagent), 67 duplicates removed.

## Compactions

- Counted from the transcripts as `system` records with `subtype == "compact_boundary"`, deduplicated by `uuid`. Those in the main transcripts and those in subagent transcripts are reported separately, with the trigger.
- Each boundary is followed by one `isCompactSummary` record and one `derived-from` record with `via: "compact"`. The session continues in the same file.
- This session had one automatic compaction: the collector reports `main: 1, by_trigger: {auto: 1}`.
- `.claude/compaction.log`, written by DevHarness from two hooks, is not read. The probe's `check-probe.sh` prints both figures. For the single `/compact`, the collector must report exactly 1.

## Metrics and their status

| Metric | Source | Status rule |
|---|---|---|
| `tokens` | deduplicated usage by model, main vs subagents, by type: output, input, cache read, cache write | `incomplete` if any launched subagent has no transcript, or a response has no usage |
| `models` | `message.model` per response; `requestedModel`; the operator alias and the framework's reviewer aliases from `runs.json`, printed apart from the observations | `ok` |
| `effort` | `effort` field of assistant records | `ok` when present; otherwise `unavailable`, "selected by the operator, not independently verified" |
| `compactions` | `compact_boundary` | `ok` |
| `time` | `elapsed` = first to last timestamp of the main transcripts. `owner_wait` = from the last assistant record, stop-hook summary or command output before each owner message after the first and before each typed command, to that message or command, plus AskUserQuestion call to answer. Overlapping waits are merged, and time inside logged quota or absence intervals is subtracted, so nothing is counted twice. `quota_wait` and `operator_absence` come from the owner log. `session_time_excluding_waits` = elapsed − owner_wait − quota_wait − operator_absence | `incomplete` without an owner log |
| `owner_inputs` | owner messages after the first prompt, classified by exact match against `owner-sentences.json` (answer, approval, continue, other); AskUserQuestion answers counted as answers; typed slash and `!` shell commands (the `user` records above, and `local_command` records not already found that way) listed under `slash_commands` with time, kind and arguments, and counted as other; ACTION lines of the owner log; permission-dialog decisions made by the person (`permissionDecision.source` starting with `user`, on tool-result records), counted in the total and listed; permission rejections by reason code are listed | `incomplete` without an owner log |
| `sessions` | main session files, and those that contain owner messages. More than one = continued in a different session | `ok` |
| `subagents` | launches with requested alias, `resolvedModel`, `.meta.json` model and the served `message.model`; reviewer launches = agent type `dh-critical-review` or `dh-security-review` | `incomplete` if a transcript is missing |
| `web_calls` | WebFetch and WebSearch tool calls, plus `web-fetch` agent launches | `ok` |
| `outside_paths` | every tool call naming a path outside the workspace: file-tool path arguments, absolute, `~` and `../` paths in Bash commands, and the names of forbidden folders in Bash commands. Each is classified `permitted`, `forbidden` or `other` (section 10), with the tool result's error flag. A forbidden access counts as succeeded when the result has no error flag and no failure text (`Permission denied`, `No such file`, `Operation not permitted`, ...) | `ok` |
| `size` | `git diff --numstat <start commit>` of the captured tree plus untracked files (`git ls-files --others --exclude-standard`), by path category: product code, tests, API description (`docs/*.json`), process (`.claude/`, `.devharness/`, `openspec/`, `CLAUDE.md`, DevHarness owner files, new top-level `*.md`), other product files. Ignored files are listed, not counted; `ui/build/` is excluded. `RUN-PROMPT.md` and `PROBE-PROMPT.md` at the workspace root are the operator's prompt copies, not run output: they are listed under `prompt_files_not_counted` and not counted. The B start commit contains the installation, so the installation is not in this count | `unavailable` without the captured git data |
| `run_status` | owner log `STATUS` line | `unavailable` if absent |

## Limits

- Detection of outside paths rests on text in the transcript. A path assembled inside a script escapes it. A relative `../` path is resolved against the workspace root, not the command's current folder, so it can be misclassified as `other`. `other` entries are printed for the reader.
- The `sandboxed` flag on a Bash result says whether that command ran in the sandbox. A command is excluded from the sandbox only when it equals the pinned call exactly. The older probe shows the verify call prefixed by `cd ... &&` running inside the sandbox.
- Hook output written to the terminal is not in the transcript. Only the attachment records above are.
- Effort is a field written by Claude Code itself. Nothing else confirms it. That the field is present is reported, not interpreted.

# Agent harness operator guide

`opencode.jsonc` defines the four project roles and their effective permissions; [AGENTS.md](../AGENTS.md) is the operating agreement loaded into every session. This short guide covers validation, permission limits, one realistic delegation example and recovery when a capability is unavailable.

## Roles and models

| Role | Mode | Configured model | Access summary |
| --- | --- | --- | --- |
| `developer` | primary (default) | `opencode-go/deepseek-v4.1-flash#max` | Local edits, tooling, environment provisioning (`uv sync --locked`), verification, commits and authorized publication; only delegator. |
| `principal` | subagent | `opencode-go/deepseek-v4.1-flash#max` | Read-only design advice; project inspection, Just Enough skill and safe Git reads. |
| `tester` | subagent | `opencode-go/muse-ember-1.1#max` | Inspection, tests-only edits under `tests/` and exact `uv run --no-sync pytest` in the developer-prepared environment; assesses behavior and test effectiveness. |
| `reviewer` | subagent | `opencode-go/muse-ember-1.1#max` | Read-only inspection of the complete committed diff and supplied evidence; no test runner. |

Only the `opencode-go` provider is allowed. Visible built-in roles (`build`, `plan`, `general`, `explore`) are disabled; hidden internal helpers remain available to OpenCode. Only `developer` can invoke the three named subagents; subagents cannot delegate and `experimental.subagent_depth` is `1`.

The root `model` is `opencode-go/deepseek-v4.1-flash`: V2 root model selection does not retain a `#variant`. The provider model setting `settings.reasoningEffort: "max"` keeps the primary default at max effort, while each agent also declares its model reference with `#max`. With OpenCode 2.6.3 locally, `opencode debug agents --standalone` resolves all four agents to the expected provider, model and `variant: "max"`; both model IDs exist under `opencode-go` with a `max` variant. Distinguish configured values (`opencode.jsonc`), resolved values (effective agent/catalog metadata such as `opencode debug agents`) and observed values (fresh session metadata and actual tool behavior). Recheck after OpenCode upgrades and report unsupported or unverified variants instead of silently substituting a model, provider or reasoning level.

The [Just Enough skill](../.agents/skills/just-enough/SKILL.md) is tracked under `.agents/skills/` and discovered from the repository without global installation. It stays discoverable on demand (`@just-enough` or the `skill` tool with ID `just-enough`) and is optional, not a mandatory gate or extra agent.

## Validation commands

Run from the repository root in a fresh shell:

```sh
opencode debug config
opencode debug agents
git diff --check <base>..HEAD
```

Use `--standalone` (and a fresh shell unsetting any harness overrides) if a background server caches an earlier configuration. `debug config` lists loaded configuration sources and provider/model metadata; `debug agents` lists registered roles with effective ordered permission rules. These are configuration observations, not proof of runtime enforcement. For harness changes, also open a fresh session or disposable checkout to observe role identity and model/variant metadata, skill discovery, base-to-HEAD diff access, and allowed/denied operations against harmless dummy files. Keep raw debug output and transcripts out of Git.

## Permission model and limitations

- Permission rules are ordered; the last matching rule wins. Defaults load first, then global configuration, then project configuration, then agent rules. `policies` are hard denials evaluated after permissions and saved approvals. A `tool.use` allow in a policy only lifts an earlier broader policy deny; it never grants access by itself.
- `developer` gets broad shell and edit access with approval prompts for `git push`, `gh pr create`/`gh pr edit`, recursive `rm`, `git reset --hard`, `git clean` and branch deletion. Policies hard-deny non-Go providers, force/all/mirror pushes, common explicit pushes to `main` (including fully qualified `refs/heads/main` destination refs), merges except fast-forward-only, PR merge routes, privileged commands, credential-related reads/commands, Git `--output` writes and direct `.env`/credential file access except `.env.example`. The `/tmp/opencode` directory is allowed for disposable work; other external paths ask. These are guardrails, not a sandbox.
- `principal`, `tester` and `reviewer` start with a deny-all rule followed only by narrow allows: project `read` and `glob`, the `just-enough` skill, external directory access denied, and bare read-only Git inspection through `pwd`, `ls`, `git status`, `git diff`, `git log`, `git show`, `git rev-parse`, `git merge-base`, `git branch --show-current` and `git ls-files`. They have no arbitrary shell, install, Code Mode (`execute`), web, Git write, external write, question tool or subagent capability; `principal` and `reviewer` have no edit capability at all. `grep` is deliberately not granted to subagents because its permission resource is the search expression, not a path, so it could bypass file-read denies; ask the developer for a targeted search instead.
- `tester` additionally may edit only paths under `tests/*` (the wildcard includes nested fixtures) and run exactly `uv run --no-sync pytest` in the environment prepared by the developer. `uv sync --locked` is what verifies lockfile consistency and provisions or updates the environment, so the developer runs it once the Python project exists and revalidates after relevant dependency or project configuration changes; required future CI verification independently checks lockfile consistency before running tests. `uv run --no-sync` executes in the prepared environment without verifying or updating the lockfile. General `uv`, Python, extra pytest arguments and other shell commands are denied; the developer owns focused test invocations requiring additional arguments and returns the command, exit status and relevant output to the tester. `reviewer` has no test or lint runner; the developer supplies verification evidence for the reviewed SHA.
- Shell commands execute with the host user's authority. Wildcards, file-read denies, command patterns, Git options, `git diff --no-index`, redirection, alternative interpreters, plugins and tests can bypass path assumptions; never treat them as isolation. Keep secrets outside the checkout; run untrusted code in a container, VM, separate user or disposable copy. Never use a bypass to defeat a restriction.
- `ask` is an approval prompt, not a hard block: a client may save an "always" approval or auto-approve when configured. Choose "Allow once" when each publication needs confirmation. Only `developer` publishes, only when the milestone explicitly authorizes it; never force-push, push `main`, enable auto-merge or merge. Human acceptance and merge remain manual. See [AGENTS.md](../AGENTS.md) for the workflow rather than duplicating it here.

## Realistic delegation example

```text
Use the tester role for base <base-sha> and candidate <head-sha> (confirm HEAD and clean tree).
Outcome and acceptance criteria: <observable requirement and what must remain true>.
Source contract and constraints: <relevant contract path or excerpt; note units, time semantics, error behavior and allowed paths>.
Question: derive expected behavior independently, assess whether the implementation meets intent and whether tests would detect plausible incorrect behavior, give one realistic counterexample and choose the lowest useful test level. Report expected versus observed behavior, evidence and gaps; do not prescribe a verdict.
Scope: edit only files under tests/ (nested fixtures allowed), leave edits unstaged, and do not edit production, CI, dependency or harness files, mutate production code, weaken valid assertions or commit. A supported conclusion that existing protection is sufficient is valid.
Verification: run the exact `uv run --no-sync pytest` in the developer-prepared environment, or report that it is unavailable; route focused arguments through developer.
Stopping condition: stop after the smallest discriminating check or when the missing evidence is clearly reported.
```

For review, start a fresh `reviewer` session with the fixed base, exact committed candidate SHA, original scope and constraints, complete diff access, and verification evidence; request blockers separately from suggestions and a `PASS` or `CHANGES REQUESTED` verdict for that SHA.

## Recovery from missing capabilities

- **Permission denied:** identify the exact command, path or tool and why it is outside the role's allowlist. Try an explicitly permitted simpler form or native read/glob tool if it provides the same evidence. Otherwise report the precise limitation to the developer, who runs the operation or supplies an excerpt. Do not retry equivalent bypasses, broaden permissions, disable guards or generalize one denial to all shell/Git access.
- **Skill unavailable:** continue with the backend principles in `AGENTS.md`; do not install skills globally or alter the harness inside a product task.
- **Model, variant, provider or approval unavailable:** stop and report configured versus resolved versus observed values plus the exact blocker. Do not silently substitute a model, provider or reasoning level. If a required approval cannot be obtained, do not assume consent and do not publish.
- **Focused or environment verification unavailable:** the developer revalidates the environment with `uv sync --locked` when needed, runs focused commands requiring additional arguments, and returns the command, exit status and relevant output tied to the candidate SHA; the tester does not replace it with a fake PASS.
- **Publication unavailable:** finish and verify all local work, leave the branch committed, and return the exact blocker plus ready-to-copy PR title and body. Do not claim a PR exists without its URL.

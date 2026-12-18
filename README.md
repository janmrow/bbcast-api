# BBcast API

A small weather API for [BBcast](https://github.com/janmrow/bbcast), serving cached forecasts for Bielsko-Biała, Poland.

**Status: bootstrap only.** The service is planned. This repository currently contains the OpenCode agent harness, project guidance and license; there is no Python application, endpoint, dependency set, lockfile, CI workflow or deployment yet. Do not assume the API runs today.

## Start a fresh agent session

OpenCode loads [AGENTS.md](AGENTS.md) and [opencode.jsonc](opencode.jsonc) from the repository root. With OpenCode and OpenCode Go access configured, run from this checkout:

```sh
opencode
```

A fresh session starts with the `developer` primary agent. Give it one outcome-oriented milestone prompt; it will delegate to the configured roles as described in [AGENTS.md](AGENTS.md). The other project roles (`principal`, `tester`, `reviewer`) are used by `developer`. See [docs/agent-harness.md](docs/agent-harness.md) for validation, permissions and delegation examples.

Prerequisites: OpenCode V2 with authenticated OpenCode Go access. The harness uses only `opencode-go` models; it does not bundle credentials or alter global configuration.

Example next milestone:

> Add the minimal Python/FastAPI application with a local liveness endpoint independent of Open-Meteo, a uv lockfile, Ruff format/lint, one type checker, pytest through HTTP and GitHub Actions running the same deterministic gates. No live weather dependency in required CI.

The planned next step after this bootstrap is PR #2: the minimal application and tooling described above, followed by a first current-plus-hourly weather slice for a fixed Bielsko-Biała point.

## License

[MIT](LICENSE) © 2026 Jan Mrowiec.

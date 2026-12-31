# BBcast API

A small weather API for [BBcast](https://github.com/janmrow/bbcast), serving cached forecasts for Bielsko-Biała, Poland.

The service currently exposes one unversioned liveness route, `GET /health`. It is an installable FastAPI application with a locked `uv` environment and deterministic local/CI checks. Weather endpoints, provider calls, caching, CORS and deployment are not implemented yet; `/v1` is reserved for future product routes.

## What works today

- `GET /health` returns `200`, `Content-Type: application/json`, body `{"status":"ok"}` and `Cache-Control: no-store`.
- `GET /openapi.json` documents the API and `GET /health`; interactive docs are at `/docs` and `/redoc`.
- `bbcast_api.main:create_app` is the zero-argument application factory used by both the server and tests.
- The same format, lint, type-check, test and installed-service smoke gates run locally and in GitHub Actions.

## Prerequisites

- Linux for the installed-service smoke helper; the application and pytest suite are portable.
- [uv](https://docs.astral.sh/uv/) `0.12.15` (the tested and CI-pinned version).
- CPython `3.14.7`, pinned in [.python-version](.python-version); `uv` downloads it automatically.

No credentials, `.env` file, database, external weather provider or network access to Open-Meteo is needed to start or probe the service.

## Setup and run

```sh
git clone https://github.com/janmrow/bbcast-api.git
cd bbcast-api
uv sync --locked
uv run --no-sync uvicorn bbcast_api.main:create_app --factory --host 127.0.0.1 --port 8000
```

`uv sync --locked` verifies that `uv.lock` matches `pyproject.toml` (failing if stale) and installs the runtime and development dependencies into `.venv`. Change dependencies only intentionally with `uv lock`, then commit `uv.lock`.

In another terminal, probe the running server:

```sh
curl -i http://127.0.0.1:8000/health
```

Example response:

```http
HTTP/1.1 200 OK
content-type: application/json
cache-control: no-store

{"status":"ok"}
```

OpenAPI JSON is served at `http://127.0.0.1:8000/openapi.json` and Swagger UI at `http://127.0.0.1:8000/docs`. Stop the server with `Ctrl+C`.

`/health` is an unversioned liveness probe. A `200` proves only that this process can handle an HTTP request; it does not check forecast freshness, upstream availability or readiness to serve weather. It deliberately contains no timestamps, hostnames, revisions or dependency versions.

## Quality gates

Run from a clean checkout after `uv sync --locked`:

```sh
uv sync --locked
uv run --no-sync ruff format --check .
uv run --no-sync ruff check .
uv run --no-sync mypy src tests scripts
uv run --no-sync pytest
uv run --no-sync python scripts/smoke_installed.py
```

[.github/workflows/ci.yml](.github/workflows/ci.yml) runs the same gates on Linux for pull requests to `main` and pushes to `main` with read-only repository permissions.

The installed-service check is intentionally separate from pytest. It creates a temporary environment with `UV_PROJECT_ENVIRONMENT` pointing outside the checkout, runs `uv sync --locked --no-dev --no-editable`, and leaves the developer `.venv` untouched. It starts the installed Uvicorn factory as a child process on loopback using an inherited ephemeral socket, polls the real `GET /health` response with bounded timeouts and a monotonic deadline, and always cleans up the child and temporary files. It uses only the standard library and the installed runtime interpreter.

## QA exercise

Predict the result before trying each regression in a disposable copy:

1. A typo in the Uvicorn factory path (for example `bbcast_api.main:create_ap`).
2. Removing the `Cache-Control: no-store` assignment while `GET /health` still returns `200 {"status":"ok"}`.

Which boundary detects each? The PR records the disposable-copy experiments. The entry-point typo leaves the in-process pytest suite green because those tests call the imported factory directly, but the installed-service smoke check fails promptly during Uvicorn startup and leaves no server behind. The missing cache directive changes the HTTP response, so both the in-process HTTP tests and the installed-service check fail. That is why the two verification boundaries exist.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `uv sync --locked` reports a stale or inconsistent lockfile | `pyproject.toml` changed without updating `uv.lock` | For an intentional dependency change, run `uv lock` and commit `uv.lock`; otherwise restore consistency. |
| `ModuleNotFoundError: No module named 'bbcast_api'` | Environment is not synced or the wrong interpreter is used | Run `uv sync --locked` from the repository root and use the documented `uv run --no-sync ...` commands; no `PYTHONPATH` workaround is needed. |
| `address already in use` when starting Uvicorn | Another process owns port `8000` | Stop that process or pass another port, for example `--port 8001`. The smoke helper avoids collisions with an inherited ephemeral socket. |
| Installed-service smoke check fails | Packaging, entry-point, runtime dependency or startup failure | Read the Uvicorn output printed by the helper and rerun the smoke command; this check requires Linux and `uv` on `PATH`. |

## Agent workflow

OpenCode loads [AGENTS.md](AGENTS.md) and [opencode.jsonc](opencode.jsonc) from the repository root. With OpenCode and OpenCode Go access configured, run from this checkout:

```sh
opencode
```

A fresh session starts with the `developer` primary agent, which delegates to the configured `principal`, `tester` and `reviewer` roles as described in [AGENTS.md](AGENTS.md). See [docs/agent-harness.md](docs/agent-harness.md) for validation, permissions and delegation examples.

The harness uses only `opencode-go` models and does not bundle credentials or alter global configuration. The next product slice is planned to expose one coherent current-plus-hourly weather snapshot for a fixed Bielsko-Biała point.

## License

[MIT](LICENSE) © 2026 Jan Mrowiec.

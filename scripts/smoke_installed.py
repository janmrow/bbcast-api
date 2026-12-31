"""Smoke-check a freshly installed, non-editable BBcast API wheel on Linux."""

import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

STARTUP_TIMEOUT_SECONDS = 10.0
REQUEST_TIMEOUT_SECONDS = 0.5
POLL_INTERVAL_SECONDS = 0.05
STOP_TIMEOUT_SECONDS = 5.0
SYNC_TIMEOUT_SECONDS = 300.0


class SmokeError(RuntimeError):
    """Raised when the installed-service smoke check fails."""


def _clean_environment(venv_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["UV_PROJECT_ENVIRONMENT"] = str(venv_dir)
    for name in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"):
        env.pop(name, None)
    return env


def _sync_fresh_runtime(
    project_root: Path, venv_dir: Path, env: dict[str, str]
) -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SmokeError("uv executable not found on PATH")
    try:
        result = subprocess.run(
            [uv, "sync", "--locked", "--no-dev", "--no-editable"],
            cwd=project_root,
            env=env,
            check=False,
            timeout=SYNC_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise SmokeError(
            f"fresh runtime sync exceeded {SYNC_TIMEOUT_SECONDS:.0f}s"
        ) from exc
    if result.returncode != 0:
        raise SmokeError(
            f"fresh runtime sync failed with exit code {result.returncode}"
        )


def _validate_health_response(
    status: int,
    content_type: str,
    body: bytes,
    cache_control: str,
) -> None:
    if status != 200:
        raise SmokeError(f"GET /health returned HTTP {status}")
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise SmokeError(f"GET /health returned Content-Type {content_type!r}")
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise SmokeError(f"GET /health returned invalid JSON: {exc}") from exc
    if payload != {"status": "ok"}:
        raise SmokeError(f"GET /health returned unexpected JSON: {payload!r}")
    cache_tokens = {
        token.strip().lower() for token in cache_control.split(",") if token.strip()
    }
    if cache_tokens != {"no-store"}:
        raise SmokeError(f"GET /health returned Cache-Control {cache_control!r}")


def _wait_until_healthy(
    proc: subprocess.Popen[bytes],
    port: int,
) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    last_error = "no request completed"
    while True:
        if proc.poll() is not None:
            raise SmokeError(f"uvicorn exited early with status {proc.returncode}")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SmokeError(
                f"GET /health was not ready within {STARTUP_TIMEOUT_SECONDS:.0f}s "
                f"({last_error}; child status {proc.poll()})"
            )
        request_timeout = min(REQUEST_TIMEOUT_SECONDS, remaining)
        connection = http.client.HTTPConnection(
            "127.0.0.1", port, timeout=request_timeout
        )
        try:
            connection.request("GET", "/health")
            response = connection.getresponse()
            body = response.read()
            status = response.status
            content_type = response.getheader("Content-Type", "")
            cache_control = response.getheader("Cache-Control", "")
        except (OSError, http.client.HTTPException) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(
                min(POLL_INTERVAL_SECONDS, max(0.0, deadline - time.monotonic()))
            )
            continue
        finally:
            connection.close()
        _validate_health_response(status, content_type, body, cache_control)
        if proc.poll() is not None:
            raise SmokeError(
                f"uvicorn exited unexpectedly with status {proc.returncode}"
            )
        return


def _stop_process(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=STOP_TIMEOUT_SECONDS)


def _run_server_check(project_root: Path, workdir: Path, log_path: Path) -> None:
    venv_dir = (workdir / "venv").resolve()
    run_dir = workdir / "run"
    run_dir.mkdir()
    env = _clean_environment(venv_dir)
    _sync_fresh_runtime(project_root, venv_dir, env)

    python = venv_dir / "bin" / "python"
    if not python.is_file():
        raise SmokeError(f"installed runtime interpreter not found: {python}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    log_file = log_path.open("wb")
    proc: subprocess.Popen[bytes] | None = None
    try:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        address = sock.getsockname()
        if not isinstance(address, tuple):
            raise SmokeError(f"unexpected socket address: {address!r}")
        port = int(address[1])
        proc = subprocess.Popen(
            [
                str(python),
                "-I",
                "-u",
                "-m",
                "uvicorn",
                "bbcast_api.main:create_app",
                "--factory",
                "--workers",
                "1",
                "--fd",
                str(sock.fileno()),
            ],
            cwd=run_dir,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            pass_fds=(sock.fileno(),),
        )
        sock.close()
        _wait_until_healthy(proc, port)
    finally:
        sock.close()
        if proc is not None:
            _stop_process(proc)
        log_file.close()


def main() -> int:
    if sys.platform != "linux":
        print("installed-service smoke check requires Linux", file=sys.stderr)
        return 1
    project_root = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix="bbcast-smoke-") as tmp:
        workdir = Path(tmp).resolve()
        log_path = workdir / "uvicorn.log"
        try:
            _run_server_check(project_root, workdir, log_path)
        except SmokeError as exc:
            print(f"installed-service smoke check failed: {exc}", file=sys.stderr)
            if log_path.exists():
                logs = log_path.read_text(encoding="utf-8", errors="replace")
                if logs.strip():
                    print("--- uvicorn output ---", file=sys.stderr)
                    print(logs[-4000:], file=sys.stderr)
            return 1
    print("installed-service smoke check passed: GET /health returned 200 JSON")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

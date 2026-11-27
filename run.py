from __future__ import annotations

import os
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from zappy.common.config import SERVICE_PORTS


ROOT = Path(__file__).resolve().parent
SERVICES = ("catalog", "cart", "identity", "orders", "checkout")


def _wait_until_ready(process: subprocess.Popen, service: str, timeout: float = 20) -> None:
    url = f"http://127.0.0.1:{SERVICE_PORTS[service]}/health"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"The {service} service exited during startup (code {process.returncode}).")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.2)
    raise RuntimeError(f"The {service} service did not become ready at {url}.")


def main() -> int:
    environment = os.environ.copy()
    environment.setdefault("ZAPPY_SECRET", secrets.token_urlsafe(48))
    environment.setdefault("ZAPPY_INTERNAL_SECRET", secrets.token_urlsafe(48))
    children: list[tuple[str, subprocess.Popen]] = []

    try:
        for service in SERVICES:
            process = subprocess.Popen(
                [sys.executable, "-m", f"zappy.services.{service}"],
                cwd=ROOT,
                env=environment,
            )
            children.append((service, process))
            _wait_until_ready(process, service)
        gateway = subprocess.Popen(
            [sys.executable, "-m", "zappy.gateway"],
            cwd=ROOT,
            env=environment,
        )
        children.append(("gateway", gateway))
        _wait_until_ready(gateway, "gateway")
        print(
            f"Zappy is ready at http://127.0.0.1:{SERVICE_PORTS['gateway']} "
            f"with {len(SERVICES)} independent services.",
            flush=True,
        )
        while True:
            for name, process in children:
                return_code = process.poll()
                if return_code is not None:
                    raise RuntimeError(f"The {name} service stopped unexpectedly (code {return_code}).")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping Zappy services.", flush=True)
    except Exception as exc:
        print(f"Zappy startup/runtime error: {exc}", file=sys.stderr, flush=True)
        return_code = 1
    else:
        return_code = 0
    finally:
        for _, process in reversed(children):
            if process.poll() is None:
                process.terminate()
        for _, process in reversed(children):
            if process.poll() is None:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    return return_code


if __name__ == "__main__":
    raise SystemExit(main())

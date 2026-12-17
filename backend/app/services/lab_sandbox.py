"""Isolated Cyber Lab container sandbox runner with strict resource & network controls."""

from __future__ import annotations

import shutil
import subprocess

from app.core.config import settings


def get_sandbox_capabilities() -> dict:
    docker_path = shutil.which("docker")
    daemon_running = False
    if docker_path and settings.lab_enable_container_sandbox:
        try:
            probe = subprocess.run(
                [docker_path, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            daemon_running = probe.returncode == 0
        except Exception:  # noqa: BLE001
            daemon_running = False

    return {
        "browser_mode_available": True,
        "container_sandbox_enabled": bool(settings.lab_enable_container_sandbox),
        "docker_cli_found": bool(docker_path),
        "container_runtime_ready": daemon_running,
        "sandbox_image": settings.lab_sandbox_image,
        "hardening": {
            "network": "none",
            "read_only_root_fs": True,
            "cap_drop": ["ALL"],
            "no_new_privileges": True,
            "memory_limit": "128m",
            "cpu_limit": "0.5",
            "pids_limit": 32,
            "timeout_seconds": settings.lab_sandbox_timeout_seconds,
        },
        "note": (
            "Container sandbox ready for ephemeral read-only isolated lab tasks."
            if daemon_running
            else "Docker daemon is not active or LAB_ENABLE_CONTAINER_SANDBOX is disabled; Cyber Lab runs safely in isolated browser simulation mode."
        ),
    }


def run_isolated_check(exercise_key: str) -> dict:
    """Execute a safe fixed diagnostic inside a hardened disposable container if enabled."""
    caps = get_sandbox_capabilities()
    if not caps["container_runtime_ready"]:
        return {
            "executed_in": "browser_isolation_fallback",
            "container_runtime_ready": False,
            "status": "sandbox_unavailable",
            "message": caps["note"],
            "stdout": "",
        }

    container_name = f"vsuraksha-lab-{abs(hash(exercise_key)) % 100000}"
    cmd = [
        "docker",
        "run",
        "--rm",
        "--name",
        container_name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=128m",
        "--cpus=0.5",
        "--pids-limit=32",
        settings.lab_sandbox_image,
        "sh",
        "-c",
        "echo SYNTHETIC_SANDBOX_ISOLATED_OK; id -u",
    ]
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=settings.lab_sandbox_timeout_seconds,
        )
        return {
            "executed_in": "isolated_container",
            "container_runtime_ready": True,
            "status": "completed" if res.returncode == 0 else "failed",
            "exit_code": res.returncode,
            "stdout": (res.stdout or "")[:1000],
            "stderr": (res.stderr or "")[:500],
        }
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, timeout=3)
        return {
            "executed_in": "isolated_container",
            "container_runtime_ready": True,
            "status": "timed_out_and_cleaned",
            "stdout": "",
        }

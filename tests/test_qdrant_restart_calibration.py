"""Exercise the calibration wrapper without a live Qdrant or Docker service."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/qdrant_restart_calibration.sh"
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="Bash is required")
OLD_START = "2026-01-01T00:00:00Z\n"
NEW_START = "2026-01-02T00:00:00Z\n"


@pytest.mark.parametrize(
    ("health_status", "repair_status", "expected_status"),
    [(0, None, 0), (1, None, 1), (2, None, 2), (7, None, 7), (7, 0, 0), (7, 9, 9)],
)
def test_calibration_exit_and_logged_health_status(
    tmp_path: Path, health_status: int, repair_status: int | None, expected_status: int
):
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/sh\nprintf "%s\\n" "$TEST_CONTAINER_START"\n', encoding="utf-8")
    docker.chmod(0o700)
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    marker = state_dir / "fixture.started_at"
    marker.write_text(OLD_START, encoding="utf-8")
    log_dir = tmp_path / "logs"
    env = {
        "PATH": str(tmp_path) + os.pathsep + os.environ.get("PATH", os.defpath),
        "HOME": str(tmp_path),
        "TMPDIR": str(tmp_path),
        "TEST_CONTAINER_START": NEW_START.strip(),
        "QDRANT_CONTAINER": "fixture",
        "QDRANT_STATE_DIR": str(state_dir),
        "HERMES_LOG_DIR": str(log_dir),
        "QDRANT_HEALTHCHECK_CMD": f"printf 'test health result\\n'; exit {health_status}",
    }
    if repair_status is not None:
        env["QDRANT_REPAIR_CMD"] = f"printf 'test repair ran\\n'; exit {repair_status}"

    assert BASH is not None
    result = subprocess.run(
        [BASH, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=10
    )
    log = (log_dir / "qdrant_restart_calibration.log").read_text(encoding="utf-8")
    assert result.stderr == ""
    if health_status == 0:
        assert result.stdout == ""
        assert marker.read_text(encoding="utf-8") == NEW_START
        assert "calibration ok" in log
    else:
        assert "test health result\n" in result.stdout
        assert ("test repair ran\n" in result.stdout) == (repair_status is not None)
        assert marker.read_text(encoding="utf-8") == OLD_START
    assert result.returncode == expected_status
    if health_status:
        assert f"status={health_status}\n" in log

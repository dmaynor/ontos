"""The FALLSCRIPT experiment runner must actually run and score (INV-062:
a harness that cannot reach its corpus says so loudly, never passes
silently). These tests execute the runner end to end and check its
control cell and headline invariants."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "fallscript_experiment.py")],
        capture_output=True, text=True, cwd=ROOT,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_experiment_control_and_invariants():
    summary = _run()
    assert summary["no_loss_control_ok"] is True
    assert summary["all"]["cells"] == 57  # 19 evidence points x 3 loss kinds
    # Neither representation may serve an unsupported conclusion.
    assert summary["all"]["a_unsupported"] == 0
    assert summary["all"]["b_unsupported"] == 0


def test_experiment_reports_all_three_loss_kinds_separately():
    summary = _run()
    for kind in ("missing", "invalidated", "contradictory"):
        assert summary[kind]["cells"] == 19, kind

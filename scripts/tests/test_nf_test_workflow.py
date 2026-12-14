"""The core nf-test workflow must fail when Selenium (pytest) fails.

Runs the real "Install and run pytest" step script under GitHub's default
shell (`bash -e`) with stub python/pip/pytest/testkit, and checks that the
test failures take precedence, render failures remain visible, and neither
can be ignored by the job.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = [ROOT / ".github/workflows/nf-test.yml"]
STEP = "Install and run pytest"

STUB_PYTHON = """#!/usr/bin/env bash
# Make an activate script that puts the stubs first on PATH
if [[ "$1 $2" == "-m venv" ]]; then
  mkdir -p "$3/bin"; echo 'export PATH="$STUB_BIN:$PATH"' > "$3/bin/activate"
fi
"""
STUB_PYTEST = '#!/usr/bin/env bash\nexit "${FAKE_PYTEST_STATUS:-0}"\n'
STUB_TESTKIT = """#!/usr/bin/env bash
if [[ "${FAKE_RENDER_STATUS:-0}" == 0 ]]; then
  echo '<html>' > review.html
  echo 'Sample,Field,Type,Expected,Observed' > review.csv
fi
echo '## Selenium report tests' > selenium-summary.md
echo 'Recorded report-test counts' >> selenium-summary.md
exit "${FAKE_RENDER_STATUS:-0}"
"""


def job(path):
    return yaml.safe_load(path.read_text())["jobs"]["nf-test"]


def step(path):
    return next(s for s in job(path)["steps"] if s.get("name") == STEP)


class SeleniumGateTests(unittest.TestCase):
    def run_step(self, path, pytest_status=0, render_status=0, reports=True):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            stubs, work = temp / "stubs", temp / "work"
            (work / "test/selenium").mkdir(parents=True)
            stubs.mkdir()
            for name, body in [
                ("python", STUB_PYTHON),
                ("pip", "#!/usr/bin/env bash\n"),
                ("pytest", STUB_PYTEST),
            ]:
                (stubs / name).write_text(body)
                (stubs / name).chmod(0o755)
            (work / "test/selenium/testkit.py").write_text(STUB_TESTKIT)
            (work / "test/selenium/testkit.py").chmod(0o755)
            reports_dir = temp / "test_dir/output/reports"
            reports_dir.mkdir(parents=True)
            if reports:
                (reports_dir / "report_A.html").write_text("<html>")
            (temp / "runner/nf-test").mkdir(parents=True)
            summary = temp / "summary.md"
            summary.write_text("Core summary sentinel\n")
            (work / "test/selenium/selenium-summary.md").write_text(
                "STALE SUMMARY"
            )
            (work / "test/selenium/test-report.json").write_text("STALE JSON")
            env = dict(
                os.environ,
                GITHUB_STEP_SUMMARY=str(summary),
                PATH=f'{stubs}:{os.environ["PATH"]}',
                STUB_BIN=str(stubs),
                TEST_DIR=str(temp / "test_dir"),
                RUNNER_TEMP=str(temp / "runner"),
                FAKE_PYTEST_STATUS=str(pytest_status),
                FAKE_RENDER_STATUS=str(render_status),
            )
            # GitHub runs `run:` scripts with no `shell:` as `bash -e {0}`
            script = temp / "step.sh"
            script.write_text(step(path)["run"])
            result = subprocess.run(
                ["bash", "-e", str(script)],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
            )
            text = summary.read_text()
            self.assertTrue(text.startswith("Core summary sentinel\n"))
            self.assertEqual(text.count("## Selenium report tests"), 1)
            self.assertNotIn("STALE", text)
            self.assertFalse(
                (work / "test/selenium/test-report.json").exists()
            )
            retained = (
                temp / "runner/nf-test/selenium-summary.md"
            ).read_text()
            self.assertIn(retained, text)
            if render_status or not reports:
                self.assertIn("unavailable or incomplete", text)
            else:
                self.assertIn("Recorded report-test counts", text)
            return result.returncode

    def test_step_returns_pytest_status(self):
        for path in WORKFLOWS:
            with self.subTest(workflow=path.name):
                self.assertEqual(self.run_step(path, pytest_status=0), 0)
                self.assertEqual(self.run_step(path, pytest_status=1), 1)
                # A failed review render must not hide a pytest failure
                self.assertEqual(
                    self.run_step(path, pytest_status=1, render_status=2), 1
                )
                self.assertEqual(
                    self.run_step(path, pytest_status=0, render_status=2), 2
                )
                self.assertNotEqual(self.run_step(path, reports=False), 0)

    def test_failure_is_not_ignored_by_the_job(self):
        for path in WORKFLOWS:
            with self.subTest(workflow=path.name):
                self.assertEqual(step(path)["if"], "always()")
                self.assertNotIn("continue-on-error", step(path))
                self.assertNotIn("continue-on-error", job(path))

    def test_review_csv_is_retained_and_uploaded(self):
        """CSV follows HTML retention and is uploaded even after a failed
        test."""
        for path in WORKFLOWS:
            self.assertIn(
                "cp review.html review.csv $RUNNER_TEMP/nf-test/",
                step(path)["run"],
            )
            upload = next(
                item
                for item in job(path)["steps"]
                if item.get("name") == "Upload review.csv"
            )
            self.assertEqual(upload["if"], "always()")
            self.assertEqual(
                upload["with"]["path"],
                "${{ github.workspace }}/test/selenium/review.csv",
            )
            self.assertFalse(upload["with"]["archive"])


if __name__ == "__main__":
    unittest.main()

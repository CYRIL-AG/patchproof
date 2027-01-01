"""Demo: the same fix works on v2.0 but breaks v1.8, although it applies to both."""
import subprocess
import tempfile
from pathlib import Path

from patchproof.core import check_patch
from patchproof.report import verdict, write_reports

CLIENT = """from settings import load_settings


def connection_timeout():
    \"\"\"Return the server connection timeout in seconds.\"\"\"
    timeout = load_settings()["timeout"]
    return timeout
"""

TEST = """import unittest

from client import connection_timeout


class TimeoutTest(unittest.TestCase):
    def test_timeout_is_30_seconds(self):
        self.assertEqual(connection_timeout(), 30)
"""


def settings(timeout):
    return f'def load_settings():\n    return {{"timeout": {timeout}}}\n'


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True,
                          capture_output=True, text=True).stdout


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def commit(repo, tag):
    git(repo, "add", ".")
    git(repo, "commit", "--quiet", "-m", tag)
    git(repo, "tag", tag)


def build_project(folder):
    """Create a small network client with two releases and one fix."""
    repo = folder / "client"
    repo.mkdir()
    git(repo, "init", "--quiet")
    git(repo, "config", "user.name", "Demo")
    git(repo, "config", "user.email", "demo@example.com")

    # v1.8 stores the timeout in seconds, so it is already correct.
    write(repo / "settings.py", settings(30))
    write(repo / "client.py", CLIENT)
    write(repo / "test_client.py", TEST)
    commit(repo, "v1.8")

    # v2.0 stores milliseconds, but forgot to convert them to seconds.
    write(repo / "settings.py", settings(30000))
    commit(repo, "v2.0")

    # The fix for v2.0: convert milliseconds to seconds.
    write(repo / "client.py",
          CLIENT.replace("return timeout", "return timeout / 1000"))
    patch = folder / "fix.patch"
    write(patch, git(repo, "diff"))
    git(repo, "checkout", "--quiet", "--", "client.py")

    config = folder / "patchproof.toml"
    write(config, 'command = ["python", "-m", "unittest", "-q"]\n')
    return repo, patch, config


def run_demo(report_dir):
    with tempfile.TemporaryDirectory() as tmp:
        repo, patch, config = build_project(Path(tmp))
        results = {}
        for ref in ("v2.0", "v1.8"):
            results[ref] = check_patch(repo, ref, patch, config)
            write_reports(results[ref], Path(report_dir) / ref)
    return results


if __name__ == "__main__":
    for ref, result in run_demo("reports").items():
        print(f"{ref}: {verdict(result)}")
    print("Reports saved in the 'reports' folder.")

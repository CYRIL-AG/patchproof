"""Check whether a patch applies to a given branch, tag or commit."""
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path


class PatchProofError(Exception):
    """The check could not be run (bad repository, ref or patch file)."""


@dataclass
class Result:
    ref: str
    commit: str
    files: list
    applies: bool
    detail: str
    tests_passed: bool | None = None  # None means the tests were not run
    test_output: str = ""
    baseline_passed: bool | None = None  # tests before the patch
    baseline_output: str = ""


def git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace"
    )


def git_ok(cwd, *args):
    proc = git(cwd, *args)
    if proc.returncode != 0:
        raise PatchProofError(proc.stderr.strip() or f"git {args[0]} failed")
    return proc.stdout


def changed_files(cwd, patch):
    # --numstat -z prints "added<TAB>deleted<TAB>path<NUL>" for each file
    out = git_ok(cwd, "apply", "--numstat", "-z", str(patch))
    return [record.split("\t", 2)[2] for record in out.split("\0") if record]


def load_config(path):
    """Read the test command and timeout from a TOML file."""
    try:
        with open(path, "rb") as handle:
            config = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise PatchProofError(f"cannot read config: {error}")

    command = config.get("command")
    if not (isinstance(command, list) and command
            and all(isinstance(part, str) for part in command)):
        raise PatchProofError('config needs: command = ["program", "argument"]')
    timeout = config.get("timeout", 300)
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise PatchProofError("timeout must be a positive number of seconds")
    return command, timeout


def run_tests(cwd, command, timeout):
    """Run the test command and return (passed, output)."""
    if command[0] == "python":
        command = [sys.executable, *command[1:]]  # same Python as PatchProof
    try:
        proc = subprocess.run(
            command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, f"tests timed out after {timeout} seconds"
    except OSError as error:
        raise PatchProofError(f"cannot run test command: {error}")
    return proc.returncode == 0, proc.stdout


def check_patch(repo, ref, patch, config=None):
    repo = Path(repo).resolve()
    patch = Path(patch).resolve()
    if not repo.is_dir():
        raise PatchProofError(f"repository not found: {repo}")
    if not patch.is_file():
        raise PatchProofError(f"patch file not found: {patch}")

    tests = load_config(config) if config else None

    # Resolve the ref to an exact commit, so the report is reproducible.
    commit = git_ok(repo, "rev-parse", "--verify", f"{ref}^{{commit}}").strip()

    with tempfile.TemporaryDirectory(prefix="patchproof-") as tmp:
        work = Path(tmp) / "work"
        # --no-local copies objects instead of hardlinking to the original.
        git_ok(tmp, "clone", "--quiet", "--no-local", "--no-checkout",
               str(repo), str(work))
        git_ok(work, "checkout", "--quiet", "--detach", commit)

        files = changed_files(work, patch)
        proc = git(work, "apply", "--check", str(patch))
        result = Result(ref, commit, files, proc.returncode == 0,
                        proc.stderr.strip())

        if result.applies and tests:
            result.baseline_passed, result.baseline_output = run_tests(work, *tests)
            # Remove anything the first run changed, in the temporary copy only.
            git_ok(work, "reset", "--quiet", "--hard")
            git_ok(work, "clean", "-fdxq")
            git_ok(work, "apply", str(patch))
            result.tests_passed, result.test_output = run_tests(work, *tests)

    return result

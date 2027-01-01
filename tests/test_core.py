import subprocess

import pytest

from patchproof.core import PatchProofError, check_patch


def run(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout


@pytest.fixture
def project(tmp_path):
    """A repo tagged v1.8, plus a patch that changes one line."""
    repo = tmp_path / "repo"
    repo.mkdir()
    run(repo, "init", "--quiet")
    run(repo, "config", "user.email", "test@example.com")
    run(repo, "config", "user.name", "Test")
    source = repo / "calc.py"
    source.write_text("def add(a, b):\n    return a - b\n")
    run(repo, "add", "calc.py")
    run(repo, "commit", "--quiet", "-m", "initial")
    run(repo, "tag", "v1.8")

    source.write_text("def add(a, b):\n    return a + b\n")
    patch = tmp_path / "fix.patch"
    patch.write_text(run(repo, "diff"))
    run(repo, "checkout", "--quiet", "--", "calc.py")
    return repo, patch


def test_patch_applies(project):
    repo, patch = project
    result = check_patch(repo, "v1.8", patch)
    assert result.applies
    assert result.files == ["calc.py"]


def test_patch_conflicts_with_changed_code(project):
    repo, patch = project
    (repo / "calc.py").write_text("def add(x, y):\n    return x * y\n")
    run(repo, "commit", "--quiet", "-am", "diverge")
    result = check_patch(repo, "HEAD", patch)
    assert not result.applies
    assert "calc.py" in result.detail


def test_original_repository_is_not_modified(project):
    repo, patch = project
    (repo / "calc.py").write_text("uncommitted work\n")
    before = run(repo, "status", "--porcelain"), run(repo, "show-ref")
    check_patch(repo, "v1.8", patch)
    assert (repo / "calc.py").read_text() == "uncommitted work\n"
    assert (run(repo, "status", "--porcelain"), run(repo, "show-ref")) == before


def test_unknown_ref_is_an_error(project):
    repo, patch = project
    with pytest.raises(PatchProofError):
        check_patch(repo, "v9.9", patch)


def test_invalid_patch_is_an_error(project, tmp_path):
    repo, _ = project
    bad = tmp_path / "bad.patch"
    bad.write_text("this is not a patch\n")
    with pytest.raises(PatchProofError):
        check_patch(repo, "v1.8", bad)

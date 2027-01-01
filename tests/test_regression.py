import pytest

from patchproof.core import PatchProofError, check_patch
from test_core import project, run  # reuse the practice repository


def write_config(tmp_path, expected):
    """A tiny regression test: add(5, 3) must equal `expected`."""
    config = tmp_path / "patchproof.toml"
    config.write_text(
        'command = ["python", "-c", '
        f'"from calc import add; assert add(5, 3) == {expected}"]\n'
    )
    return config


def test_patch_applies_and_tests_pass(project, tmp_path):
    repo, patch = project
    result = check_patch(repo, "v1.8", patch, write_config(tmp_path, 8))
    assert result.applies
    assert result.tests_passed is True


def test_patch_applies_but_tests_fail(project, tmp_path):
    repo, patch = project
    result = check_patch(repo, "v1.8", patch, write_config(tmp_path, 99))
    assert result.applies
    assert result.tests_passed is False
    assert "AssertionError" in result.test_output
    assert "a - b" in (repo / "calc.py").read_text()  # original untouched


def test_bad_config_is_an_error(project, tmp_path):
    repo, patch = project
    config = tmp_path / "bad.toml"
    config.write_text('command = "pytest"\n')
    with pytest.raises(PatchProofError):
        check_patch(repo, "v1.8", patch, config)

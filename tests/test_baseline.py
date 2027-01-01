from patchproof.core import check_patch
from patchproof.report import verdict
from test_core import project  # reuse the practice repository
from test_regression import write_config


def test_patch_that_fixes_a_failing_test(project, tmp_path):
    repo, patch = project
    result = check_patch(repo, "v1.8", patch, write_config(tmp_path, 8))
    assert result.baseline_passed is False
    assert result.tests_passed is True
    assert "Likely fixed" in verdict(result)


def test_failure_before_and_after_is_not_blamed_on_patch(project, tmp_path):
    repo, patch = project
    result = check_patch(repo, "v1.8", patch, write_config(tmp_path, 99))
    assert result.baseline_passed is False
    assert result.tests_passed is False
    assert "Cannot judge" in verdict(result)

import json

from patchproof.core import Result
from patchproof.report import write_reports


def test_reports_show_a_failed_test(tmp_path):
    result = Result("v1.8", "abc123", ["calc.py"], True, "",
                    tests_passed=False, test_output="AssertionError")
    write_reports(result, tmp_path / "out")

    data = json.loads((tmp_path / "out" / "report.json").read_text())
    assert data["applies"] is True
    assert data["tests_passed"] is False

    text = (tmp_path / "out" / "report.md").read_text()
    assert "Regression tests: FAIL" in text
    assert "    AssertionError" in text


def test_report_says_when_tests_were_not_run(tmp_path):
    result = Result("v1.8", "abc123", ["calc.py"], True, "")
    write_reports(result, tmp_path)
    assert "Regression tests: NOT RUN" in (tmp_path / "report.md").read_text()

from demo import run_demo


def test_fix_works_on_new_version_but_breaks_old_one(tmp_path):
    results = run_demo(tmp_path)
    assert results["v2.0"].applies and results["v2.0"].tests_passed
    assert results["v1.8"].applies and results["v1.8"].tests_passed is False

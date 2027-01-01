"""Save a result as report.json and report.md."""
import json
from dataclasses import asdict
from pathlib import Path


def verdict(result):
    if not result.applies:
        return "Patch does not apply."
    if result.tests_passed is None:
        return "Patch applies. Tests were not run."
    if result.tests_passed:
        if result.baseline_passed is False:
            return "Tests failed before the patch and pass after it. Likely fixed."
        return "Patch applies and the tests passed."
    if result.baseline_passed is False:
        return "Tests failed before and after the patch. Cannot judge the patch."
    return "Tests passed before the patch and fail after it. Likely broken by the patch."


def to_markdown(result):
    status = {True: "PASS", False: "FAIL", None: "NOT RUN"}
    lines = [
        "# PatchProof report",
        "",
        f"**Verdict:** {verdict(result)}",
        "",
        f"- Target: `{result.ref}` (`{result.commit}`)",
        f"- Patch applicability: {'PASS' if result.applies else 'FAIL'}",
        f"- Tests before patch: {status[result.baseline_passed]}",
        f"- Regression tests: {status[result.tests_passed]}",
        "",
        "## Files changed by the patch",
        "",
        *[f"- `{name}`" for name in result.files],
    ]
    for title, text in (("Git message", result.detail),
                        ("Output before patch (last part)",
                         result.baseline_output[-4000:]),
                        ("Test output (last part)", result.test_output[-4000:])):
        if text.strip():
            # Indented by four spaces, so Markdown shows it as plain code.
            lines += ["", f"## {title}", ""]
            lines += [f"    {line}" for line in text.splitlines()]
    return "\n".join(lines) + "\n"


def write_reports(result, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = {"verdict": verdict(result), **asdict(result)}
    (folder / "report.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (folder / "report.md").write_text(to_markdown(result), encoding="utf-8")

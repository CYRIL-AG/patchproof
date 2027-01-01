# PatchProof

Check whether a fix can be backported to an older branch, without touching your repository.

## Status

- [x] Stage 1: patch applicability check in a temporary clone
- [x] Stage 2: run regression tests on the patched code
- [x] Stage 3: JSON and Markdown reports
- [x] Stage 4: demo where a patch applies but a test fails

## Demo

    python demo.py

One fix applies to both v2.0 and v1.8, but the tests fail on v1.8.
Then open `reports/v1.8/report.md`.

## Usage

    python -m patchproof --repo ./my-project --ref v1.8 --patch fix.patch

To run tests on the patched copy, add `--config patchproof.toml`:

    command = ["python", "-m", "pytest", "-q"]
    timeout = 300

To save `report.json` and `report.md`, add `--report-dir reports`.

Tests run twice in the temporary copy, before and after the patch, to show whether
the patch changed the outcome.

Exit code: `0` success, `1` patch does not apply or tests fail, `2` the check could not run.
The test command runs code from the target repository, so use only code you trust.

Needs Git and Python 3.11+. Run tests with `pytest` (`pip install pytest`).

## Limitations

A temporary clone protects the original repository from the patch. It is not a
security sandbox. A patch that applies cleanly is not necessarily correct.

## Related work

Backporting tools such as Backport CLI and Git Backporting already exist.
PatchProof is a small, educational tool focused on producing validation evidence.

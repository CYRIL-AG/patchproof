"""Command line entry point: python -m patchproof."""
import argparse
import sys

from .core import PatchProofError, check_patch
from .report import verdict, write_reports


def main(argv=None):
    parser = argparse.ArgumentParser(prog="patchproof")
    parser.add_argument("--repo", required=True, help="path to a local Git repository")
    parser.add_argument("--ref", required=True, help="target branch, tag or commit")
    parser.add_argument("--patch", required=True, help="patch file to validate")
    parser.add_argument("--config", help="TOML file with the test command")
    parser.add_argument("--report-dir", help="folder for report.json and report.md")
    args = parser.parse_args(argv)

    try:
        result = check_patch(args.repo, args.ref, args.patch, args.config)
    except PatchProofError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    print(f"Target: {result.ref} ({result.commit[:10]})")
    print("Files changed by patch:")
    for name in result.files:
        print(f"  {name}")
    print(f"Patch applicability: {'PASS' if result.applies else 'FAIL'}")
    if result.detail:
        print(result.detail)
    if args.config:
        status = {True: "PASS", False: "FAIL", None: "NOT RUN"}
        print(f"Tests before patch: {status[result.baseline_passed]}")
        print(f"Regression tests: {status[result.tests_passed]}")
        print(f"Verdict: {verdict(result)}")
        if result.tests_passed is False:
            print(result.test_output[-4000:])

    if args.report_dir:
        try:
            write_reports(result, args.report_dir)
        except OSError as error:
            print(f"ERROR: cannot write report: {error}", file=sys.stderr)
            return 2
        print(f"Reports saved in: {args.report_dir}")

    return 0 if result.applies and result.tests_passed is not False else 1


if __name__ == "__main__":
    sys.exit(main())

"""Run our simple test files without pytest so CI can run in bare environments.
This loader will execute any function whose name starts with test_ in the given test file.
"""
import runpy
import types
import sys
import traceback


def run_tests_in_file(path):
    module_globals = runpy.run_path(path)
    failures = []
    for name, obj in list(module_globals.items()):
        if name.startswith("test_") and callable(obj):
            try:
                obj()
            except AssertionError as e:
                failures.append((name, traceback.format_exc()))
            except Exception as e:
                failures.append((name, traceback.format_exc()))
    return failures


def main():
    files = ["tests/test_backup_checks.py", "tests/test_fixed_checks.py"]
    overall_failures = {}
    for f in files:
        print(f"Running {f}...")
        fs = run_tests_in_file(f)
        if fs:
            overall_failures[f] = fs
            print(f"{len(fs)} failure(s) in {f}")
        else:
            print(f"{f} passed")

    if overall_failures:
        print("One or more tests failed")
        for f, fs in overall_failures.items():
            print(f"Failures in {f}:")
            for name, tb in fs:
                print(f" - {name}:\n{tb}")
        return 1
    print("All local tests passed")
    return 0


if __name__ == '__main__':
    sys.exit(main())

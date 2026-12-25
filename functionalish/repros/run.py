#!/usr/bin/env python3
"""Verify compiler blockers and the concrete service alternative in isolated packages."""

import json
import os
from pathlib import Path
import subprocess
import tempfile


CASES = {
    "stored_closure": [("check", 1, "[check] unsupported closure: a closure is second-class:")],
    "task_trait": [("check", 1, "trait method `apply` cannot declare `needs`")],
    "borrowed_source": [
        ("check", 0, "ok: check"),
        ("test", 2, "invalid_bir (rule 44)"),
    ],
    "generic_service": [("check", 1, "expected `{`, found `<`")],
    "map_key": [("check", 1, "cannot move out of read parameter `s`")],
    "service_iteration": [
        ("check", 0, "ok: check"),
        ("test", 0, "executed=3 passed=3 failed=0 skipped=0 refused=0"),
    ],
}


def run():
    fixtures = Path(__file__).resolve().parent
    env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
    version = subprocess.run(["blood", "--version"], check=True, text=True, capture_output=True)
    print(version.stdout.strip())
    for case, steps in CASES.items():
        with tempfile.TemporaryDirectory(prefix="functionalish-repro-") as directory:
            root = Path(directory)
            (root / "src").mkdir()
            caps = ".Scheduler, .Fs" if case == "service_iteration" else ".Scheduler"
            manifest = 'Package { name: "repro", caps: [' + caps + '] }\n'
            (root / "package.blood").write_text(manifest)
            (root / "src/repro.blood").write_bytes((fixtures / (case + ".blood.txt")).read_bytes())
            for verb, expected_exit, expected_output in steps:
                command = ["blood", "--color", "never", verb]
                if verb == "test":
                    command.extend(["--engine", "native"])
                result = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True)
                output = result.stdout + result.stderr
                print(json.dumps({"case": case, "command": command, "exit": result.returncode, "output": output}, ensure_ascii=True))
                if result.returncode != expected_exit or expected_output not in output:
                    raise SystemExit("Reproduction changed: " + case)
    print("Verified 5 compiler blockers and 3 concrete service-iteration tests")


if __name__ == "__main__":
    run()

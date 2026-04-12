import json
import subprocess
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TARGET_FILE = PROJECT_ROOT / "hashing.py"

MUTATIONS = [
    {
        "id": "MUT001",
        "description": "Change outer hash algorithm from sha512 to sha256",
        "old": "return sha512(",
        "new": "return sha256(",
    },
    {
        "id": "MUT002",
        "description": "Change username middle slice",
        "old": "username_digest[20:41]",
        "new": "username_digest[:21]",
    },
    {
        "id": "MUT003",
        "description": "Change password leading slice",
        "old": "password[:len_password]",
        "new": "password[len_password:]",
    },
    {
        "id": "MUT004",
        "description": "Change credential encoding",
        "old": '.encode("utf-16")',
        "new": '.encode("utf-8")',
    },
    {
        "id": "MUT005",
        "description": "Drop final username prefix contribution",
        "old": "+ username_digest[:20]",
        "new": "+ \"\"",
    },
]


def run_mutation_tests() -> dict:
    original_source = TARGET_FILE.read_text(encoding="utf-8")
    results = []

    started = time.time()

    try:
        for mutation in MUTATIONS:
            mutated_source = original_source.replace(
                mutation["old"], mutation["new"], 1
            )

            if mutated_source == original_source:
                results.append(
                    {
                        "id": mutation["id"],
                        "description": mutation["description"],
                        "status": "invalid",
                        "returncode": None,
                        "stdout": "",
                        "stderr": "Mutation pattern not found.",
                    }
                )
                continue

            TARGET_FILE.write_text(mutated_source, encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "-m",
                    "mutation",
                    "tests/test_mutation_hashing.py",
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
            )

            if proc.returncode == 0:
                status = "survived"
            elif proc.returncode == 1:
                status = "killed"
            else:
                status = "error"

            results.append(
                {
                    "id": mutation["id"],
                    "description": mutation["description"],
                    "status": status,
                    "returncode": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                }
            )
    finally:
        TARGET_FILE.write_text(original_source, encoding="utf-8")

    elapsed = round(time.time() - started, 3)

    totals = {
        "killed": sum(1 for r in results if r["status"] == "killed"),
        "survived": sum(1 for r in results if r["status"] == "survived"),
        "invalid": sum(1 for r in results if r["status"] == "invalid"),
        "error": sum(1 for r in results if r["status"] == "error"),
    }

    mutation_score = 0.0
    scored_total = totals["killed"] + totals["survived"]
    if scored_total > 0:
        mutation_score = round((totals["killed"] / scored_total) * 100, 2)

    return {
        "target": str(TARGET_FILE),
        "elapsed_seconds": elapsed,
        "totals": totals,
        "mutation_score_percent": mutation_score,
        "results": results,
    }


def main() -> int:
    report = run_mutation_tests()
    print(json.dumps(report, indent=2))

    # Return non-zero if any survivor remains.
    return 0 if report["totals"]["survived"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

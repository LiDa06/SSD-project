import json
import sys
from pathlib import Path

FIELDS = ("RuleID", "File", "StartLine", "EndLine", "Commit")


def main(input_path: str, output_path: str, exit_code: str) -> None:
    result = int(exit_code)
    if result not in (0, 23):
        raise SystemExit(f"Gitleaks did not complete successfully (exit {result})")
    source = Path(input_path)
    if not source.exists() and result == 0:
        records = []
    else:
        records = json.loads(source.read_text(encoding="utf-8"))
    metadata = [
        {key: record[key] for key in FIELDS if key in record}
        for record in (records or [])
    ]
    if result == 23 and not metadata:
        raise SystemExit("Gitleaks indicated findings but the report had no records")
    Path(output_path).write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])

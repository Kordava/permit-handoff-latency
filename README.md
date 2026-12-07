# Permit Handoff Latency

A permit desk operator compares handoff times across synthetic applications. The report measures from the last sender timestamp to the first receiver timestamp and shows which application timelines are excluded.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. Verified on Linux with CPython 3.12.3. In a Bash shell, start in the repository root.
The zipapp is installed as an executable in a temporary directory, and the
demo calls it from that directory.

```bash
set -euo pipefail
project=$(pwd)
demo_dir=$(mktemp -d)
trap 'rm -rf -- "$demo_dir"' EXIT
tool="$demo_dir/permit-handoff-latency"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
"$tool" "$project/examples/permits.csv" | diff -u "$project/examples/expected.json" -
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

The comparison prints nothing. P1 takes 5 ms from intake to review and 8 ms from review to issue. Missing and negative intervals have distinct diagnostics.

## Why the last sender and first receiver are kept

Using the earliest sender event overstates wait when a stage was retried. The [report](src/__main__.py) stores the two timestamp extremes for each stage and computes both handoffs from those boundaries. The [tests](tests/test_cli.py) check another input in which the first receiver precedes the last sender, even though a later receiver event could make it look valid.

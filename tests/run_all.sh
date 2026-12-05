#!/usr/bin/env bash
# Every automated test, in parallel lanes, each suite with its own devserver. About 6 minutes on a 4-core machine.
#   bash tests/run_all.sh            (needs node, python3 with playwright, and Chrome at $CHROME or /usr/bin/google-chrome)
# Results: qa-out/summary.md and qa-out/summary.json. Exit code 1 if anything failed.
cd "$(dirname "$0")/.." || exit 1
rm -rf qa-out && mkdir -p qa-out
python3 tests/run_suite.py unit overhaul polish &
python3 tests/run_suite.py guided trust qa_tools &
python3 tests/run_suite.py launch integrity pass3 pass4 pass5 redesign live motion seo companion &
python3 tests/run_suite.py scenarios:S01,S02,S03,S04 &
python3 tests/run_suite.py scenarios:S05,S06,S07,S08,S13 &
python3 tests/run_suite.py scenarios:S09,S10,S11,S12 &
wait
python3 tests/qa_summary.py "${1:-}"

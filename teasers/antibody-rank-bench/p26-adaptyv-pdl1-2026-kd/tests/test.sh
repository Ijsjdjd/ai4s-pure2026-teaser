#!/bin/sh
set -eu
exec python3 -I /tests/grade.py --root /tests --submission /logs/artifacts/rankings.json --output /logs/verifier

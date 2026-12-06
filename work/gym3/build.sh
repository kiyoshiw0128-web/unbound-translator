#!/bin/bash
# Stage C wrapper:  work/gym3/build.sh --dry-run   |   work/gym3/build.sh   (see build.py --help)
cd "$(dirname "$0")/../.." && exec .venv/bin/python work/gym3/build.py "$@"

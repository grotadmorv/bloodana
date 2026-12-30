#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

if grep -rnE '(^|[^:"])//' --include='*.blood' apps pkg; then
    echo "check: comments are not allowed in the code" >&2
    exit 1
fi

blood check
blood lint
blood test

#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
port="${PORT:-8783}"
printf 'BikeFlow: http://127.0.0.1:%s/\n' "$port"
exec python3 -m http.server "$port" --bind 127.0.0.1 --directory web

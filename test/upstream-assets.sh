#!/bin/sh
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
EXPECTED_VERSION='self-hosted/v0.8.4 189adda99d1b56da55fc5a6ee3f849354aaea92a'

actual_version=$(cat "$ROOT/UPSTREAM_VERSION")
[ "$actual_version" = "$EXPECTED_VERSION" ] || {
  echo "UPSTREAM_VERSION is not the reviewed Supabase release" >&2
  exit 1
}

(
  cd "$ROOT"
  shasum -a 256 -c test/upstream.sha256
  # hello/index.ts stays at self-hosted/v0.8.0: the v0.8.4 example requires
  # sb_ publishable or secret keys, which this template leaves empty by
  # default, so it would answer 401 and fail the Functions healthcheck.
  shasum -a 256 -c test/upstream-kept.sha256
)

echo "ok: vendored files match Supabase $EXPECTED_VERSION"

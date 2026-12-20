#!/usr/bin/env bash
# Installation is idempotent; retry runner DNS/package mirror outages, then fail.
set -u
for attempt in 1 2 3; do
  if npx --prefix automation playwright install --with-deps chromium; then
    exit 0
  else
    status=$?
  fi
  if [ "$attempt" -eq 3 ]; then
    echo '::error::Browser dependency installation failed after three attempts; check runner DNS and package mirrors.' >&2
    exit "$status"
  fi
  echo "::warning::Browser dependency installation failed; retrying ($attempt/3)." >&2
  sleep "$((attempt * 5))"
done

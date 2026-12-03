#!/usr/bin/env sh
# Waits until a container's Docker health check reports "healthy".
# Usage: scripts/wait-healthy.sh <container> [timeout-seconds]
set -eu

container="$1"
timeout="${2:-120}"
waited=0

until [ "$(docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null)" = healthy ]; do
  if [ "$waited" -ge "$timeout" ]; then
    echo "$container did not become healthy within ${timeout}s" >&2
    docker inspect -f '{{json .State.Health}}' "$container" >&2 || true
    exit 1
  fi
  sleep 3
  waited=$((waited + 3))
done

echo "$container is healthy after ${waited}s"

#!/usr/bin/env sh
# Prints a .env for CI and local checks: .env.example with throwaway secrets.
# Usage: scripts/ci-env.sh > .env
set -eu

cd "$(dirname "$0")/.."

sed \
  -e 's/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=ci-not-secret/' \
  -e 's/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=ci-password/' \
  -e 's/^DJANGO_DEBUG=.*/DJANGO_DEBUG=1/' \
  .env.example

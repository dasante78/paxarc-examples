#!/bin/sh
set -eu
image=paxarc-example-fastapi:local
docker build -t "$image" .
container=$(docker run --rm -d --read-only -e PAXARC_MODE=protect -p 127.0.0.1::8040 "$image")
trap 'docker stop -t 3 "$container" >/dev/null' EXIT
base=http://$(docker port "$container" 8040/tcp)
case "$base" in
  http://127.0.0.1:*) ;;
  *) echo "Expected a loopback-only binding" >&2; exit 1 ;;
esac
attempt=0
until curl --silent --fail --max-time 2 "$base/health"; do
  attempt=$((attempt + 1))
  if test "$attempt" -ge 20; then
    docker logs "$container"
    exit 1
  fi
  sleep 1
done
echo
for status in 200 200 429; do
  actual=$(curl --silent --show-error --max-time 5 -o /dev/null -w '%{http_code}' "$base/report")
  echo "Expected $status, received $actual"
  test "$actual" = "$status"
done

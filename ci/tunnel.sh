#!/bin/bash
# Four ways out, tried in order, five minutes each. The first one that serves the
# page through itself wins, and only then is the address written down.
set -uo pipefail
PORT=6080
STATUS_REPO="$1"

check() {  # $1 = base url
  local code
  code=$(curl -sS -o /tmp/probe.html -w '%{http_code}' --max-time 15 "$1/vnc.html" 2>/dev/null || true)
  if [ "$code" = "200" ] && grep -qi 'novnc\|noVNC' /tmp/probe.html; then
    echo "ATHER-DEMO: $1 answers with the noVNC page"
    return 0
  fi
  echo "ATHER-DEMO: $1 -> http=$code, page not noVNC"
  return 1
}

try_cloudflared() {
  cloudflared tunnel --no-autoupdate --url "http://localhost:$PORT" > /tmp/t-cloudflared.log 2>&1 &
  local pid=$!
  local host=""
  for i in $(seq 1 60); do
    host=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/t-cloudflared.log | head -1 || true)
    [ -n "$host" ] && break
    sleep 5
  done
  [ -z "$host" ] && { echo "cloudflared: no address in five minutes"; kill $pid 2>/dev/null; return 1; }
  check "$host" && { echo "$host"; return 0; }
  kill $pid 2>/dev/null; return 1
}

try_localhostrun() {
  ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ExitOnForwardFailure=yes \
      -R 80:localhost:$PORT nokey@localhost.run > /tmp/t-lhr.log 2>&1 &
  local pid=$!
  local host=""
  for i in $(seq 1 60); do
    host=$(grep -oE 'https://[a-z0-9-]+\.lhr\.life' /tmp/t-lhr.log | head -1 || true)
    [ -n "$host" ] && break
    sleep 5
  done
  [ -z "$host" ] && { echo "localhost.run: no address in five minutes"; kill $pid 2>/dev/null; return 1; }
  check "$host" && { echo "$host"; return 0; }
  kill $pid 2>/dev/null; return 1
}

try_bore() {
  curl -sSL -o /tmp/bore https://github.com/ekzhang/bore/releases/download/v0.5.3/bore-v0.5.3-x86_64-unknown-linux-musl.tar.gz
  tar -xzf /tmp/bore -C /tmp 2>/dev/null || true
  /tmp/bore local $PORT --to bore.pub > /tmp/t-bore.log 2>&1 &
  local pid=$!
  local port=""
  for i in $(seq 1 60); do
    port=$(grep -oE 'bore\.pub:[0-9]+' /tmp/t-bore.log | head -1 | cut -d: -f2 || true)
    [ -n "$port" ] && break
    sleep 5
  done
  [ -z "$port" ] && { echo "bore: no port in five minutes"; kill $pid 2>/dev/null; return 1; }
  check "http://bore.pub:$port" && { echo "http://bore.pub:$port"; return 0; }
  kill $pid 2>/dev/null; return 1
}

try_pinggy() {
  ssh -p 443 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -R0:localhost:$PORT a.pinggy.io > /tmp/t-pinggy.log 2>&1 &
  local pid=$!
  local host=""
  for i in $(seq 1 60); do
    host=$(grep -oE 'https://[a-z0-9.-]+\.pinggy\.link' /tmp/t-pinggy.log | head -1 || true)
    [ -n "$host" ] && break
    sleep 5
  done
  [ -z "$host" ] && { echo "pinggy: no address in five minutes"; kill $pid 2>/dev/null; return 1; }
  check "$host" && { echo "$host"; return 0; }
  kill $pid 2>/dev/null; return 1
}

for fn in try_cloudflared try_localhostrun try_bore try_pinggy; do
  echo "ATHER-DEMO: trying $fn"
  URL=$($fn | tail -1)
  case "$URL" in
    http*) echo "ATHER-DEMO: $fn works -> $URL"; echo "$URL" > /tmp/tunnel-url; exit 0 ;;
  esac
  echo "ATHER-DEMO: $fn did not work"
done
echo "ATHER-DEMO: every way out failed" >&2
exit 1

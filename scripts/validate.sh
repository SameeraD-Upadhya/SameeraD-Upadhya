#!/usr/bin/env bash
# Usage: bash scripts/validate.sh [README.md]
# LinkedIn and Instagram often answer bots with 999/403; verify those two by hand.
README="${1:-README.md}"

echo "== External URLs (status, content-type) =="
grep -oE 'https?://[^" )<>]+' "$README" | sort -u | while read -r url; do
  out=$(curl -sL -o /dev/null --max-time 25 -w "%{http_code} %{content_type}" "$url")
  case "$url" in
    *linkedin.com*|*instagram.com*|https://github.com/SameeraD-Upadhya) flag="MANUAL" ;;
    *) case "$out" in 200\ image/*) flag="ok    " ;; *) flag="FAIL  " ;; esac ;;
  esac
  echo "$flag $out  $url"
done

echo; echo "== Local assets referenced by README =="
grep -oE 'assets/[A-Za-z0-9_./-]+\.svg' "$README" | sort -u | while read -r f; do
  [ -f "$f" ] && echo "ok      $f" || echo "MISSING $f"
done

echo; echo "== Username consistency (expect no output) =="
grep -noiE 'sameera ?-?d-?upadhya' "$README" | grep -v 'SameeraD-Upadhya' | grep -v 'Sameera D Upadhya' || true

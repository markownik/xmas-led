#!/bin/sh
# Proves the firmware patterns equal the simulator's: runs both for 40 s per mode and compares.
set -e
cd "$(dirname "$0")"
tmp=$(mktemp -d)
node js_dump.js table > "$tmp/cos_table.h"
cmp -s "$tmp/cos_table.h" ../cos_table.h || { echo "cos_table.h is stale: run  node test/js_dump.js table > cos_table.h"; exit 1; }
cc -std=c11 -Wall -Wextra -O1 -o "$tmp/host_dump" host_dump.c ../patterns.c
"$tmp/host_dump" > "$tmp/c.txt"
node js_dump.js > "$tmp/js.txt"
if cmp -s "$tmp/c.txt" "$tmp/js.txt"; then
    echo "OK: firmware and simulator agree on $(wc -l < "$tmp/c.txt" | tr -d ' ') steps"
else
    echo "MISMATCH, first differences (C | JS):"; diff "$tmp/c.txt" "$tmp/js.txt" | head -10; exit 1
fi
rm -rf "$tmp"

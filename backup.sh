#!/usr/bin/env bash
# shellcheck disable=SC2012
set -euo pipefail
if [ -z "${1:-}" ]; then
	printf 'Usage: %s <filename>\n' "$0" >&2
	exit 1
fi
if [ ! -f "$1" ]; then
	printf 'File "%s" does not exist.\n' "$1" >&2
	exit 1
fi
dir=$(dirname -- "$1")
file=$(basename -- "$1")
base="${file%.*}"
suf="${file##*.}"
today="$(date +%Y-%m-%d-%H-%M-%S)"
mkdir -p "$dir/backups"
if [[ $file = "$base" || -z $base ]]; then
	dest="${dir}/backups/${file}-${today}"
	cp -- "$1" "$dest"
	pattern=("${dir}/backups/${file}-"[0-9][0-9][0-9][0-9]*)
else
	dest="${dir}/backups/${base}-${today}.${suf}"
	cp -- "$1" "$dest"
	pattern=("${dir}/backups/${base}-"[0-9][0-9][0-9][0-9]*".${suf}")
fi
ls -1td -- "${pattern[@]}" | tail -n +6 | while IFS= read -r f; do
	rm -- "$f"
done || true
printf 'Backup created successfully!\n'

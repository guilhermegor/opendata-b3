#!/usr/bin/env bash

set -euo pipefail

shopt -s dotglob nullglob
export LC_ALL=C

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
case "$(basename "$SCRIPT_DIR")" in
ci) REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)" ;;
*) REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)" ;;
esac
if [ "${1:-}" = "--root" ]; then
	[ -n "${2:-}" ] && [ -d "$2" ] || {
		echo "ERROR: --root needs an existing directory (got '${2:-}')" >&2
		exit 2
	}
	REPO_ROOT="$(cd "$2" && pwd)"
	shift 2
fi
[ "$#" -eq 0 ] || {
	echo "ERROR: unexpected argument '$1' (usage: check_specs_structure.sh [--root <dir>])" >&2
	exit 2
}
SPECS_DIR="$REPO_ROOT/.specs"
errors=0

is_change_type() {
	case "$1" in
	feat | feature | fix | bugfix | hotfix | chore | docs | refactor | perf | test | tests | style | build | ci | revert | release)
		return 0
		;;
	*) return 1 ;;
	esac
}

check_tasks_markers() {
	local file="$1" label="$2" bad
	bad="$(awk '
        fence {
            if (match($0, /^[[:space:]]*(```+|~~~+)[[:space:]]*$/)) {
                run = $0; gsub(/[[:space:]]/, "", run)
                if (substr(run, 1, 1) == fchar && length(run) >= flen) fence = 0
            }
            next
        }
        !NF { next }
        {
            while (i = index($0, "\t"))
                $0 = substr($0, 1, i - 1) sprintf("%" (4 - (i - 1) % 4) "s", "") substr($0, i + 1)
            col = match($0, /[^ ]/) - 1
            while (depth && col < content[depth]) depth--
            if (col >= (depth ? content[depth] : 0) + 4) next
            text = substr($0, col + 1); item = 0
            while (match(text, /^([-*+]|[0-9]+[.)]) +/)) {
                if (RLENGTH - index(text, " ") >= 4) { content[++depth] = col + index(text, " "); next }
                col += RLENGTH; content[++depth] = col; item = 1
                text = substr(text, RLENGTH + 1)
            }
        }
        match(text, /^(```+|~~~+)/) && (text ~ /^~/ || substr(text, RLENGTH + 1) !~ /`/) {
            fence = 1; fchar = substr(text, 1, 1); flen = RLENGTH; fline = NR; next
        }
        item && match(text, /^\[[^]]*\]/) {
            mark = substr(text, 2, RLENGTH - 2)
            rest = substr(text, RLENGTH + 1)
            if (rest ~ /^[(\[]/) next
            if (mark != " " && mark != "~" && mark != "x") print NR ": " $0
            else if (mark == "~" && rest !~ /^[[:space:]]+[a-z]+\/[^[:space:]]+/) print NR ": " $0
        }
        END { if (fence) print fline ": unclosed code fence" }' "$file")"
	if [ -n "$bad" ]; then
		printf '%s\n' "$bad" | while IFS= read -r line; do
			echo "ERROR: $label line $line — markers are [ ], [~] <branch> and [x]" >&2
		done
		errors=$((errors + $(printf '%s\n' "$bad" | wc -l)))
	fi
}

if [ ! -d "$SPECS_DIR" ]; then
	echo "check_specs_structure: no .specs/ directory — nothing to check."
	exit 0
fi

if [ ! -f "$SPECS_DIR/CLAUDE.md" ]; then
	echo "ERROR: .specs/ exists but .specs/CLAUDE.md is missing" >&2
	errors=$((errors + 1))
fi

for entry in "$SPECS_DIR"/*; do
	name="${entry##*/}"
	case "$name" in
	CLAUDE.md | AGENTS.md) ;;
	features | backlog | _lessons)
		[ -d "$entry" ] || {
			echo "ERROR: .specs/$name is not a directory" >&2
			errors=$((errors + 1))
		}
		;;
	*)
		echo "ERROR: unexpected top-level entry .specs/$name (only CLAUDE.md, AGENTS.md, features/, backlog/, _lessons/ are allowed)" >&2
		errors=$((errors + 1))
		;;
	esac
done

if [ -d "$SPECS_DIR/features" ]; then
	for entry in "$SPECS_DIR/features"/*; do
		[ -e "$entry" ] || continue
		name="${entry##*/}"
		[ "$name" = ".gitkeep" ] && [ -f "$entry" ] && continue
		if [ ! -d "$entry" ]; then
			echo "ERROR: .specs/features/$name is not a directory" >&2
			errors=$((errors + 1))
			continue
		fi
		if [[ ! "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ || ! "$name" =~ [a-z] ]]; then
			echo "ERROR: .specs/features/$name is not kebab-case — .specs/CLAUDE.md" \
				"requires lowercase words joined by single hyphens (e.g. 'specs-directory'," \
				"not '447' or 'Specs_Directory')" >&2
			errors=$((errors + 1))
		fi
		if is_change_type "$name"; then
			echo "ERROR: .specs/features/$name is a change type, not a feature — features/ splits" \
				"on lifecycle; the type already lives in the branch name and the commit prefix" \
				"(dotfiles-dev#442)" >&2
			errors=$((errors + 1))
		fi
		if [ ! -f "$entry/design.md" ] && [ ! -f "$entry/plan.md" ] &&
			[ ! -f "$entry/tasks.md" ]; then
			echo "ERROR: .specs/features/$name has none of design.md, plan.md or tasks.md" \
				"(pr.md alone is not a feature)" >&2
			errors=$((errors + 1))
		fi
		for member in "$entry"/[pP][rR].md "$entry"/[pP][rR][!a-zA-Z]*.md; do
			if [ ! -f "$member" ]; then
				echo "ERROR: .specs/features/$name/$(basename "$member") is not a file" >&2
				errors=$((errors + 1))
				continue
			fi
			member_name="${member##*/}"
			if [[ ! "$member_name" =~ ^pr(-[0-9]+-[a-z0-9]+(-[a-z0-9]+)*)?\.md$ ]]; then
				echo "ERROR: .specs/features/$name/$member_name is not pr.md or" \
					"pr-<N>-<kebab-slug>.md" >&2
				errors=$((errors + 1))
			fi
		done
		if [ -f "$entry/tasks.md" ]; then
			check_tasks_markers "$entry/tasks.md" ".specs/features/$name/tasks.md"
		fi
	done
fi

if [ -d "$SPECS_DIR/backlog" ]; then
	for entry in "$SPECS_DIR/backlog"/*; do
		[ -e "$entry" ] || continue
		name="${entry##*/}"
		[ "$name" = ".gitkeep" ] && [ -f "$entry" ] && continue
		if [ ! -f "$entry" ]; then
			echo "ERROR: .specs/backlog/$name is not a file — .specs/backlog/ is flat" >&2
			errors=$((errors + 1))
			continue
		fi
		if [[ ! "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*_[0-9]{8}_[0-9]{6}\.md$ ]]; then
			echo "ERROR: .specs/backlog/$name does not match" \
				"<kebab-topic>_YYYYMMDD_HHMMSS.md — .specs/CLAUDE.md" >&2
			errors=$((errors + 1))
		fi
	done
fi

if [ "$errors" -gt 0 ]; then
	echo "check_specs_structure: $errors error(s) found." >&2
	exit 1
fi

echo "check_specs_structure: .specs/ layout is valid."

#!/bin/bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

close_linked_issues() {
	local str_pr="$1"
	local str_links str_link str_issue str_issue_repo str_state

	if ! str_links="$(gh pr view "$str_pr" --json closingIssuesReferences \
		--jq '.closingIssuesReferences[] | "\(.repository.owner.login)/\(.repository.name)#\(.number)"')"; then
		report_failure "PR #$str_pr -> could not read its linked issues"
		return 0
	fi

	for str_link in $str_links; do
		str_issue_repo="${str_link%%#*}"
		str_issue="${str_link##*#}"
		# The workflow token cannot write to another repository.
		[[ "$str_issue_repo" == "$GH_REPO" ]] || continue
		if ! str_state="$(gh issue view "$str_issue" --repo "$str_issue_repo" --json state \
			--jq .state)"; then
			report_failure "PR #$str_pr -> could not read issue #$str_issue"
			continue
		fi
		if [[ "$str_state" == "OPEN" ]]; then
			print_status "info" "PR #$str_pr -> closing issue $str_issue_repo#$str_issue"
			gh issue close "$str_issue" --repo "$str_issue_repo" --reason completed \
				--comment "Closed by #$str_pr (reconciled: a bot-performed merge does not close linked issues)." ||
				report_failure "PR #$str_pr -> could not close issue #$str_issue"
		fi
	done
}

delete_head_branch() {
	local str_pr="$1"
	local str_head str_is_fork str_merged_sha str_ref str_refs str_live_sha

	if ! str_head="$(gh pr view "$str_pr" --json isCrossRepository,headRefOid,headRefName \
		--jq '"\(.isCrossRepository) \(.headRefOid) \(.headRefName)"')"; then
		report_failure "PR #$str_pr -> could not read its head branch"
		return 0
	fi
	read -r str_is_fork str_merged_sha str_ref <<<"$str_head"
	[[ "$str_is_fork" == "false" ]] || return 0

	# matching-refs answers an empty list for a deleted branch, so only a real failure exits non-zero.
	if ! str_refs="$(gh api "repos/$GH_REPO/git/matching-refs/heads/$str_ref" \
		--jq '.[] | "\(.ref) \(.object.sha)"')"; then
		report_failure "PR #$str_pr -> could not read branch $str_ref"
		return 0
	fi
	str_live_sha="$(awk -v ref="refs/heads/$str_ref" '$1 == ref { print $2 }' <<<"$str_refs")"
	[[ -n "$str_live_sha" ]] || return 0

	if [[ "$str_live_sha" != "$str_merged_sha" ]]; then
		print_status "warning" \
			"PR #$str_pr -> branch $str_ref moved since the merge ($str_live_sha), leaving it"
		return 0
	fi

	if push_delete_with_lease "$str_ref" "$str_merged_sha"; then
		print_status "success" "PR #$str_pr -> deleted branch $str_ref"
	else
		report_failure "PR #$str_pr -> could not delete branch $str_ref"
	fi
}

push_delete_with_lease() {
	local str_ref="$1"
	local str_sha="$2"
	local str_auth

	str_auth="$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"
	GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.extraheader \
		GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $str_auth" \
		git push --force-with-lease="refs/heads/$str_ref:$str_sha" \
		"https://github.com/$GH_REPO.git" ":refs/heads/$str_ref"
}

# A failed API call or push fails the run at the end: a sweep that did nothing must not look like one
# that found nothing to do.
bool_failed=false

report_failure() {
	local str_message="$1"

	bool_failed=true
	echo "::error::$str_message"
	print_status "error" "$str_message"
}

reconcile_pr() {
	local str_pr="$1"
	local str_state

	if ! str_state="$(gh pr view "$str_pr" --json state --jq .state)"; then
		report_failure "PR #$str_pr -> could not read its state, leaving it for the next sweep"
		return 0
	fi
	[[ "$str_state" == "MERGED" ]] || return 0

	close_linked_issues "$str_pr"
	delete_head_branch "$str_pr"
}

main() {
	local str_pr
	local str_prs

	if [[ -n "${EVENT_PR:-}" ]]; then
		reconcile_pr "$EVENT_PR"
		[[ "$bool_failed" == false ]]
		return
	fi

	if ! str_prs="$(gh pr list --state merged --limit "${SWEEP_LIMIT:-30}" --json number --jq '.[].number')"; then
		report_failure "could not list merged PRs; nothing was reconciled this run"
		return 1
	fi
	for str_pr in $str_prs; do
		reconcile_pr "$str_pr"
	done
	[[ "$bool_failed" == false ]]
}

main "$@"

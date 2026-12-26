# Stop auto-merging docs and ci PRs before review

Issue: #379. PR #377 (docs-only) was merged by `github-actions[bot]` before any review existed.

Native auto-merge waits only for the required checks, and `Review threads answered` is not one,
so any class in `AUTO_MERGEABLE` can merge unread. Option 2 of the issue: keep only `deps`.

- [x] Remove `docs` and `ci` from `AUTO_MERGEABLE` in `bin/pr_gate.py`
- [x] Update docstring, comments and the sticky-comment text
- [x] Update `tests/unit/test_pr_gate.py` (docs/ci refused, deps allowed)
- [x] Fix the workflow comments that claimed docs/ci auto-merge
- [ ] Backport to the BlueprintX template

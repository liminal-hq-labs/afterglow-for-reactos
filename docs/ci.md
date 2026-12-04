# CI

How `.github/workflows/ci.yml` decides what to run. Decisions are in [decisions.md](decisions.md) under the `CI` prefix.

## Triggers

- **Pull requests** whose base is `afterglow/**`. The types are `opened`, `synchronize`, `reopened`, `ready_for_review`, `labeled` and `unlabeled`, so a label takes effect at once. In a stack only the bottom pull request targets the trunk; the upper ones target the branch below them and still ran CI when this was observed (CI-2).
- **Pushes** to `afterglow/**`. A push to the default branch is the only run that can write the cache scope every pull request reads, so it warms the caches for the next pull request and checks the trunk after each merge (CI-5).
- **Manual dispatch.**
- No schedule.

## Concurrency

The group is `ci-<ref>`. A pull request's ref is its own merge ref, so a new push cancels that pull request's stale run and no other. Pushes queue instead of cancelling, so a trunk build is never cut off mid-save and a burst of merges ends in one build of the newest commit (CI-6).

# Versioning Rules

Owner: Gal Sarig ~ Last updated: 25/10/2026

## Purpose

- Define branch, commit, merge, and release versioning expectations for this repository.

## Core Principles

- Use a dedicated branch for plan-based and significant work; small changes may be made on the current branch (see Branch Decision Rules).
- Keep changes small, reviewable, and scoped to a single intent.
- Never commit, merge, push, or publish release tags without explicit approval.
- When unsure, ask before acting. Never make code changes first and ask afterwards.

## Branch Decision Rules

Decide on the branch **before** making any code changes.

### Create a new branch when

- Implementing a plan that has its own `.md` plan file.
- The change is relatively large or important, for example:
    - It touches several modules or many files.
    - It adds or changes database models or migrations.
    - It changes public APIs, URLs, settings, authentication, or permissions.
    - It adds, removes, or upgrades dependencies.
    - It is a breaking change, or would be hard to revert.

### Stay on the current branch (even if it is `main`/`master`) when

- The change is small and low-risk, for example:
    - Typo, comment, or wording fixes.
    - A small, localized bug fix.
    - Minor documentation updates.
    - A small refactor contained in a single file.

### Ask first when

- It is not clear whether the change is small or large.
- The current branch belongs to a different plan or workstream than the requested change.
- The working tree has uncommitted changes and a new branch is needed.

Ask before making **any** changes to the code, and wait for the answer.

### Special cases

- If already on a feature branch for the same plan or workstream, continue on it; do not create another branch.
- Create new branches from the up-to-date default branch (`main`/`master`) unless told otherwise.
- After creating a branch, state its name to the user.

## Branch Naming

- Keep one plan or workstream per branch.
- Keep branch names predictable, lowercase, and hyphen-separated using this pattern:
    - `feat/<topic>` for new capabilities.
    - `fix/<topic>` for bug fixes.
    - `chore/<topic>` for maintenance.
    - `docs/<topic>` for documentation-only changes.
- For plan-based work, derive `<topic>` from the plan file name (e.g. `user-roles-plan.md` → `feat/user-roles`).
- Prefer singular domain terms in branch names when applicable.

## Commit Rules

- Do not commit until the user explicitly approves committing.
- Keep commit messages concise and action-oriented.
- Use imperative commit subjects, for example: `add org validation rule`.
- Avoid bundling unrelated changes in the same commit.
- Never commit secrets, credentials, or local environment files (e.g. `../../.env`).

## Merge Rules

- Do not merge branches without explicit approval.
- Resolve comments and open questions before merge.
- Ensure tests pass on the branch before merging.
- Never force-push or rewrite history on shared branches (`main`/`master`) without explicit approval.
- Delete the feature branch after a successful merge, once approved.

## Versioning Model

- Use Semantic Versioning for releases: `MAJOR.MINOR.PATCH`.
- Increment `MAJOR` for breaking changes.
- Increment `MINOR` for backward-compatible features.
- Increment `PATCH` for backward-compatible fixes.
- Keep the version in a single source of truth - here the `VERSION` env variable (set on the Railway service; shown in the
  site footer, see `../../docs`) - and update it only as part of a release.

## Pre-release and Build Metadata

- Use prerelease identifiers for non-final versions when needed:
    - `1.4.0-alpha.1`
    - `1.4.0-rc.1`
- Use build metadata only for build traceability, for example: `1.4.0+build.20260607`.

## Release Process Rules

- Create release tags only after approval.
- Ensure release notes summarize user-visible changes and any breaking behavior.
- Verify tests and critical validation steps pass before publishing a release.

## Git Versioning

- All files and folders created under this app must be added to git, unless listed in the root `../../.gitignore` [Open file](/.gitignore).
- Adding files to git does not mean committing them; committing still requires approval.
- If a new file looks like it should be ignored (secrets, local databases, build output, caches), ask before adding it, and suggest a `../../.gitignore` entry.
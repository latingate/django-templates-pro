# Feature Docs Rules

Owner: Gal Sarig ~ Last updated: 21/12/2026

## Purpose

- Define when feature docs are written, how they are named, and how they stay in sync with the code.

## Location and File Naming

- Feature docs live in `.features` (in the project root folder).
- Use this filename format: `NNN-YYYY-MM-DD-<feature-name>.md`, e.g. `123-2026-10-25-dark-mode.md`.
    - `NNN` is a number with leading zeros: at least 3 digits (`007`, `042`, `124`). From `1000` on, use as many
      digits as needed (`1000`, `1234`).
    - If the feature comes from a plan in `.plans`, `NNN` is that plan's number. A plan that adds several
      features gives the same `NNN` to each of their docs.
    - If the feature is not tied to a plan, `NNN` is the next number after the highest `NNN` used in either
      `.plans` or `.features`.
    - `YYYY-MM-DD` is the date the doc is created.
    - `<feature-name>` is lowercase kebab-case.
- One file per feature. Never combine multiple features into one doc.
- The filename is fixed once created: a later plan that changes the feature updates the existing doc and does not
  rename it.

## When to Write or Update a Feature Doc

When adding or changing one or more features:

- The doc describes current behavior, not history. Git holds the history.
- Before writing code, list every feature the change touches, and read each of their docs first. Follow the conventions
  in them.
- Update every feature doc the change touches, in the same commit as the code. Create any that don't exist. A change
  spanning three features updates three docs.
- If a change to one feature alters the behavior of another, update both docs — don't leave the second one stale.
- A feature is not done until docs and code agree.
- When reporting the feature as done, say in the CLI reply if `migrate` and/or `collectstatic` is required - see
  "After Implementation" in `planning-rules.md`.

## What Does Not Belong in a Feature Doc

- If a change alters a project-wide convention, update the `.claude/rules` file that owns it (naming, style, testing,
  security, etc.) rather than restating it in the feature doc.
- If it alters architecture, glossary terms, or product scope, update the matching `../../docs` file.
- Only update `CLAUDE.md` / `AGENTS.md` if the change affects which files get loaded or how the workflow itself
  operates.

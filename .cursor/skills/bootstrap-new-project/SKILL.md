---
name: bootstrap-new-project
description: >-
  Initialize a new repository from this project-template bootstrap. Use when
  the user asks to start a new project, scaffold a repo from the template,
  or copy template meta into a fresh folder.
---

# Bootstrap a new project from this template

## Goal

Create a new project that inherits this template's agent meta, requirements layout, and IDE defaults — without carrying over template-only framing as the product identity.

## Steps

1. **Confirm destination**
   - Project name (folder + eventual remote name: lowercase, dashes).
   - Parent directory (default: sibling of this template, or ask).
   - Host: Cursor Origin (default if user wants a remote), GitHub, or local-only.

2. **Copy the template**
   - Copy tracked template files into the new folder (exclude `.git`).
   - `git init -b main` in the new folder if it is not already a repo.
   - Ensure `.gitignore` still covers secrets and dependency dirs.

3. **Adapt identity**
   - Replace template `README.md` with a short product README (name, purpose, how to run — placeholders OK).
   - Update `AGENTS.md` so it describes the **new** project, but keep the same meta layout table.
   - Keep `.cursor/rules/`, condensed skills, `docs/requirements/` stubs, `docs/architecture/`, `.editorconfig` (and `.vscode/` if present).
   - Drop or rewrite `bootstrap-new-project` and `docs/meta/COMMON-THREADS.md` if they should not ship in the product repo.
   - For pyiv DI projects, set `.cursor/rules/di-first.mdc` to `alwaysApply: true`.
   - Add an initial stub under `docs/requirements/` for the new project's goals if the user stated any.

4. **Optional remote**
   - If the user wants a Cursor-hosted repo, follow the `new-repo` / `origin` skills: commit, `origin repo create`, push.
   - Do not create a remote unless asked.

5. **Hand off**
   - Report the new path, what was kept from the template, and suggested next steps (e.g. fill requirements, add stack).

## Do not

- Copy untracked junk, `.env`, or local caches.
- Leave the new README describing itself as "the bootstrap template."
- Invent a full application stack unless the user specified one.

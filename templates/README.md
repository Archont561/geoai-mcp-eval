# Repository templates

These Jinja2 (`.j2`) templates capture project-facing documentation and GitHub forms, following the template layout used by [rs-polylib-monorepo-template](https://github.com/Archont561/rs-polylib-monorepo-template/pull/1).

## Templates

- `README.md.j2` — project overview and contributor quickstart
- `experiment-qgis-plugin-README.md.j2` — QGIS plugin guide
- `AGENTS.md.j2` — contributor and coding-agent rules
- `github/ISSUE_TEMPLATE/*.j2` — issue forms and issue-form configuration
- `github/PULL_REQUEST_TEMPLATE.md.j2` — pull request checklist

The generated root and plugin README snapshots use `pixi run tools run readmes_write`; verify them with `pixi run tools run readmes_check`. The renderer supports the `project_name` placeholder and rejects other template expressions. The `AGENTS.md` and `.github/` templates are still maintained as paired snapshots; update those templates and outputs together.

# Published documentation URLs

## Motivation and ownership

Blog posts and external programs need durable addresses for Submediant's
published examples and API documentation. Documentation maintainers own page
paths, explicit citation anchors, and compatibility targets. Sphinx owns HTML
generation; the documentation workflow owns deployment under the canonical base.

## Requirements

### DOC-01: Canonical citation addresses

Published documentation MUST use `https://rl337.org/submediant/` as its canonical
base. Task guides intended for external citation MUST declare explicit anchors.
A published link catalog MUST list supported command and Python-example URLs.

### DOC-02: Preserve paths and fragments

Published documentation page paths and documented citation fragments MUST remain
resolvable when prose, headings, or navigation change. Existing public API
object/member targets on `api.html` MUST be preserved. Moving material MUST leave
a compatibility page and the old fragment targets; canonical metadata or a
page-only redirect MUST NOT be treated as fragment preservation.

The checked-in URL inventory MUST retain old entries and add newly published
page/fragment targets. Verification MUST fail if any inventoried target is absent
from the generated HTML.

### DOC-03: Latest documentation semantics

The published site MUST explain that stable addresses show current documentation,
not immutable historical behavior. Reproducible examples SHOULD identify the
package version or source commit. Theme navigation/search targets and private
repository links are outside this contract.

## Acceptance anchors

- `docs/sphinx/documentation-links.rst`: canonical blog citation catalog.
- `tests/fixtures/documentation-urls.json`: retained page and API anchor inventory.
- `scripts/check_documentation.py`: build, anchor, export-coverage, and executable
  PCM example verification, run by the documentation CI workflow.

Agent procedure: [project-docs](../../.cursor/skills/project-docs/SKILL.md).

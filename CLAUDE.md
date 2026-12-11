# IMPS

## Code style

Comments: terse. No multi-line prose explaining rationale, no
editorializing. Short inline notes or brief `###`-style section
headers only, matching existing code (see `app/blueprints/*.py`). If
a comment just restates what the code already says, cut it.

Comments describe current-state only. No history ("used to...",
"previously..."), no speculative future-proofing ("in case we later
need to...", "added for future use"). Git history covers the past;
YAGNI covers the future.

SQL query construction and render_template()/return kwargs are kept
expanded (spelled-out clauses, individual named kwargs) rather than
collapsed into dicts or other denser forms. Don't simplify these into
more "pythonic" shapes.

## Publishing

Before publishing IMPS, update root `VERSION` (major.minor.patch) and
`CHANGELOG.md` with the release date and changes. Never reuse a published
version for changed contents. Build with `python3 tools/build_release.py`
from the reviewed commit, audit for secrets/runtime data, and use identical
ZIP bytes for `imps_<version>.zip` and the website's `downloads/imps.zip`.
Tag the released commit `v<version>`. Keep the app, ZIP and Docker release
version consistent. Publishing still requires Dan's authorization.

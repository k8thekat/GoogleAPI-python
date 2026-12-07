# Notes

---

- Use UV to handle packages.
- Tag a release with `build.bash`. It asks you to confirm the VENV, and stops if the typed tag doesn't match `__version__`.
- `build.yml` publishes to PyPI when a GitHub Release is published. Pushing the tag alone publishes nothing.

### Version Bumps
Before tagging a release, update the version string in all of these places:
- `gap/__init__.py` - `__version__` (this is the single source, `pyproject.toml` reads it via `version = { attr = "gap.__version__" }`)
- `gap/__init__.py` - `version_info`, kept in step with `__version__`
- `pyproject.toml` - only if using a hardcoded `version` field instead of the dynamic attr

### Commit Message Structure

The format is in `~/gitHub/CLAUDE.md`, under "GitHub Commit, Staging and Release Instructions": the `#` theme line,
the `# file_name.py` blocks, `$` lines and `>` release notes.

### Google Credentials

---

- `client_secret.json` is the OAuth client you download from the Google Cloud Console. One per project.
- Each service caches its own token beside that secret (`calendar_token.json`, `mail_token.json`, `keep_token.json`)
  because the scopes differ per service, they are NOT interchangeable.
- Deleting a `*_token.json` forces the browser authorization flow again. Do that whenever you change `SCOPES`,
  otherwise the cached token keeps the old (insufficient) scopes and calls fail with a 403.

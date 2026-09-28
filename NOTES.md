# Notes

---

- Use UV to handle packages.
- Build via `build.bash` — it checks you are in the VENV and confirms the `__init__.py` version before tagging.

### Version Bumps
Before tagging a release, update the version string in all of these places:
- `gap/__init__.py` — `__version__` (this is the single source; `pyproject.toml` reads it via `version = { attr = "gap.__version__" }`)
- `pyproject.toml` — only if using a hardcoded `version` field instead of the dynamic attr

### Commit Message Structure

```
# file_name.py
- Change 1
- Change 2
-- Change 2 sub-change 1

$ Only this line is omitted from the changelog, because it starts with `$`
$ A line after it is kept unless it also starts with `$`, so prefix every line to hide
```

- One `# file_name.py` block per file touched.
- Sub-changes are flush-left `--` (commit messages are not rendered as markdown).
- The subject line of the commit names the overall change; no separate theme key needed.

### Google Credentials

---

- `client_secret.json` is the OAuth client you download from the Google Cloud Console. One per project.
- Each service caches its own token beside that secret (`calendar_token.json`, `mail_token.json`, `keep_token.json`)
  because the scopes differ per service — they are NOT interchangeable.
- Deleting a `*_token.json` forces the browser authorization flow again. Do that whenever you change `SCOPES`,
  otherwise the cached token keeps the old (insufficient) scopes and calls fail with a 403.

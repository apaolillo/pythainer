# Releasing pythainer

This document records the exact steps to publish a new release of pythainer.

Prereqs:
- You have push access to the repo and the PyPI project.
- `CHANGELOG.md` follows Keep a Changelog and Semantic Versioning.
- Version in `pyproject.toml` is maintained manually (PEP 440).
- CI is green on `main`.

Versioning Tag format: `v0.X.Y`

Date format: `YYYY-MM-DD`.

---

## 1) Prepare the release

1. Pick the version number `0.X.Y`.

2. Update `CHANGELOG.md`:
   - Add a new section `## [0.X.Y] - YYYY-MM-DD` under `[Unreleased]`.
   - Move curated changes from `[Unreleased]` into `0.X.Y`.

3. Bump the version in `pyproject.toml`:
   ```toml
   [project]
   version = "0.X.Y"
    ```

4. Sanity checks locally:

   ```bash
   ./scripts/all_checks.sh
   pytest -q
   git clean -ndx
   git status
   ```

5. Create a short-lived release branch and commit:
    ```bash
    git checkout -b release
    git add -u
    git commit -s -m "Release 0.X.Y"
    git push -u origin release
    ```

6. Open the corresponding PR on GitHub. When CI is green, merge.

---

## 2) Tag the release

After the PR is merged:

```bash
git checkout main
git pull --prune
git tag -a "v0.X.Y" -m "Release v0.X.Y"
git push origin v0.X.Y
```

---

## 3) Build artifacts locally

Use a fresh clone and venv to avoid leaking deps:

```bash
git clone git@github.com:apaolillo/pythainer.git
cd pythainer/
python3 -m venv .venv-release
. .venv-release/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install --upgrade build twine
python3 -m build          # creates dist/*.whl and dist/*.tar.gz
python3 -m twine check dist/*
```

Quick inspection:

* Confirm wheel exists (preferably `py3-none-any.whl` for pure Python).
* Confirm tarball contains only expected files.

---

## 4) Publish to PyPI

```bash
# still in the .venv-release
python3 -m twine upload dist/*
```

You will need a `~/.pypirc` or to paste your `__token__` API token when prompted.

---

## 5) Create the GitHub Release

A tag alone does not make a GitHub Release, and Zenodo archives a version
only when its GitHub Release is published (the repository must be enabled in
the GitHub settings of Zenodo).

Write a short summary and the highlights of the release in a file, here
`notes.md`; GitHub appends the list of merged pull requests:

```bash
gh release create "v0.X.Y" --verify-tag --title "pythainer v0.X.Y" \
    --notes "$(cat notes.md)" --generate-notes
```

The same can be done from the "Releases" page of the repository, with
"Draft a new release" on the existing tag.

---

## 6) Verify the release

* PyPI page: [https://pypi.org/project/pythainer/](https://pypi.org/project/pythainer/)
* Clean venv install:

  ```bash
  python3 -m venv /tmp/venv-verify && . /tmp/venv-verify/bin/activate
  pip install -U pip
  pip install pythainer==0.X.Y
  pythainer --help
  deactivate
  ```
* Check that README renders correctly on PyPI.
* GitHub: the release is listed as "Latest" on the
  [Releases page](https://github.com/apaolillo/pythainer/releases).
* Zenodo: a new version appears under the DOI of all versions,
  [10.5281/zenodo.18189905](https://doi.org/10.5281/zenodo.18189905).
* Profit.

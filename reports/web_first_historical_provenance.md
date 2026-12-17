# Verify the archived Web-First source inventory

The saved Web-First v1.0 certificate describes an earlier release inventory,
not the files on current `main`. The historical public Git commit
[`64fdcccb1cc1c02cede8f8c8671c1b1b0c858eea`](https://github.com/susayold/credit-portfolio-monitoring/commit/64fdcccb1cc1c02cede8f8c8671c1b1b0c858eea)
contains all 265 audited artifacts. Every listed size and SHA-256 matches the
saved manifest, which also matches the digest printed in its release certificate.

From a normal Git clone, verify the historical reference without checking it
out or writing any files:

```sh
python3 -B scripts/verify_web_first_history.py
```

For a shallow clone, fetch the history before running the check:

```sh
git fetch --unshallow origin main
```

To compare the current committed tree against the same archived inventory:

```sh
python3 -B scripts/verify_web_first_history.py --ref HEAD
```

At current baseline `fb57caa6d5654f68b3d1943b3f080dbbb999d0ee`, 248 of 265
entries match; 17 changed. The command intentionally returns nonzero and
lists every changed or unavailable entry. Do not overwrite the manifest or
mark the modern dashboard as the original package to make this check pass.

This is verification of listed Git bytes, not ownership/signature validation,
a clean-extract retest of the original distribution ZIP, a new packaging
release, or a rerun of the analytical pipelines.


"""Check the archived Web-First release inventory against a Git tree without writing files."""

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "64fdcccb1cc1c02cede8f8c8671c1b1b0c858eea"
MANIFEST = "validation/web_first_release_manifest.csv"
CERTIFICATE = "validation/web_first_release_manifest_verification.json"
MANIFEST_SHA = "10DED5876CDFCD41354FE24AFEFA2426F07A870C7AA2BE912E17608C4EF4C1A2"
EXPECTED_ENTRIES = 265


def digest(blob):
    return hashlib.sha256(blob).hexdigest().upper()


def git(root, *arguments):
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def inventory(contents):
    if digest(contents) != MANIFEST_SHA:
        raise ValueError(
            "Manifest SHA-256 does not match the published release manifest"
        )
    rows = csv.DictReader(io.StringIO(contents.decode("utf-8-sig")))
    expected = {}
    if rows.fieldnames != ["relative_path", "size_bytes", "sha256"]:
        raise ValueError("Unexpected release manifest columns")
    for row in rows:
        name = row["relative_path"]
        normalized = PurePosixPath(name)
        if (
            not name
            or name in expected
            or normalized.is_absolute()
            or ".." in normalized.parts
            or normalized.as_posix() != name
            or "\\" in name
            or not re.fullmatch(r"[0-9A-F]{64}", row["sha256"])
            or not row["size_bytes"].isdigit()
        ):
            raise ValueError(f"Invalid manifest row: {name!r}")
        expected[name] = (int(row["size_bytes"]), row["sha256"])
    if len(expected) != EXPECTED_ENTRIES:
        raise ValueError(f"Expected {EXPECTED_ENTRIES} uniquely named artifacts")
    return expected


def review(root, ref):
    commit = (
        git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        .decode()
        .strip()
    )

    def blob(name):
        return git(root, "show", f"{commit}:{name}")

    manifest = inventory(blob(MANIFEST))
    certificate = json.loads(blob(CERTIFICATE))
    if certificate.get("manifest_sha256") != MANIFEST_SHA:
        raise ValueError("Saved certificate names a different manifest")
    missing, mismatched = [], []
    for path, (size, expected) in manifest.items():
        try:
            data = blob(path)
        except subprocess.CalledProcessError:
            missing.append(path)
            continue
        if len(data) != size or digest(data) != expected:
            mismatched.append(path)
    return dict(
        commit=commit,
        manifest_sha256=MANIFEST_SHA,
        manifest_entries=len(manifest),
        matched=len(manifest) - len(missing) - len(mismatched),
        missing=missing,
        mismatched=mismatched,
        status="PASS" if not (missing or mismatched) else "FAIL",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ref",
        default=REFERENCE,
        help="Inspect a specific Git ref; defaults to the trusted historical tree",
    )
    args = parser.parse_args()
    try:
        report = review(ROOT, args.ref)
    except subprocess.CalledProcessError as exc:
        parser.exit(
            2,
            f"Git ref or release evidence unavailable. For a shallow checkout, fetch the relevant history.\n{exc.stderr.decode(errors='replace')}",
        )
    except ValueError as exc:
        parser.exit(2, f"Historical release verification failed: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

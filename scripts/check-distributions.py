"""Verify release archive allowlists, package metadata and wheel RECORD integrity."""
import base64
import csv
import hashlib
import io
import json
import tarfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
NAME = "data_mask_policy-0.1.0"
AUTHOR = "Kotcherla Murali Krishna"
REPOSITORY = "https://github.com/mkkotcherla/data-mask-policy"
COMMON = {"LICENSE", "README.md", "CHANGELOG.md"}
SPEC = {"specification/policy-schema.json", "specification/semantics.md"}


def audit_npm(path):
    files = COMMON | SPEC | {
        "package.json", "dist/core.cjs", "dist/core.d.cts", "dist/index.js", "dist/index.d.ts",
    }
    with tarfile.open(path) as archive:
        members = file_names(archive)
        assert members == {"package/" + filename for filename in files}, sorted(members)
        package = json.loads(archive.extractfile("package/package.json").read())
        assert package["name"] == "data-mask-policy" and package["version"] == "0.1.0"
        assert package["author"]["name"] == AUTHOR
        assert package["homepage"] == REPOSITORY + "#readme"
        assert not package.get("dependencies") and not package.get("optionalDependencies")
        assert not package.get("peerDependencies")
    return len(members)


def file_names(archive):
    names = set()
    for member in archive.getmembers():
        if member.isdir():
            continue
        assert member.isfile()
        assert member.name not in names
        names.add(member.name)
    return names


def python_metadata(data):
    headers = BytesParser().parsebytes(data)
    assert headers["Name"] == "data-mask-policy" and headers["Version"] == "0.1.0"
    assert headers["Author"] == AUTHOR
    assert "Repository, " + REPOSITORY in headers.get_all("Project-URL", [])
    assert headers["License-Expression"] == "MIT"
    assert not headers.get_all("Requires-Dist")


def audit_sdist(path):
    files = COMMON | SPEC | {
        "PKG-INFO", "MANIFEST.in", "pyproject.toml", "setup.cfg",
        "python/data_mask_policy/__init__.py", "python/data_mask_policy/py.typed",
        "python/data_mask_policy.egg-info/PKG-INFO", "python/data_mask_policy.egg-info/SOURCES.txt",
        "python/data_mask_policy.egg-info/top_level.txt", "python/data_mask_policy.egg-info/dependency_links.txt",
    }
    with tarfile.open(path) as archive:
        members = file_names(archive)
        assert members == {NAME + "/" + filename for filename in files}, sorted(members)
        python_metadata(archive.extractfile(NAME + "/PKG-INFO").read())
    return len(members)


def audit_wheel(path):
    base = NAME + ".dist-info/"
    with zipfile.ZipFile(path) as archive:
        files = {"data_mask_policy/__init__.py", "data_mask_policy/py.typed"} | {
            base + filename for filename in ("METADATA", "RECORD", "WHEEL", "top_level.txt", "licenses/LICENSE")
        }
        assert len(archive.namelist()) == len(files) and set(archive.namelist()) == files
        assert archive.testzip() is None
        python_metadata(archive.read(base + "METADATA"))
        with io.TextIOWrapper(archive.open(base + "RECORD"), encoding="utf-8") as record:
            rows = list(csv.reader(record))
        assert len(rows) == len(files) and {row[0] for row in rows} == files
        for name, checksum, size in rows:
            if name == base + "RECORD":
                assert not checksum and not size
                continue
            content = archive.read(name)
            digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
            assert checksum == "sha256=" + digest and int(size) == len(content)
    return len(files)


for filename, check in [
    ("data-mask-policy-0.1.0.tgz", audit_npm),
    (NAME + "-py3-none-any.whl", audit_wheel),
    (NAME + ".tar.gz", audit_sdist),
]:
    artifact = ARTIFACTS / filename
    data = artifact.read_bytes()
    print(f"{filename}\t{len(data)}\t{check(artifact)}\t{hashlib.sha256(data).hexdigest()}")

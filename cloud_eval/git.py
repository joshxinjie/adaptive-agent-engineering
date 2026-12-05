"""Read immutable snapshots from a local Git object database."""

import hashlib
import os
from pathlib import Path
import re
import subprocess


OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


class LocalGit:
    def __init__(self, root):
        self.root = Path(root)
        self.env = {
            **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
            "GIT_ALLOW_PROTOCOL": "",
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_OPTIONAL_LOCKS": "0",
        }

    def run(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            env=self.env, capture_output=True, check=False,
        )

    def revision(self, ref):
        result = self.run("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
        revision = result.stdout.decode("ascii", errors="replace").strip()
        return revision if result.returncode == 0 and OID.fullmatch(revision) else None

    def archive(self, ref):
        revision = self.revision(ref)
        if revision is None:
            exists = self.run("show-ref", "--exists", ref)
            return {"revision": None, "status": "absent" if exists.returncode == 2 else "unreadable"}, None
        source = {"revision": revision, "status": "unreadable"}
        shallow = self.run("rev-parse", "--is-shallow-repository")
        if shallow.returncode or shallow.stdout.strip() != b"false":
            return source, None
        result = self.run("log", "--format=", "--name-only", "--diff-filter=A", "--no-notes",
                          "--no-show-signature", revision, "--", "reviews/")
        if result.returncode:
            return source, None
        try:
            names = [line for line in result.stdout.decode("utf-8").splitlines() if line.strip()]
        except UnicodeError:
            return source, None
        return {**source, "status": "read"}, names

    def blob(self, revision, path):
        result = self.run("cat-file", "blob", f"{revision}:{path}")
        if result.returncode:
            raise OSError("Git blob unavailable")
        return result.stdout

    def log(self, ref, path):
        revision = self.revision(ref)
        source = {"revision": revision, "sha256": None, "status": "unreadable"}
        if revision is None:
            return source, None
        try:
            data = self.blob(revision, path)
            return {**source, "status": "read", "sha256": hashlib.sha256(data).hexdigest()}, data.decode("utf-8")
        except OSError:
            return source, None
        except UnicodeError:
            return {**source, "status": "malformed", "sha256": hashlib.sha256(data).hexdigest()}, None

"""A data branch (jobs, clips) read and written with git plumbing, never checked out: files are read
from the fetched branch and new commits are built in a temporary index on top of it, so the working
tree (CI's checkout, the owner's clone) is never touched. Writes are optimistic: fetch, change, push;
a push that loses a race fetches and applies the change again. Standard library only.
"""
import os
import subprocess
import tempfile
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows: no console flashing up per call


class GitError(RuntimeError):
    pass


class Branch:
    def __init__(self, repo: Path, remote: str, name: str, git: str = "git"):
        self.repo, self.remote, self.name, self.git = Path(repo), remote, name, git

    @property
    def ref(self) -> str:
        return f"refs/remotes/{self.remote}/{self.name}"

    def _run(self, *args, data: bytes = None, env: dict = None, check: bool = True) -> subprocess.CompletedProcess:
        done = subprocess.run([self.git, "-C", str(self.repo), *args], input=data, capture_output=True,
                              env={**os.environ, **(env or {})}, creationflags=NO_WINDOW)
        if check and done.returncode:
            raise GitError(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
        return done

    def _out(self, *args, **kw) -> str:
        return self._run(*args, **kw).stdout.decode().strip()

    # ---- reading ----
    def fetch(self):
        """Bring the branch up to date; returns its head, or None when the remote has no such branch."""
        if self._run("ls-remote", "--exit-code", "--heads", self.remote, self.name, check=False).returncode == 2:
            self._run("update-ref", "-d", self.ref, check=False)
            return None
        self._run("fetch", "--quiet", self.remote, f"+refs/heads/{self.name}:{self.ref}")
        return self.head()

    def head(self):
        done = self._run("rev-parse", "--quiet", "--verify", self.ref, check=False)
        return done.stdout.decode().strip() or None

    def read(self, path: str):
        """A file's bytes at the fetched head, or None if the branch or the file is missing."""
        if not self.head() or self._run("cat-file", "-e", f"{self.ref}:{path}", check=False).returncode:
            return None
        return self._run("cat-file", "blob", f"{self.ref}:{path}").stdout

    def list(self, directory: str) -> list:
        """Paths of the files directly in directory at the fetched head."""
        if not self.head():
            return []
        listed = self._out("ls-tree", "--name-only", self.ref, f"{directory.rstrip('/')}/")
        return [p for p in listed.splitlines() if p]

    # ---- writing ----
    def _blob(self, content) -> str:
        if isinstance(content, Path):
            return self._out("hash-object", "-w", "--no-filters", str(content))
        return self._out("hash-object", "-w", "--no-filters", "--stdin", data=content)

    def _commit(self, changes: dict, message: str) -> str:
        """changes: path -> bytes, a file Path, or None to delete; built on the fetched head."""
        base = self.head()
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
            self._run("read-tree", *([base] if base else ["--empty"]), env=env)
            for path, content in changes.items():
                if content is None:
                    self._run("update-index", "--force-remove", path, env=env)
                else:
                    self._run("update-index", "--add", "--cacheinfo", f"100644,{self._blob(content)},{path}", env=env)
            tree = self._out("write-tree", "--missing-ok", env=env)   # a blobless clone lacks the old files
        return self._out("commit-tree", tree, *(["-p", base] if base else []), "-m", message)

    def update(self, change, message: str, attempts: int):
        """change(branch) reads the fresh branch and returns {path: content} to commit, or None to
        leave it alone. Returns the pushed commit (None when nothing changed)."""
        error = None
        for _ in range(attempts):
            self.fetch()
            changes = change(self)
            if changes is None:
                return None
            commit = self._commit(changes, message)
            pushed = self._run("push", "--quiet", self.remote, f"{commit}:refs/heads/{self.name}", check=False)
            if pushed.returncode == 0:
                self._run("update-ref", self.ref, commit)
                return commit
            error = pushed.stderr.decode(errors="replace").strip()
        raise GitError(f"could not push {self.name} after {attempts} attempts: {error}")

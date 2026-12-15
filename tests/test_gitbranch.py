"""The data-branch helper against a real local remote (a bare repository in tmp_path)."""
import subprocess

import pytest

from pipeline.gitbranch import Branch, GitError


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(autouse=True)
def identity(monkeypatch):
    for kind in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{kind}_NAME", "test")
        monkeypatch.setenv(f"GIT_{kind}_EMAIL", "test@example.org")


@pytest.fixture
def remote(tmp_path):
    path = tmp_path / "remote.git"
    git("init", "--bare", "-q", str(path), cwd=tmp_path)
    return path


def clone(tmp_path, remote, name):
    path = tmp_path / name
    git("clone", "-q", str(remote), str(path), cwd=tmp_path)
    return path


def test_missing_branch_reads_as_empty(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    assert b.fetch() is None and b.read("jobs/x.json") is None and b.list("jobs") == []


def test_first_update_creates_the_branch(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    commit = b.update(lambda _: {"jobs/x.json": b'{"id": "x"}'}, "Add x", 2)
    assert git("rev-parse", "jobs", cwd=remote) == commit
    other = Branch(clone(tmp_path, remote, "b"), "origin", "jobs")
    assert other.fetch() == commit
    assert other.read("jobs/x.json") == b'{"id": "x"}' and other.list("jobs") == ["jobs/x.json"]


def test_update_keeps_other_files_and_writes_files_from_disk(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "clips")
    b.update(lambda _: {"a/blender.mp4": b"old", "b/blender.mp4": b"keep"}, "Add", 2)
    clip = tmp_path / "new.mp4"
    clip.write_bytes(b"\x00binary\r\n")
    b.update(lambda _: {"a/blender.mp4": clip}, "Replace", 2)
    assert b.read("a/blender.mp4") == b"\x00binary\r\n" and b.read("b/blender.mp4") == b"keep"
    assert git("rev-list", "--count", "clips", cwd=remote) == "2"


def test_none_deletes_a_file(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    b.update(lambda _: {"jobs/x.json": b"1", "jobs/y.json": b"2"}, "Add", 2)
    b.update(lambda _: {"jobs/x.json": None}, "Remove x", 2)
    assert b.list("jobs") == ["jobs/y.json"]


def test_change_returning_none_commits_nothing(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    first = b.update(lambda _: {"jobs/x.json": b"1"}, "Add", 2)
    assert b.update(lambda _: None, "Nothing", 2) is None
    assert git("rev-parse", "jobs", cwd=remote) == first


def test_a_lost_race_is_retried_on_the_new_head(tmp_path, remote):
    mine = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    theirs = Branch(clone(tmp_path, remote, "b"), "origin", "jobs")
    mine.update(lambda _: {"jobs/x.json": b"0"}, "Add", 2)
    calls = []

    def change(branch):
        calls.append(branch.read("jobs/x.json"))
        if len(calls) == 1:                      # someone else pushes between our fetch and our push
            theirs.update(lambda _: {"jobs/y.json": b"theirs"}, "Theirs", 2)
        return {"jobs/x.json": b"mine"}

    mine.update(change, "Mine", 3)
    assert len(calls) == 2
    assert mine.read("jobs/x.json") == b"mine" and mine.read("jobs/y.json") == b"theirs"


def test_gives_up_after_its_attempts(tmp_path, remote):
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    calls = []
    with pytest.raises(GitError, match="after 2 attempts"):
        b.update(lambda _: calls.append(1) or {"x": b"1"}, "Add", 2)
    assert len(calls) == 2


def test_deleted_remote_branch_reads_as_empty(tmp_path, remote):
    b = Branch(clone(tmp_path, remote, "a"), "origin", "jobs")
    b.update(lambda _: {"jobs/x.json": b"1"}, "Add", 2)
    git("branch", "-D", "jobs", cwd=remote)
    assert b.fetch() is None and b.read("jobs/x.json") is None


def test_a_blobless_clone_pushes_without_downloading_the_old_files(tmp_path, remote):
    seed = Branch(clone(tmp_path, remote, "seed"), "origin", "clips")
    seed.update(lambda _: {f"old/{i}.mp4": bytes([i]) * 1000 for i in range(5)}, "Add old clips", 2)
    git("config", "uploadpack.allowFilter", "true", cwd=remote)
    lean = tmp_path / "lean"
    git("clone", "-q", "--filter=blob:none", "--no-checkout", f"file://{remote}", str(lean), cwd=tmp_path)
    b = Branch(lean, "origin", "clips")
    b.update(lambda _: {"new/blender.mp4": b"new"}, "Add a render", 2)
    blobs = git("cat-file", "--batch-all-objects", "--batch-check=%(objecttype)", cwd=lean).split().count("blob")
    assert blobs == 1
    assert git("ls-tree", "-r", "--name-only", "clips", cwd=remote).count("old/") == 5

from datetime import datetime, timedelta, timezone

import pytest

from pipeline import jobs

T0 = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
B = {"jobs_dir": "jobs", "clip_name": "blender.mp4", "narration_name": "narration.flac",
     "timeline_name": "timeline.json"}
CONFIG = {"voice": {"engine": "chatterbox"}, "align": {"enabled": True}, "shots": {"cut_lead": 0.08}}


def make(topic_id="a", created=T0, **changes):
    job = jobs.new_job({"id": topic_id, "scenes": []}, f"renderer/blender/scenes/{topic_id}.py", "abc123", CONFIG,
                       {"width": 1080, "height": 1920, "fps": 30, "crf": 18}, {"samples": 32}, created)
    return {**job, **changes}


def test_new_job_is_queued_with_what_the_narration_and_render_need():
    job = make()
    assert job["id"] == "a" and job["topic"] == {"id": "a", "scenes": []} and job["config"] == CONFIG
    assert job["status"] == jobs.QUEUED and job["attempts"] == 0 and job["clip"] is None
    assert job["video"] == {"width": 1080, "height": 1920, "fps": 30}      # only what Blender needs
    assert job["scene"] == "renderer/blender/scenes/a.py" and job["commit"] == "abc123"
    assert job["created"] == "2026-12-16T10:00:00+00:00"
    assert job["timeline"] is None                                         # it comes with the narration


def test_narrated_adds_the_timeline_and_frame_count_follows_it():
    job = jobs.narrated(make(), {"total": 2.5, "scenes": []})
    assert job["timeline"]["total"] == 2.5 and make()["timeline"] is None
    assert jobs.frame_count(job) == 75


def test_narration_config_takes_the_blender_settings_over_the_channel_ones():
    cfg = {"voice": {"engine": "kokoro", "tail": 0.3}, "align": {"enabled": True}, "shots": {"cut_lead": 0.1},
           "music": {"gain": 1}, "blender": {"narration": {"voice": {"engine": "chatterbox"}}}}
    assert jobs.narration_config(cfg) == {"voice": {"engine": "chatterbox", "tail": 0.3},
                                          "align": {"enabled": True}, "shots": {"cut_lead": 0.1}}
    assert cfg["voice"]["engine"] == "kokoro"


def test_blender_jobs_narrate_with_chatterbox_and_the_rest_with_kokoro(cfg):
    assert cfg["voice"]["engine"] == "kokoro"
    assert jobs.narration_config(cfg.data)["voice"]["engine"] == "chatterbox"


def test_branch_paths():
    assert jobs.job_file(B, "a") == "jobs/a.json"
    assert jobs.clip_file(B, "a") == "a/blender.mp4"
    assert jobs.narration_file(B, "a") == "a/narration.flac"       # beside the clip it was timed to
    assert jobs.timeline_file(B, "a") == "a/timeline.json"


def test_pick_takes_the_oldest_queued_job():
    old, new = make("new", T0 + HOUR), make("old", T0)
    assert jobs.pick([old, new], T0 + 2 * HOUR, "pc", HOUR, 3)["id"] == "old"


def test_pick_none_when_nothing_is_takeable():
    done = make(status=jobs.RENDERED)
    assert jobs.pick([done], T0, "pc", HOUR, 3) is None
    assert jobs.pick([], T0, "pc", HOUR, 3) is None


def test_a_fresh_claim_of_another_worker_is_left_alone():
    job = jobs.claim(make(), "other", T0)
    assert not jobs.takeable(job, T0 + HOUR / 2, "pc", HOUR, 3)


def test_a_stale_claim_is_retried():
    job = jobs.claim(make(), "other", T0)
    assert jobs.takeable(job, T0 + 2 * HOUR, "pc", HOUR, 3)


def test_an_idle_worker_retakes_its_own_claim_at_once():
    """It renders one job at a time: if it is picking, its own claim died with a restart."""
    job = jobs.claim(make(), "pc", T0)
    assert jobs.takeable(job, T0 + timedelta(minutes=1), "pc", HOUR, 3)


def test_attempts_run_out():
    job = make()
    for _ in range(3):
        job = jobs.claim(job, "pc", T0)
    assert job["attempts"] == 3
    assert not jobs.takeable(job, T0 + 2 * HOUR, "pc", HOUR, 3)
    assert jobs.abandoned(job, T0 + 2 * HOUR, "pc", HOUR, 3)


def test_a_live_claim_is_not_abandoned():
    job = jobs.claim(make(attempts=2), "other", T0)
    assert not jobs.abandoned(job, T0 + HOUR / 2, "pc", HOUR, 3)
    assert not jobs.abandoned(jobs.claim(make(), "other", T0), T0 + 2 * HOUR, "pc", HOUR, 3)


def test_claim_records_worker_time_and_attempt():
    job = jobs.claim(make(error="old"), "pc", T0)
    assert (job["status"], job["worker"], job["attempts"], job["error"]) == (jobs.CLAIMED, "pc", 1, None)
    assert jobs.parse(job["claimed_at"]) == T0


def test_rendered_keeps_the_clip_commit():
    job = jobs.rendered(jobs.claim(make(), "pc", T0), T0 + HOUR, "a/blender.mp4", "f00d", 1234.56)
    assert job["status"] == jobs.RENDERED
    assert job["clip"] == {"path": "a/blender.mp4", "ref": "f00d", "render_seconds": 1234.6}


@pytest.mark.parametrize("attempts, status", [(1, jobs.QUEUED), (2, jobs.QUEUED), (3, jobs.FAILED)])
def test_a_failed_render_is_requeued_until_its_last_attempt(attempts, status):
    job = jobs.failed(make(status=jobs.CLAIMED, attempts=attempts), T0, "boom", 3)
    assert job["status"] == status and job["error"] == "boom"


def test_composing_marks_the_job_taken_by_ci():
    job = jobs.composing(make(status=jobs.RENDERED), T0)
    assert job["status"] == jobs.COMPOSING and job["composed_at"] == jobs.stamp(T0)


def test_state_changes_do_not_mutate_the_job():
    job = make()
    jobs.claim(job, "pc", T0)
    assert job["status"] == jobs.QUEUED and job["attempts"] == 0

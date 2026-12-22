import numpy as np
import pytest

from pipeline.fidelity import Loudness, compare, score, tokens, verdict


@pytest.fixture
def check(cfg):
    return cfg["voice"]["fidelity"]


def keys(text, check):
    return [t.key for t in tokens(text.split(), check["symbols"])]


def spread(text, start=0.0, step=0.3):
    """The words of text heard one after another, step seconds each."""
    return [(w, start + i * step, start + (i + 1) * step) for i, w in enumerate(text.split())]


def everywhere(t0, t1):
    """All of the clip is speech."""
    return t1 - t0


def run(text, heard, check, voiced=everywhere, duration=None):
    duration = duration if duration is not None else (heard[-1][2] if heard else 1.0)
    result = compare(text, heard, duration, voiced, check)
    return result, verdict(result, check)


# ---- tokens ----

@pytest.mark.parametrize("script, heard", [
    ("24 centimeters", "twenty-four centimeters"),
    ("1883", "eighteen eighty-three"),
    ("1,883", "1883"),
    ("2025", "twenty twenty-five"),
    ("3.5", "three point five"),
    ("2.5 million", "2,500,000"),
    ("2.5 million", "two point five million"),
    ("1,200", "one thousand two hundred"),
    ("100", "a hundred"),
    ("50%", "fifty percent"),
    ("$5", "five dollars"),
    ("1 billion dollars", "$1 billion"),
    ("2", "second"),
    ("30", "thirtieth"),
    ("21st", "twenty-first"),
])
def test_numbers_match_in_digits_or_words(script, heard, check):
    assert keys(script, check)[-1:] == keys(heard, check)[-1:]
    assert len(keys(script, check)) <= len(keys(heard, check))


def test_a_symbol_is_read_after_the_whole_number(check):
    assert keys("$1 billion a day, 50% of it", check) == ["#1000000000", "dollars", "a", "day", "#50", "percent",
                                                          "of", "it"]


def test_and_is_never_part_of_a_number(check):
    assert keys("two and three", check) == ["#2", "and", "#3"]


def test_close_numbers_stay_different(check):
    assert keys("1883", check) != keys("1882", check)


def test_tokens_drop_case_punctuation_and_split_hyphens(check):
    assert keys("Well-known, “It’s”", check) == ["well", "known", "its"]


def test_heard_tokens_keep_the_span_of_their_words(check):
    toks = tokens(["about", "twenty-four", "hours"], check["symbols"], [(0, 0.3), (0.3, 0.9), (0.9, 1.2)])
    assert [(t.key, t.t0, t.t1) for t in toks] == [("about", 0, 0.3), ("#24", 0.3, 0.9), ("hours", 0.9, 1.2)]
    split = tokens(["twenty", "four"], check["symbols"], [(0, 0.4), (0.4, 0.8)])
    assert [(t.key, t.t0, t.t1) for t in split] == [("#24", 0, 0.8)]


# ---- comparison ----

def test_the_script_heard_as_written_passes(check):
    result, reasons = run("Watch the pitch. It breaks late.", spread("Watch the pitch. It breaks late."), check)
    assert reasons == [] and result.matched == result.words == 6


def test_a_spoken_inserted_and_fails(check):
    # the worker's Chatterbox test: "Watch the pitch. It breaks late." heard with an "and"
    heard = spread("Watch the pitch, and it breaks late")
    result, reasons = run("Watch the pitch. It breaks late.", heard, check)
    assert result.extra == ["and"] and result.matched == 6
    assert reasons == ["extra words: and"]


def test_an_inserted_and_in_silence_is_recogniser_noise(check):
    heard = spread("Watch the pitch, and it breaks late")
    and_span = (heard[3][1], heard[3][2])

    def silent_and(t0, t1):
        return 0.0 if (t0, t1) == and_span else t1 - t0

    result, reasons = run("Watch the pitch. It breaks late.", heard, check, voiced=silent_and)
    assert reasons == [] and result.noise == ["and"] and result.extra == []


def test_extra_function_words_are_allowed_up_to_the_limit(check):
    allowed = {**check, "max_extra_function_words": 1}
    result, reasons = run("Watch the pitch. It breaks late.", spread("Watch the pitch, and it breaks late"), allowed)
    assert result.extra == ["and"] and reasons == []


def test_a_dropped_word_with_no_room_is_missing(check):
    heard = spread("Watch the pitch. It late.")
    result, reasons = run("Watch the pitch. It breaks late.", heard, check)
    assert result.missing == ["breaks"] and reasons[0] == "missing words: breaks"


def test_a_word_the_recogniser_missed_has_room_in_the_audio(check):
    heard = [("Watch", 0.0, 0.3), ("the", 0.3, 0.4), ("pitch.", 0.4, 0.8), ("It", 0.8, 0.9),
             ("late.", 1.4, 1.8)]                     # "breaks" was said in 0.9 .. 1.4, not heard
    result, reasons = run("Watch the pitch. It breaks late.", heard, check)
    assert result.unheard == ["breaks"] and result.missing == [] and reasons == []


def test_one_dropped_function_word_is_tolerated_two_are_not(check):
    one, one_reasons = run("Watch the pitch. It breaks late.", spread("Watch pitch. It breaks late."), check)
    assert one.missing == ["the"] and one_reasons == []
    two, two_reasons = run("Watch the pitch and it breaks late.", spread("Watch pitch it breaks late."), check)
    assert two.missing == ["the", "and"] and "missing words: the and" in two_reasons


def test_a_dropped_word_at_the_end_uses_the_clip_end(check):
    heard = spread("It breaks")
    gone, _ = run("It breaks late.", heard, check, duration=0.6)
    said, _ = run("It breaks late.", heard, check, duration=1.0)
    assert gone.missing == ["late."] and said.unheard == ["late."]


def test_homophones_and_spelling_count_as_the_script_word(check):
    result, reasons = run("Their curve breaks too late.", spread("There curve brakes to late"), check)
    assert reasons == [] and result.matched == result.words


def test_contractions_match_written_out(check):
    for heard in ("It's late.", "It’s late.", "It is late.", "its late"):
        assert run("It's late.", spread(heard), check)[1] == [], heard
    assert run("They can't hit it.", spread("They cannot hit it."), check)[1] == []


def test_numbers_heard_in_words_match_digits(check):
    script = "In 1883, the wave rose 30 meters, 3.5 times 50% higher."
    heard = spread("In eighteen eighty-three the wave rose thirty meters, three point five times fifty percent higher")
    result, reasons = run(script, heard, check)
    assert reasons == [] and result.matched == result.words


def test_a_wrong_number_is_not_the_script(check):
    result, reasons = run("The wave rose 30 meters that night.", spread("The wave rose 13 meters that night."), check)
    assert result.misheard == [("30", "13")] and result.matched == 6
    assert reasons == ["wrong numbers: 13 for 30"]


def test_a_word_misheard_as_two_is_not_extra_speech(check):
    result, reasons = run("The stirrup pushes on a window.", spread("The steer up pushes on a window."), check)
    assert result.extra == [] and result.misheard == [("stirrup", "steer up")] and reasons == []


def test_a_word_misheard_as_a_close_word_and_another_is_not_extra_speech(check):
    result, reasons = run("Folded into a speck.", spread("Fold it into a spec."), check)
    assert result.extra == [] and result.misheard == [("Folded", "Fold it")] and reasons == []


def test_a_symbol_the_recogniser_adds_to_a_number_is_noise(check):
    result, reasons = run("Ports lose over 10 billion.", spread("Ports lose over $10 billion."), check)
    assert result.extra == [] and result.noise == ["$10"] and reasons == []


def test_sound_tags_are_not_words(check):
    for tag in ("[BUZZER]", "(buzzer buzzes)"):
        result, reasons = run("Then it pulled the plug.", spread(f"Then it pulled the plug. {tag}"), check)
        assert result.extra == [] and reasons == [], tag


def test_hyphenated_and_compound_words_match(check):
    for heard in ("A well known base ball", "A well-known baseball", "A wellknown baseball"):
        assert run("A well-known baseball", spread(heard), check)[1] == [], heard


def test_too_few_script_words_heard_fails(check):
    result, reasons = run("The ball spins fast toward home plate", spread("A cat sings past a bowl tonight"),
                          check)
    assert result.ratio < check["min_match_ratio"]
    assert any(r.startswith("only") for r in reasons)


def test_nothing_heard_fails(check):
    result, reasons = run("It breaks late.", [], check, voiced=lambda a, b: 0.0, duration=1.0)
    assert result.missing == ["It", "breaks", "late."] and reasons


def test_score_prefers_passing_then_fewer_changes(check):
    good = compare("It breaks late.", spread("It breaks late."), 0.9, everywhere, check)
    extra = compare("It breaks late.", spread("It and breaks late."), 1.2, everywhere, check)
    worse = compare("It breaks late.", spread("It and so breaks late."), 1.5, everywhere, check)
    assert sorted([worse, good, extra], key=lambda c: score(c, check), reverse=True) == [good, extra, worse]


def test_summary_lists_what_differs(check):
    result, _ = run("Watch the pitch. It breaks late.", spread("Watch the pitch, and it breaks late"), check)
    assert result.summary() == "heard 6/6 words; extra: and"


# ---- loudness ----

def test_loudness_counts_voiced_seconds(check):
    rate = 1000
    audio = np.concatenate([np.zeros(500), np.ones(300) * 0.5, np.full(200, 1e-4)]).astype(np.float32)
    voiced = Loudness(audio, rate, check)
    assert voiced(0.0, 0.5) == 0.0
    assert voiced(0.4, 0.9) == pytest.approx(0.3)
    assert voiced(0.8, 1.0) == 0.0                     # far quieter than speech
    assert voiced(0.0, 5.0) == pytest.approx(0.3)


def test_loudness_of_silence_is_zero(check):
    assert Loudness(np.zeros(1000, dtype=np.float32), 1000, check)(0.0, 1.0) == 0.0

from conftest import PROJECT

from incident_copilot import evals
from incident_copilot.retrieval import RunbookIndex, tokenize


def test_camel_case_alert_names_are_split():
    assert set(tokenize("KubePodCrashLooping")) == {"kubepodcrashlooping", "kube", "pod", "crash", "looping"}


def test_plurals_match_singulars():
    assert tokenize("certificates") == tokenize("certificate")


def test_results_are_ranked_and_limited(books):
    results = RunbookIndex(books).search("container OOMKilled memory limit", top_k=2, min_score=0)
    assert len(results) == 2
    assert results[0].runbook_id == "pod-out-of-memory"
    assert results[0].score > results[1].score


def test_unrelated_text_finds_nothing(books):
    assert RunbookIndex(books).search("Site-to-site tunnel to the Chicago office is down") == []


def test_repeating_a_word_does_not_change_the_ranking(books):
    """Otherwise anyone who can write alert text could steer the search."""
    index = RunbookIndex(books)
    assert index.search("disk full") == index.search("disk disk disk disk full")


def test_quality_on_held_out_alerts(books):
    """The gate. A runbook edit that makes search worse fails here."""
    cases = [c for c in evals.load_cases(PROJECT / "evals/alerts.jsonl") if c.split == "test"]
    scores = evals.score(RunbookIndex(books), cases)
    assert scores.hit_at_1 >= 0.95, scores.misses
    assert scores.abstain >= 0.80, scores.misses


def test_eval_splits_do_not_overlap():
    cases = evals.load_cases(PROJECT / "evals/alerts.jsonl")
    text = {split: {c.alert.search_text() for c in cases if c.split == split} for split in ("dev", "test")}
    assert not text["dev"] & text["test"]

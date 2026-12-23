"""Properties of ranking metrics across retrieval orders and cutoffs."""

from hypothesis import given
from hypothesis import strategies as st

from ir_eval.metrics.ranking import (
    average_precision,
    hit_at_k,
    ndcg_at_k,
    precision_at_k,
    reciprocal_rank,
)

# A shared pool allows both overlaps with the relevant set and repeated results.
doc_ids = st.sampled_from(tuple("abcdefghij"))
rankings = st.lists(doc_ids, max_size=20)
relevant_sets = st.sets(doc_ids)
cutoffs = st.integers(min_value=1, max_value=20)
grades = st.dictionaries(doc_ids, st.integers(min_value=0, max_value=4))


@given(rankings, relevant_sets)
def test_reciprocal_rank_bounds(retrieved: list[str], relevant: set[str]) -> None:
    score = reciprocal_rank(retrieved, relevant)
    assert 0.0 <= score <= 1.0
    assert (score > 0) == hit_at_k(retrieved, relevant)


@given(rankings, relevant_sets, cutoffs)
def test_hit_persists_at_larger_cutoffs(retrieved: list[str], relevant: set[str], k: int) -> None:
    if hit_at_k(retrieved, relevant, k):
        assert hit_at_k(retrieved, relevant, k + 1)


@given(rankings, relevant_sets, cutoffs)
def test_precision_counts_distinct_hits(retrieved: list[str], relevant: set[str], k: int) -> None:
    top = retrieved[:k]
    expected = len(set(top) & relevant) / len(top) if top else 0.0
    assert precision_at_k(retrieved, relevant, k) == expected
    assert precision_at_k(retrieved, relevant, len(retrieved) + k) == precision_at_k(
        retrieved, relevant
    )


@given(rankings, relevant_sets)
def test_average_precision_bounds(retrieved: list[str], relevant: set[str]) -> None:
    assert 0.0 <= average_precision(retrieved, relevant) <= 1.0


@given(rankings, grades, cutoffs)
def test_ndcg_bounds(retrieved: list[str], scores: dict[str, int], k: int) -> None:
    relevant = set(scores)
    assert 0.0 <= ndcg_at_k(retrieved, relevant, k) <= 1.0
    assert 0.0 <= ndcg_at_k(retrieved, relevant, k, scores) <= 1.0


@given(grades, cutoffs)
def test_ideal_ndcg(scores: dict[str, int], k: int) -> None:
    ideal = sorted(scores, key=scores.__getitem__, reverse=True)
    expected = 1.0 if any(scores.values()) else 0.0
    assert ndcg_at_k(ideal, set(scores), k, scores) == expected


@given(grades, cutoffs)
def test_promoting_a_higher_grade_cannot_reduce_ndcg(scores: dict[str, int], k: int) -> None:
    retrieved = list(scores)
    baseline = ndcg_at_k(retrieved, set(scores), k, scores)
    for i in range(1, len(retrieved)):
        if scores[retrieved[i]] > scores[retrieved[i - 1]]:
            swapped = retrieved.copy()
            swapped[i - 1], swapped[i] = swapped[i], swapped[i - 1]
            assert ndcg_at_k(swapped, set(scores), k, scores) >= baseline


def test_repeat_uses_a_rank_without_earning_another_hit() -> None:
    repeated = ["a", "a", "b"]
    with_miss = ["a", "x", "b"]
    relevant = {"a", "b"}
    scores = {"a": 3, "b": 1}
    assert average_precision(repeated, relevant) == average_precision(with_miss, relevant)
    assert precision_at_k(repeated, relevant, 2) == 0.5
    assert ndcg_at_k(repeated, relevant, 3) == ndcg_at_k(with_miss, relevant, 3)
    assert ndcg_at_k(repeated, relevant, 3, scores) == ndcg_at_k(with_miss, relevant, 3, scores)


def test_ndcg_ignores_grades_for_documents_outside_the_relevant_set() -> None:
    retrieved = ["unjudged", "relevant"]
    relevant = {"relevant"}
    assert ndcg_at_k(retrieved, relevant, 2, {"unjudged": 4, "relevant": 1}) == ndcg_at_k(
        retrieved, relevant, 2, {"relevant": 1}
    )

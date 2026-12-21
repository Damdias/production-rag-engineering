import pytest

from evaluate import recall_at_k, reciprocal_rank


def test_full_recall():
    assert (
        recall_at_k(
            ["D01", "D02"],
            ["D03", "D01", "D02"],
        )
        == 1.0
    )


def test_partial_recall():
    assert (
        recall_at_k(
            ["D01", "D02"],
            ["D01", "D03"],
        )
        == 0.5
    )


def test_no_relevant_document_retrieved():
    assert (
        recall_at_k(
            ["D01"],
            ["D02", "D03"],
        )
        == 0.0
    )


def test_duplicate_results_do_not_inflate_recall():
    assert (
        recall_at_k(
            ["D01", "D02"],
            ["D01", "D01"],
        )
        == 0.5
    )


def test_reciprocal_rank_first_position():
    assert (
        reciprocal_rank(
            ["D01"],
            ["D01", "D02"],
        )
        == 1.0
    )


def test_reciprocal_rank_second_position():
    assert (
        reciprocal_rank(
            ["D01"],
            ["D02", "D01"],
        )
        == 0.5
    )


def test_reciprocal_rank_missing():
    assert (
        reciprocal_rank(
            ["D01"],
            ["D02"],
        )
        == 0.0
    )


@pytest.mark.parametrize(
    "metric",
    [recall_at_k, reciprocal_rank],
)
def test_unanswerable_question(metric):
    assert metric([], ["D01"]) is None

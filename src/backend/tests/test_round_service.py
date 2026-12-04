import pytest

from services.round_service import validate_total_scores
from models import MAX_TOTAL_SCORE, Round


def make_round(
    p1_primary=0,
    p2_primary=0,
    p1_secondary=0,
    p2_secondary=0,
):
    return Round(
        primary_score_player_one=p1_primary,
        primary_score_player_two=p2_primary,
        secondary_score_player_one=p1_secondary,
        secondary_score_player_two=p2_secondary,
    )


# --- existing tests ---


def test_validate_total_scores_valid():
    rounds = [
        make_round(p1_primary=10),
        make_round(p1_primary=10),
        make_round(p1_primary=10),
    ]

    validate_total_scores(rounds)


def test_validate_total_scores_at_maximum():
    rounds = [
        make_round(p1_primary=15),
        make_round(p1_primary=15),
        make_round(p1_primary=15),
    ]

    validate_total_scores(rounds)


def test_validate_total_scores_above_maximum():
    rounds = [
        make_round(p1_primary=15),
        make_round(p1_primary=15),
        make_round(p1_primary=15),
        make_round(p1_primary=1),
    ]

    with pytest.raises(ValueError):
        validate_total_scores(rounds)


# --- empty and boundary cases ---


def test_validate_total_scores_empty_list():
    validate_total_scores([])


def test_validate_total_scores_single_round_zero():
    rounds = [make_round()]
    validate_total_scores(rounds)


def test_validate_total_scores_exactly_max_all_fields():
    """All four score fields at exactly MAX_TOTAL_SCORE should pass."""
    rounds = [
        make_round(p1_primary=15, p2_primary=15, p1_secondary=15, p2_secondary=15),
        make_round(p1_primary=15, p2_primary=15, p1_secondary=15, p2_secondary=15),
        make_round(p1_primary=15, p2_primary=15, p1_secondary=15, p2_secondary=15),
    ]
    validate_total_scores(rounds)


# --- per-field overflow tests ---


def test_validate_total_scores_p2_primary_above_maximum():
    rounds = [
        make_round(p2_primary=15),
        make_round(p2_primary=15),
        make_round(p2_primary=15),
        make_round(p2_primary=1),
    ]
    with pytest.raises(ValueError, match="primary_score_player_two"):
        validate_total_scores(rounds)


def _make_round_bypass_validation(
    p1_primary=0,
    p2_primary=0,
    p1_secondary=0,
    p2_secondary=0,
) -> Round:
    """Create a Round bypassing per-field validation (for testing total-score logic)."""
    return Round.model_construct(
        primary_score_player_one=p1_primary,
        primary_score_player_two=p2_primary,
        secondary_score_player_one=p1_secondary,
        secondary_score_player_two=p2_secondary,
    )


def test_validate_total_scores_p1_secondary_above_maximum():
    rounds = [
        _make_round_bypass_validation(p1_secondary=15),
        _make_round_bypass_validation(p1_secondary=15),
        _make_round_bypass_validation(p1_secondary=15),
        _make_round_bypass_validation(p1_secondary=1),
    ]
    with pytest.raises(ValueError, match="secondary_score_player_one"):
        validate_total_scores(rounds)


def test_validate_total_scores_p2_secondary_above_maximum():
    rounds = [
        _make_round_bypass_validation(p2_secondary=15),
        _make_round_bypass_validation(p2_secondary=15),
        _make_round_bypass_validation(p2_secondary=15),
        _make_round_bypass_validation(p2_secondary=1),
    ]
    with pytest.raises(ValueError, match="secondary_score_player_two"):
        validate_total_scores(rounds)


def test_validate_total_scores_error_message_contains_field_and_limit():
    rounds = [
        _make_round_bypass_validation(p1_primary=15),
        _make_round_bypass_validation(p1_primary=15),
        _make_round_bypass_validation(p1_primary=15),
        _make_round_bypass_validation(p1_primary=1),
    ]
    with pytest.raises(ValueError, match=rf"primary_score_player_one cannot exceed {MAX_TOTAL_SCORE}"):
        validate_total_scores(rounds)


# --- mixed scenarios ---


def test_validate_total_scores_mixed_fields_under_max():
    """Different fields contributing different amounts, all under the cap."""
    rounds = [
        make_round(p1_primary=10, p2_secondary=5),
        make_round(p1_primary=10, p1_secondary=10),
        make_round(p2_primary=10, p2_secondary=10),
    ]
    validate_total_scores(rounds)


def test_validate_total_scores_one_field_over_others_under():
    """Only one field exceeds the cap; the rest are fine."""
    rounds = [
        make_round(p1_primary=15, p2_primary=10, p1_secondary=10, p2_secondary=10),
        make_round(p1_primary=15, p2_primary=10, p1_secondary=10, p2_secondary=10),
        make_round(p1_primary=15, p2_primary=10, p1_secondary=10, p2_secondary=10),
        make_round(p1_primary=1, p2_primary=0, p1_secondary=0, p2_secondary=0),
    ]
    with pytest.raises(ValueError, match="primary_score_player_one"):
        validate_total_scores(rounds)
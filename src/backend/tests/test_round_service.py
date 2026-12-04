import pytest

from services.round_service import validate_total_scores, MAX_TOTAL_SCORE
from models import Round  # use your actual import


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
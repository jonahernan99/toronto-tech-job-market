import random
from statistics import median

import pytest
from conftest import row, write_month

from jobmarket.database import build_database
from jobmarket.uncertainty import MIN_SALARIES, family_gaps, hub_gaps, median_gap_interval


def test_a_clear_gap_excludes_zero_and_contains_the_observed_gap():
    first = [100_000 + 500 * i for i in range(40)]
    second = [70_000 + 500 * i for i in range(40)]
    low, high = median_gap_interval(first, second)
    assert 0 < low < median(first) - median(second) < high


def test_swapping_the_groups_mirrors_the_interval():
    first = [80_000 + 1_000 * i for i in range(30)]
    second = [82_000 + 700 * i for i in range(45)]
    low, high = median_gap_interval(first, second)
    mirrored_low, mirrored_high = median_gap_interval(second, first)
    assert low == pytest.approx(-mirrored_high, abs=1_500)
    assert high == pytest.approx(-mirrored_low, abs=1_500)


def test_the_interval_is_reproducible_and_narrows_with_more_data():
    rng = random.Random(1)
    small = [rng.gauss(90_000, 20_000) for _ in range(25)]
    large = [rng.gauss(90_000, 20_000) for _ in range(900)]
    narrow = median_gap_interval(large, large, resamples=500)
    wide = median_gap_interval(small, small, resamples=500)
    assert narrow == median_gap_interval(large, large, resamples=500)
    assert narrow[1] - narrow[0] < (wide[1] - wide[0]) / 2


def test_about_95_percent_of_intervals_cover_the_true_gap():
    """Simulated groups with the shape of salaries and a known gap of $8,000."""
    rng = random.Random(7)
    trials, covered = 200, 0
    for trial in range(trials):
        first = [98_000 * rng.lognormvariate(0, 0.3) for _ in range(60)]
        second = [90_000 * rng.lognormvariate(0, 0.3) for _ in range(120)]
        low, high = median_gap_interval(first, second, resamples=300, seed=trial)
        covered += low <= 8_000 <= high
    assert 0.90 <= covered / trials <= 0.99


def test_an_empty_group_is_an_error():
    with pytest.raises(ValueError, match="at least one value"):
        median_gap_interval([], [1.0])


def _posting(number, region, salary, **kwargs):
    text = str(salary)
    return row(str(number), region=region, per="Year", low=text, high=text, **kwargs)


@pytest.fixture
def con(tmp_path):
    rows = []
    for i in range(20):
        rows.append(_posting(f"t{i}", "Toronto Region", 100_000 + 100 * i))
        rows.append(_posting(f"o{i}", "Ottawa Region", 80_000 + 100 * i))
        # Job board postings are left out, whatever they pay.
        rows.append(_posting(f"x{i}", "Ottawa Region", 200_000 + 100 * i, external="1"))
    rows += [_posting(f"s{i}", "Toronto Region", 90_000 + i, noc="21220") for i in range(3)]
    return build_database([write_month(tmp_path / "2026-10.csv", rows)])


def test_family_gaps_use_direct_salaries_and_flag_small_groups(con):
    table = family_gaps(con)
    software, security = (dict(zip(table.columns, r, strict=True)) for r in table.rows)
    assert software["family"] == "Software"
    assert (software["toronto_salaries"], software["rest_salaries"]) == (20, 20)
    assert software["gap"] == 20_000
    assert software["interval_low"] <= 20_000 <= software["interval_high"]
    assert software["toronto_is"] == "higher"
    assert security["toronto_salaries"] < MIN_SALARIES
    assert security["gap"] is None and security["toronto_is"] == "too few salaries"


def test_hub_gaps_are_measured_from_toronto(con):
    table = hub_gaps(con)
    ((region, count, toronto, gap, *_, reading),) = table.rows
    assert (region, count, toronto) == ("Ottawa Region", 20, 23)
    assert gap < 0 and reading == "lower"

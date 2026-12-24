"""Level changes in monthly counts, on series whose steps are known."""

import itertools
import random

import pytest

from jobmarket.breaks import _error, bic, find_breaks, is_stable, optimal_breaks

# A little month-to-month noise, the same every run.
WOBBLE = [1.00, 1.03, 0.97, 1.02, 0.98, 1.01, 0.99, 1.04, 0.96, 1.00, 1.02, 0.98]


def series(*levels: tuple[float, int]) -> list[float]:
    """``(level, months)`` pieces joined, each month nudged by WOBBLE."""
    values = [level for level, months in levels for _ in range(months)]
    return [value * WOBBLE[i % len(WOBBLE)] for i, value in enumerate(values)]


def test_a_flat_series_has_no_breaks():
    assert find_breaks(series((700, 36))) == []


def test_a_single_drop_is_found_at_its_month_with_its_levels():
    (found,) = find_breaks(series((700, 20), (420, 16)))
    assert found.index == 20
    assert found.low == found.high == 20
    assert found.before == pytest.approx(700, rel=0.02)
    assert found.after == pytest.approx(420, rel=0.02)
    assert found.change_pct == pytest.approx(-40, abs=1.5)


def test_two_steps_are_both_found():
    found = find_breaks(series((750, 22), (350, 10), (225, 14)))
    assert [b.index for b in found] == [22, 32]


def test_steps_are_judged_in_proportion_so_small_series_count_too():
    big = find_breaks(series((7000, 18), (3500, 18)))
    small = find_breaks(series((70, 18), (35, 18)))
    assert [b.index for b in big] == [b.index for b in small] == [18]


def test_a_single_odd_month_is_not_a_level():
    # A 30% dip in one month, as direct TEER 0 postings had in June 2024.
    values = series((700, 36))
    values[17] = 490
    assert find_breaks(values) == []


def test_a_clear_step_is_stable_whatever_the_shortest_stretch():
    values = series((700, 20), (420, 16))
    (found,) = find_breaks(values)
    assert is_stable(values, found)


def test_a_short_blip_is_a_break_only_when_short_stretches_are_allowed():
    values = series((700, 16), (450, 3), (700, 17))
    found = find_breaks(values)
    assert [b.index for b in found] == [16, 19]
    assert not any(is_stable(values, b) for b in found)


def test_a_gradual_slide_gets_a_wide_likely_range():
    values = [800 - 10 * i for i in range(36)]
    found = find_breaks([v * WOBBLE[i % 12] for i, v in enumerate(values)], max_breaks=1)
    if found:
        (only,) = found
        assert only.high - only.low >= 2


def test_optimal_breaks_match_a_search_over_every_split():
    rng = random.Random(3)
    values = [rng.gauss(0, 1) + (2 if i > 9 else 0) for i in range(16)]
    for breaks in (1, 2, 3):
        best = min(
            (
                list(split)
                for split in itertools.combinations(range(3, 14), breaks)
                if all(b - a >= 3 for a, b in zip((0, *split), (*split, 16), strict=True))
            ),
            key=lambda split: _error(values, split),
        )
        assert optimal_breaks(values, breaks) == best


def test_more_breaks_always_fit_at_least_as_well_but_bic_charges_for_them():
    values = series((700, 36))
    errors = [_error(values, optimal_breaks(values, k)) for k in range(4)]
    assert errors == sorted(errors, reverse=True)
    assert bic(values, []) < bic(values, optimal_breaks(values, 3))


def test_counts_must_be_positive():
    with pytest.raises(ValueError, match="positive"):
        find_breaks([5, 0, 5, 5, 5, 5])


def test_too_short_for_the_breaks_asked():
    with pytest.raises(ValueError, match="cannot hold"):
        optimal_breaks([1.0] * 5, 1)

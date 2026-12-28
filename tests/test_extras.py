import math
import random

import pytest

from mathbot.extras import (
    ExtraMathError,
    bmi,
    convert_base,
    convert_units,
    factorize_text,
    flip_coin,
    interest,
    is_prime,
    percent_of,
    prime_factors,
    roll_dice,
    solve_quadratic,
    summarize_numbers,
)


@pytest.mark.parametrize(
    ("n", "expected"),
    [(2, True), (3, True), (97, True), (1, False), (0, False), (4, False), (561, False), (7919, True)],
)
def test_is_prime(n: int, expected: bool) -> None:
    assert is_prime(n) is expected


def test_prime_factors_and_text() -> None:
    assert prime_factors(360) == [(2, 3), (3, 2), (5, 1)]
    assert prime_factors(1) == []
    assert factorize_text(360) == "360 = 2^3 × 3^2 × 5"
    assert factorize_text(97) == "97 is prime"
    assert factorize_text(1) == "1 has no prime factors"
    with pytest.raises(ExtraMathError):
        prime_factors(0)


def test_quadratic_cases() -> None:
    two = solve_quadratic(1, -3, 2)
    assert two.kind == "two real roots" and sorted(two.roots) == [1, 2]
    one = solve_quadratic(1, -2, 1)
    assert one.kind == "one repeated real root" and one.roots == (1,)
    complex_case = solve_quadratic(1, 0, 1)
    assert complex_case.kind == "two complex roots"
    assert complex_case.roots[0].imag == pytest.approx(1)
    with pytest.raises(ExtraMathError):
        solve_quadratic(0, 1, 1)


def test_percent() -> None:
    assert percent_of(15, 200) == 30
    assert percent_of(0, 10) == 0


@pytest.mark.parametrize(
    ("value", "src", "dst", "expected"),
    [
        (5, "km", "mi", 3.1068559611866697),
        (100, "c", "f", 212.0),
        (212, "f", "c", 100.0),
        (0, "c", "k", 273.15),
        (1, "gb", "mb", 1024.0),
        (1, "tb", "gb", 1024.0),
        (1, "h", "min", 60.0),
        (1, "kg", "g", 1000.0),
        (36, "km/h", "m/s", 10.0),
        (1, "m", "cm", 100.0),
    ],
)
def test_convert_units(value: float, src: str, dst: str, expected: float) -> None:
    result, _out_src, out_dst = convert_units(value, src, dst)
    assert math.isclose(result, expected, rel_tol=1e-9)
    assert out_dst in dst


def test_convert_units_rejects_incompatible() -> None:
    with pytest.raises(ExtraMathError):
        convert_units(1, "kg", "km")


@pytest.mark.parametrize(
    ("value", "from_base", "to_base", "expected"),
    [
        ("255", 10, 16, "ff"),
        ("ff", 16, 10, "255"),
        ("1010", 2, 10, "10"),
        ("-101", 2, 10, "-5"),
        ("0", 10, 2, "0"),
        ("z", 36, 10, "35"),
    ],
)
def test_convert_base(value: str, from_base: int, to_base: int, expected: str) -> None:
    assert convert_base(value, from_base, to_base) == expected


def test_convert_base_errors() -> None:
    with pytest.raises(ExtraMathError):
        convert_base("2", 2, 10)
    with pytest.raises(ExtraMathError):
        convert_base("10", 1, 10)


def test_summarize_numbers() -> None:
    summary = summarize_numbers([2, 4, 4, 4, 5, 5, 7, 9])
    assert summary["count"] == 8 and summary["sum"] == 40
    assert summary["mean"] == 5 and summary["median"] == 4.5
    assert summary["min"] == 2 and summary["max"] == 9 and summary["range"] == 7
    assert summary["stdev"] == pytest.approx(2.0)
    with pytest.raises(ExtraMathError):
        summarize_numbers([])


def test_bmi_categories() -> None:
    assert bmi(70, 175)[1] == "normal"
    assert bmi(50, 175)[1] == "underweight"
    assert bmi(80, 175)[1] == "overweight"
    assert bmi(100, 175)[1] == "obese"
    with pytest.raises(ExtraMathError):
        bmi(0, 175)


def test_interest() -> None:
    simple, compound = interest(1000, 10, 2)
    assert simple == 200 and compound == pytest.approx(210)
    assert interest(1000, 0, 5) == (0, 0)
    with pytest.raises(ExtraMathError):
        interest(-1, 5, 2)


def test_dice_and_coin_are_reproducible_with_rng() -> None:
    rolls = roll_dice(3, 6, random.Random(7))
    assert len(rolls) == 3 and all(1 <= r <= 6 for r in rolls)
    assert roll_dice(2, 6, random.Random(7)) == roll_dice(2, 6, random.Random(7))
    assert flip_coin(random.Random(1)) in {"Heads", "Tails"}
    with pytest.raises(ExtraMathError):
        roll_dice(0, 6)
    with pytest.raises(ExtraMathError):
        roll_dice(1, 1)

"""Extra math helpers behind the bot's slash commands.

Everything here is pure and deterministic except the dice/coin helpers, which
accept an optional :class:`random.Random` for reproducible tests.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass


class ExtraMathError(ValueError):
    """Raised when a helper gets an argument it cannot work with."""


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    factor = 5
    while factor * factor <= n:
        if n % factor == 0 or n % (factor + 2) == 0:
            return False
        factor += 6
    return True


def prime_factors(n: int) -> list[tuple[int, int]]:
    """Return ``[(prime, exponent), ...]`` for a positive integer."""
    if n < 1:
        raise ExtraMathError("factorization needs a positive whole number")
    factors: list[tuple[int, int]] = []
    remaining = n
    divisor = 2
    while divisor * divisor <= remaining:
        if remaining % divisor == 0:
            exponent = 0
            while remaining % divisor == 0:
                remaining //= divisor
                exponent += 1
            factors.append((divisor, exponent))
        divisor += 1 if divisor == 2 else 2
    if remaining > 1:
        factors.append((remaining, 1))
    return factors


def factorize_text(n: int) -> str:
    if n == 1:
        return "1 has no prime factors"
    factors = prime_factors(n)
    if len(factors) == 1 and factors[0][1] == 1:
        return f"{n} is prime"
    parts = [f"{p}^{e}" if e > 1 else str(p) for p, e in factors]
    return f"{n} = " + " × ".join(parts)


@dataclass(frozen=True)
class QuadraticResult:
    discriminant: float
    roots: tuple[complex | float, ...]
    kind: str


def solve_quadratic(a: float, b: float, c: float) -> QuadraticResult:
    if a == 0:
        raise ExtraMathError("coefficient a cannot be 0 (that is a linear equation)")
    discriminant = b * b - 4 * a * c
    if discriminant > 0:
        root = math.sqrt(discriminant)
        return QuadraticResult(
            discriminant, ((-b + root) / (2 * a), (-b - root) / (2 * a)), "two real roots"
        )
    if discriminant == 0:
        return QuadraticResult(discriminant, (-b / (2 * a),), "one repeated real root")
    root = math.sqrt(-discriminant)
    real = -b / (2 * a)
    imag = root / (2 * a)
    return QuadraticResult(discriminant, (complex(real, imag), complex(real, -imag)), "two complex roots")


def percent_of(percent: float, value: float) -> float:
    return percent / 100.0 * value


_TEMPERATURE = {"c": "c", "celsius": "c", "°c": "c", "f": "f", "fahrenheit": "f", "°f": "f", "k": "k", "kelvin": "k"}
_LENGTH = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "in": 0.0254, "inch": 0.0254, "ft": 0.3048, "foot": 0.3048,
    "yd": 0.9144, "mi": 1609.344, "mile": 1609.344,
}
_MASS = {"mg": 1e-6, "g": 1e-3, "kg": 1.0, "t": 1000.0, "oz": 0.028349523125, "lb": 0.45359237}
_TIME = {"s": 1.0, "sec": 1.0, "min": 60.0, "h": 3600.0, "hour": 3600.0, "day": 86400.0, "week": 604800.0}
_DATA = {"b": 1.0, "byte": 1.0, "kb": 1024.0, "mb": 1024.0**2, "gb": 1024.0**3, "tb": 1024.0**4}
_SPEED = {"m/s": 1.0, "mps": 1.0, "km/h": 1000.0 / 3600.0, "kmh": 1000.0 / 3600.0, "kph": 1000.0 / 3600.0, "mph": 1609.344 / 3600.0}
_FAMILIES = (_LENGTH, _MASS, _TIME, _DATA, _SPEED)


def _to_celsius(value: float, unit: str) -> float:
    if unit == "c":
        return value
    if unit == "f":
        return (value - 32.0) * 5.0 / 9.0
    return value - 273.15


def _from_celsius(value: float, unit: str) -> float:
    if unit == "c":
        return value
    if unit == "f":
        return value * 9.0 / 5.0 + 32.0
    return value + 273.15


def convert_units(value: float, from_unit: str, to_unit: str) -> tuple[float, str, str]:
    """Convert ``value`` between compatible units, returning ``(result, src, dst)``."""
    src = from_unit.strip().lower()
    dst = to_unit.strip().lower()
    if src in _TEMPERATURE and dst in _TEMPERATURE:
        return (
            _from_celsius(_to_celsius(value, _TEMPERATURE[src]), _TEMPERATURE[dst]),
            _TEMPERATURE[src],
            _TEMPERATURE[dst],
        )
    for family in _FAMILIES:
        if src in family and dst in family:
            return value * family[src] / family[dst], src, dst
    raise ExtraMathError(f"cannot convert {from_unit} to {to_unit}")


def convert_base(value: str, from_base: int, to_base: int) -> str:
    if not 2 <= from_base <= 36 or not 2 <= to_base <= 36:
        raise ExtraMathError("bases must be between 2 and 36")
    try:
        number = int(value.strip().replace("_", ""), from_base)
    except ValueError as exc:
        raise ExtraMathError(f"{value!r} is not a valid base-{from_base} number") from exc
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    if number == 0:
        return "0"
    sign = "-" if number < 0 else ""
    number = abs(number)
    out: list[str] = []
    while number:
        number, remainder = divmod(number, to_base)
        out.append(digits[remainder])
    return sign + "".join(reversed(out))


def summarize_numbers(values: list[float]) -> dict[str, float]:
    if not values:
        raise ExtraMathError("give me at least one number")
    ordered = sorted(values)
    count = len(ordered)
    total = math.fsum(ordered)
    mean = total / count
    middle = count // 2
    median = ordered[middle] if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    variance = math.fsum((v - mean) ** 2 for v in ordered) / count
    return {
        "count": float(count),
        "sum": total,
        "min": ordered[0],
        "max": ordered[-1],
        "range": ordered[-1] - ordered[0],
        "mean": mean,
        "median": median,
        "stdev": math.sqrt(variance),
    }


def bmi(weight_kg: float, height_cm: float) -> tuple[float, str]:
    if weight_kg <= 0 or height_cm <= 0:
        raise ExtraMathError("weight and height must be positive")
    value = weight_kg / ((height_cm / 100.0) ** 2)
    if value < 18.5:
        category = "underweight"
    elif value < 25:
        category = "normal"
    elif value < 30:
        category = "overweight"
    else:
        category = "obese"
    return value, category


def interest(principal: float, rate_percent: float, years: float) -> tuple[float, float]:
    if principal < 0 or years < 0:
        raise ExtraMathError("principal and years cannot be negative")
    rate = rate_percent / 100.0
    simple = principal * rate * years
    compound = principal * (1 + rate) ** years - principal
    return simple, compound


def roll_dice(count: int, sides: int, rng: random.Random | None = None) -> list[int]:
    if not 1 <= count <= 50:
        raise ExtraMathError("roll between 1 and 50 dice")
    if not 2 <= sides <= 1000:
        raise ExtraMathError("dice need between 2 and 1000 sides")
    chooser = rng or random.Random()
    return [chooser.randint(1, sides) for _ in range(count)]


def flip_coin(rng: random.Random | None = None) -> str:
    chooser = rng or random.Random()
    return chooser.choice(["Heads", "Tails"])

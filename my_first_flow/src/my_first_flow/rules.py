"""Deterministic rules, scoring and guardrails that repair agent answers."""

from collections.abc import Callable

from my_first_flow.converter import parse_output
from my_first_flow.models import (
    CustomerProfile,
    Perfume,
    PerfumeRating,
    PerfumeRatings,
    Recommendation,
)

SCENT_WEIGHT = 0.7
OCCASION_WEIGHT = 0.3


def affordable(catalog: list[Perfume], budget: float) -> list[Perfume]:
    return [p for p in catalog if p.stock > 0 and 0 < p.price <= budget]


def _clean(items: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for item in items:
        text = item.strip()
        if text:
            seen.setdefault(text.lower(), text)
    return list(seen.values())


def fix_profile(profile: CustomerProfile, preferences: str) -> CustomerProfile:
    avoided = _clean(profile.avoided_notes)
    blocked = {a.lower() for a in avoided}
    return CustomerProfile(
        preferred_families=[
            f for f in _clean(profile.preferred_families) if f.lower() not in blocked
        ],
        preferred_notes=[
            n for n in _clean(profile.preferred_notes) if n.lower() not in blocked
        ],
        avoided_notes=avoided,
        summary=profile.summary.strip() or preferences.strip(),
    )


def profile_guardrail(preferences: str) -> Callable:
    def guardrail(output):
        return True, fix_profile(parse_output(output, CustomerProfile), preferences)

    return guardrail


def _clamp(value: int) -> int:
    return max(0, min(10, value))


def fix_ratings(ratings: PerfumeRatings, candidates: list[Perfume]) -> PerfumeRatings:
    known = {p.sku.lower(): p for p in candidates}
    fixed: dict[str, PerfumeRating] = {}
    for rating in ratings.ratings:
        perfume = known.get(rating.sku.strip().lower())
        if perfume is None or perfume.sku in fixed:
            continue
        fixed[perfume.sku] = PerfumeRating(
            sku=perfume.sku,
            scent_match=_clamp(rating.scent_match),
            occasion_match=_clamp(rating.occasion_match),
            reason=rating.reason.strip() or f"{perfume.family}: {perfume.notes}",
        )
    for perfume in candidates:
        fixed.setdefault(
            perfume.sku,
            PerfumeRating(sku=perfume.sku, reason=f"{perfume.family}: {perfume.notes}"),
        )
    return PerfumeRatings(ratings=list(fixed.values()))


def ratings_guardrail(candidates: list[Perfume]) -> Callable:
    def guardrail(output):
        return True, fix_ratings(parse_output(output, PerfumeRatings), candidates)

    return guardrail


def rank(
    ratings: PerfumeRatings, candidates: list[Perfume], budget: float, max_results: int
) -> list[Recommendation]:
    by_sku = {p.sku: p for p in affordable(candidates, budget)}
    results = []
    for rating in fix_ratings(ratings, list(by_sku.values())).ratings:
        perfume = by_sku[rating.sku]
        score = round(
            rating.scent_match * SCENT_WEIGHT + rating.occasion_match * OCCASION_WEIGHT,
            2,
        )
        results.append(
            Recommendation(
                sku=perfume.sku,
                name=perfume.name,
                brand=perfume.brand,
                price=perfume.price,
                remaining_budget=round(budget - perfume.price, 2),
                score=score,
                reason=rating.reason,
            )
        )
    results.sort(key=lambda r: (-r.score, r.price, r.sku))
    return results[:max_results]

"""Inter-rater and aggregate evaluation metrics."""

from collections import Counter


def cohen_kappa(rater1: list[int], rater2: list[int], labels: list[int] | None = None) -> float:
    """Compute Cohen's kappa for two raters with the same set of items."""
    if len(rater1) != len(rater2) or len(rater1) == 0:
        return 0.0

    all_labels = labels or sorted(set(rater1 + rater2))
    n = len(rater1)

    # Observed agreement
    observed = sum(1 for a, b in zip(rater1, rater2) if a == b) / n

    # Expected agreement
    count1 = Counter(rater1)
    count2 = Counter(rater2)
    expected = sum((count1[l] / n) * (count2[l] / n) for l in all_labels)

    if expected == 1.0:
        return 1.0

    return (observed - expected) / (1 - expected)


def kappa_interpretation(kappa: float) -> str:
    """Return a human-readable label for a Cohen's kappa value (standard five-band scale)."""
    if kappa < 0:
        return "No agreement"
    if kappa < 0.20:
        return "Slight"
    if kappa < 0.40:
        return "Fair"
    if kappa < 0.60:
        return "Moderate"
    if kappa < 0.80:
        return "Substantial"
    return "Almost perfect"


def preference_stats(scores: list[dict]) -> dict:
    """Aggregate win/tie/loss counts across scored items."""
    wins_a = sum(1 for s in scores if s.get("preferred") == "A")
    wins_b = sum(1 for s in scores if s.get("preferred") == "B")
    ties = sum(1 for s in scores if s.get("preferred") == "TIE")
    total = len(scores)

    return {
        "total": total,
        "wins_a": wins_a,
        "wins_b": wins_b,
        "ties": ties,
        "win_rate_a": round(wins_a / total, 2) if total else 0,
        "win_rate_b": round(wins_b / total, 2) if total else 0,
    }


def average_scores(scores: list[dict]) -> dict:
    """Compute mean quality scores for model A and B."""
    a_scores = [s["quality_a"] for s in scores if "quality_a" in s]
    b_scores = [s["quality_b"] for s in scores if "quality_b" in s]

    def mean(lst):
        return round(sum(lst) / len(lst), 2) if lst else 0.0

    return {
        "avg_quality_a": mean(a_scores),
        "avg_quality_b": mean(b_scores),
    }

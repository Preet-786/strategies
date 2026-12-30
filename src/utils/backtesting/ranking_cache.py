"""Reuse ranked sleeves when only forward execution settings change."""

from functools import lru_cache

from .ranking import ranking


def cached_ranker(m):
    fields = [
        "lookback_months",
        "capital",
        "top_n",
        "cost",
        "mode",
        "charges",
        "price_filter",
        "min_price",
        "min_turnover",
        "min_coverage",
        "series",
        "symbols",
        "universe",
        "exclude_regex",
        "rank",
        "weights",
        "include_forced",
        "rs_filter",
        "rs_months",
        "min_trades",
        "min_win_rate",
        "sector_limit",
        "sector_cap",
    ]

    @lru_cache(maxsize=120)
    def compute(key, day):
        from .config import Settings

        return ranking(m, Settings.model_validate_json(key), day)

    def rank(m, cfg, day):
        keep = set(fields) | {"membership", "classifications"}
        if not cfg.charges:
            keep.discard("top_n")
        return compute(cfg.model_dump_json(include=keep), day)

    return rank

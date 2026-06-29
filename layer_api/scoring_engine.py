"""
评分引擎 - 第2层
排名制 + 密度维度，旺季大幅降分
"""

from layer_data.city_loader import CityLoader


class ScoringEngine:

    DIMENSIONS = [
        {"key": "metro_scale",   "label": "地铁规模", "icon": "🚇", "weight": 0.40},
        {"key": "network_density","label":"路网密度",  "icon": "🕸️", "weight": 0.20},
        {"key": "airport_access","label": "机场通达", "icon": "✈️", "weight": 0.15},
        {"key": "fare_friendly", "label": "票价友好", "icon": "💰", "weight": 0.10},
        {"key": "crowdedness",   "label": "拥挤程度", "icon": "⚡", "weight": 0.10},
        {"key": "taxi_friendly", "label": "打车友好", "icon": "🚕", "weight": 0.05},
    ]

    def __init__(self, loader: CityLoader) -> None:
        self._loader = loader
        self._all_cities: list[dict] = []
        self._rank_cache: dict[str, dict] = {}

    def _build_rankings(self):
        """启动时预计算所有城市的排名"""
        self._all_cities = self._loader.get_all_cities()
        if not self._all_cities:
            return

        # 综合规模分 = 线路*0.5 + 站点*0.5（归一化前的原始分）
        scale_scores = []
        density_scores = []
        for c in self._all_cities:
            raw_scale = c["metro_lines"] * 0.5 + c["metro_stations"] * 0.5
            raw_density = c["metro_stations"] / max(c["metro_lines"], 1)
            scale_scores.append((c["name"], raw_scale))
            density_scores.append((c["name"], raw_density))

        scale_scores.sort(key=lambda x: x[1])
        density_scores.sort(key=lambda x: x[1])

        n = len(scale_scores)
        for rank_idx, (name, _) in enumerate(scale_scores):
            if name not in self._rank_cache:
                self._rank_cache[name] = {}
            self._rank_cache[name]["scale_rank"] = int(10 + (rank_idx / max(n - 1, 1)) * 90)

        for rank_idx, (name, _) in enumerate(density_scores):
            if name not in self._rank_cache:
                self._rank_cache[name] = {}
            self._rank_cache[name]["density_rank"] = int(10 + (rank_idx / max(n - 1, 1)) * 90)

    # ── 主入口 ────────────────────────

    def score_city(self, city_name: str, peak_season: bool = False) -> dict | None:
        if not self._loader.city_exists(city_name):
            return None

        # 动态城市不在缓存中 → 重建排名
        if city_name not in self._rank_cache:
            self._build_rankings()

        ranks = self._rank_cache.get(city_name, {"scale_rank": 20, "density_rank": 20})

        scores = {
            "metro_scale":    ranks["scale_rank"],
            "network_density": ranks["density_rank"],
            "airport_access": 100 if self._loader.has_airport_express(city_name) else 40,
            "fare_friendly":  self._score_fare(city_name),
            "crowdedness":    self._score_crowd(city_name, peak_season),
            "taxi_friendly":  self._score_taxi(city_name, peak_season),
        }

        total = sum(scores[d["key"]] * d["weight"] for d in self.DIMENSIONS)

        return {
            "city_name": city_name,
            "tier": self._loader.get_tier(city_name),
            "peak_months": self._loader.get_peak_months(city_name),
            "peak_season": peak_season,
            "scores": scores,
            "total": round(total),
            "dims": self.DIMENSIONS,
        }

    def compare_cities(self, cities: list[str], peak_season: bool = False) -> list[dict]:
        results = []
        for name in cities:
            card = self.score_city(name, peak_season)
            if card:
                results.append(card)
        results.sort(key=lambda c: c["total"], reverse=True)
        return results

    # ── 维度计算 ──────────────────────

    def _score_fare(self, name: str) -> int:
        fare = self._loader.get_starting_fare(name)
        fare_map = {1: 100, 2: 90, 3: 70, 4: 45, 5: 25, 6: 10}
        return fare_map.get(fare, max(100 - fare * 18, 5))

    def _score_crowd(self, name: str, peak: bool = False) -> int:
        raw = self._loader.get_crowdedness(name)
        if peak:
            raw = max(raw - 3, 1)       # 旺季直接 -3（之前 -2，不够狠）
        return raw * 20

    def _score_taxi(self, name: str, peak: bool = False) -> int:
        raw = self._loader.get_taxi_friendly(name)
        if peak:
            raw = max(raw - 2, 1)       # 旺季 -2
        return raw * 20

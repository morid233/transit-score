"""
评分引擎 - 第2层核心模块
职责：接收城市名 → 从数据层取原始数据 → 计算各维度得分 → 输出评分卡
"""

from layer_data.city_loader import CityLoader
from infra.logger import log


class ScoringEngine:

    DIMENSIONS = [
        {"key": "metro_scale",   "label": "地铁规模", "icon": "🚇", "weight": 0.25},
        {"key": "payment_ease",  "label": "支付便利", "icon": "💳", "weight": 0.15},
        {"key": "airport_access","label": "机场通达", "icon": "✈️", "weight": 0.15},
        {"key": "fare_friendly", "label": "票价友好", "icon": "💰", "weight": 0.15},
        {"key": "crowdedness",   "label": "拥挤程度", "icon": "⚡", "weight": 0.15},
        {"key": "taxi_friendly", "label": "打车友好", "icon": "🚕", "weight": 0.15},
    ]

    def __init__(self, loader: CityLoader) -> None:
        self._loader = loader
        self._max_vals: dict = {}

    def score_city(self, city_name: str, peak_season: bool = False) -> dict | None:
        if not self._loader.city_exists(city_name):
            return None

        self._max_vals = self._loader.get_max_values()
        scores = {
            "metro_scale":    self._score_metro_scale(city_name),
            "payment_ease":   self._score_payment_ease(city_name),
            "airport_access": self._score_airport_access(city_name),
            "fare_friendly":  self._score_fare_friendly(city_name),
            "crowdedness":    self._score_crowdedness(city_name, peak_season),
            "taxi_friendly":  self._score_taxi_friendly(city_name, peak_season),
        }

        total = self._calc_total(scores)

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

    def _score_metro_scale(self, name: str) -> int:
        lines = self._loader.get_metro_lines(name)
        stations = self._loader.get_metro_stations(name)
        line_score = (lines / max(self._max_vals["max_lines"], 1)) * 60
        station_score = (stations / max(self._max_vals["max_stations"], 1)) * 40
        return min(round(line_score + station_score), 100)

    def _score_payment_ease(self, name: str) -> int:
        count = self._loader.get_payment_count(name)
        return min(round(count / max(self._max_vals["max_payment"], 1) * 100), 100)

    def _score_airport_access(self, name: str) -> int:
        return 100 if self._loader.has_airport_express(name) else 50

    def _score_fare_friendly(self, name: str) -> int:
        fare = self._loader.get_starting_fare(name)
        fare_map = {1: 100, 2: 90, 3: 75, 4: 55, 5: 35, 6: 20}
        return fare_map.get(fare, max(100 - fare * 15, 10))

    def _score_crowdedness(self, name: str, peak_season: bool = False) -> int:
        raw = self._loader.get_crowdedness(name)
        if peak_season:
            raw = max(raw - 2, 1)      # 旺季拥挤度降 2 级
        return raw * 20

    def _score_taxi_friendly(self, name: str, peak_season: bool = False) -> int:
        raw = self._loader.get_taxi_friendly(name)
        if peak_season:
            raw = max(raw - 1, 1)      # 旺季打车难度 +1 级
        return raw * 20

    def _calc_total(self, scores: dict[str, int]) -> float:
        total = 0.0
        for dim in self.DIMENSIONS:
            total += scores[dim["key"]] * dim["weight"]
        return total

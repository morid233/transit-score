"""
城市数据加载器 - 第3层
职责：缓存读写 + 实时查询调度
依赖：只依赖 transit_fetcher 和 infra，不依赖 layer_api / layer_ui

=== 概念讲解 ===
缓存 (Cache):
  你第一次搜"昆明"，程序去 Wikipedia 查（慢，要 1-2 秒）。
  查完把结果存进 cities.json。
  下次你再搜"昆明"，直接从 cities.json 读（快，几乎是瞬间）。
  这个"存起来下次直接用"的机制就叫缓存。

面向对象 (Class):
  class 就像一个模具，定义了"这个东西有什么数据 + 能做什么事"。
  CityLoader 是一个模具，做出来的 city_loader 变量就是具体的物体（叫"实例"）。
  一个模具可以做出很多个实例，每个实例有自己的数据。
"""

import json
import os
from typing import Optional

from infra.logger import log
from layer_data.transit_fetcher import TransitFetcher


class CityLoader:

    def __init__(self) -> None:
        """
        __init__ = 构造函数，创建实例时自动调用一次。
        初始化两个空容器：
          self._cities     = 存城市数据的字典（内存中的缓存）
          self._city_names = 存城市名字的列表（方便快速遍历）
        下划线开头 = 约定俗成的"请勿直接访问"标记（Python 没有真正的 private）
        """
        self._cities: dict = {}
        self._city_names: list[str] = []
        self._fetcher = TransitFetcher()   # Wikipedia 抓取器
        self._data_dir = "layer_data"
        self._json_path = ""

    # ── 加载 ──────────────────────────

    def load(self, data_dir: str = "layer_data") -> bool:
        """
        启动时从 cities.json 读入已有缓存到内存

        参数:
            data_dir: cities.json 所在的目录
        返回:
            True=成功, False=失败
        """
        self._data_dir = data_dir
        self._json_path = os.path.join(data_dir, "cities.json")
        try:
            with open(self._json_path, "r", encoding="utf-8") as f:
                self._cities = json.load(f)
            self._city_names = sorted(self._cities.keys())
            log(f"缓存加载完成，共 {len(self._city_names)} 个城市")
            return True
        except (FileNotFoundError, json.JSONDecodeError) as e:
            log(f"缓存加载失败: {e}", "ERROR")
            self._cities = {}
            return False

    # ── 基础查询 ──────────────────────

    def get_city_names(self) -> list[str]:
        """返回所有已缓存的城市名"""
        return self._city_names.copy()

    def get_city(self, name: str) -> Optional[dict]:
        """查内存 → 没命中则实时抓取 → 仅内存缓存（不写文件）"""
        if name in self._cities:
            return self._cities[name]

        log(f"实时抓取: {name}")
        city_data = self._fetcher.fetch(name)
        if city_data is None:
            log(f"抓取失败: {name}", "WARN")
            return None

        # 仅存内存，不写 JSON（用户要求数据从源，不积累缓存）
        self._cities[name] = city_data
        self._city_names = sorted(self._cities.keys())
        log(f"抓取成功: {name}")
        return city_data

    def get_all_cities(self) -> list[dict]:
        """返回所有已缓存城市的完整数据"""
        return [self._cities[name] for name in self._city_names]

    def city_exists(self, name: str) -> bool:
        """判断城市是否在缓存中（不触发网络请求）"""
        return name in self._cities

    # ── 评分相关查询 ──────────────────
    # 每个方法都是对 get_city() 返回的 dict 取特定字段。
    # 为什么不做成直接取值而要写这么多方法？
    # → 如果将来数据格式变了（比如从 JSON 换数据库），
    #    只需改这几个方法，外面调用它们的人完全不受影响。
    #    这叫"封装"（Encapsulation）——把细节藏起来。

    def get_metro_lines(self, name: str) -> int:
        city = self.get_city(name)
        return city["metro_lines"] if city else 0

    def get_metro_stations(self, name: str) -> int:
        city = self.get_city(name)
        return city["metro_stations"] if city else 0

    def get_starting_fare(self, name: str) -> int:
        city = self.get_city(name)
        return city["starting_fare"] if city else 99

    def has_airport_express(self, name: str) -> bool:
        city = self.get_city(name)
        return city["has_airport_express"] if city else False

    def get_payment_count(self, name: str) -> int:
        city = self.get_city(name)
        return len(city["payment_methods"]) if city else 0

    def get_crowdedness(self, name: str) -> int:
        """拥挤程度 1-5，5=宽松"""
        city = self.get_city(name)
        return city["crowdedness"] if city else 3

    def get_taxi_friendly(self, name: str) -> int:
        """打车友好度 1-5，5=最友好"""
        city = self.get_city(name)
        return city["taxi_friendly"] if city else 3

    def get_tier(self, name: str) -> str:
        city = self.get_city(name)
        return city.get("tier", "未知") if city else "未知"

    def get_peak_months(self, name: str) -> list[int]:
        city = self.get_city(name)
        return city.get("peak_months", []) if city else []

    def is_peak_season(self, name: str, month: int) -> bool:
        return month in self.get_peak_months(name)

    # ── 统计聚合 ──────────────────────

    def get_max_values(self) -> dict:
        """
        计算所有已缓存城市中各维度的最大值。
        用于归一化评分——把绝对数字转成 0-100 的相对分。
        比如北京 27 条线是当前最大值 → 它得满分，
        其他城市按比例算：你的线路数 / 27 * 100
        """
        max_lines = 1
        max_stations = 1
        max_payment = 1
        for city in self._cities.values():
            max_lines = max(max_lines, city["metro_lines"])
            max_stations = max(max_stations, city["metro_stations"])
            max_payment = max(max_payment, len(city["payment_methods"]))
        return {
            "max_lines": max_lines,
            "max_stations": max_stations,
            "max_payment": max_payment,
        }

    # ── 缓存持久化 ────────────────────

    def _save_cache(self) -> None:
        """
        把内存中的城市数据写回 cities.json 文件。
        为什么？因为程序关了内存就没了，下次打开得重查。
        写到磁盘上 → 下次启动 load() 直接读 → 不用重新查 Wikipedia。
        """
        try:
            with open(self._json_path, "w", encoding="utf-8") as f:
                json.dump(self._cities, f, ensure_ascii=False, indent=2)
            log(f"缓存已写入文件: {self._json_path}")
        except OSError as e:
            log(f"缓存写入失败: {e}", "ERROR")

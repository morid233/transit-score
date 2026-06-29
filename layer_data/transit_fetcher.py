"""
实时数据抓取器 - 第3层
数据源：Wikimedia REST API（通过 curl 调用，绕过 Python SSL 问题）
"""

import re
import json
import subprocess
from urllib.parse import quote
from typing import Optional

HEADERS = ["-H", "User-Agent: transit-radar/0.2"]
TIMEOUT = ["--connect-timeout", "15", "--max-time", "40"]


class TransitFetcher:

    def fetch(self, city_name: str) -> Optional[dict]:
        title = self._search(city_name)
        if not title:
            return None
        html = self._get_html(title)
        if not html:
            return None
        return self._parse_infobox(city_name, html)

    def _curl(self, url: str) -> Optional[str]:
        """用 curl 发请求，返回响应体或 None"""
        try:
            result = subprocess.run(
                ["curl", "-sL"] + TIMEOUT + HEADERS + [url],
                capture_output=True, timeout=50,
            )
            if result.returncode == 0 and result.stdout:
                return result.stdout.decode("utf-8", errors="replace")
        except Exception:
            pass
        return None

    def _search(self, city_name: str) -> Optional[str]:
        url = f"https://api.wikimedia.org/core/v1/wikipedia/en/search/page?q={city_name}+metro&limit=3"
        text = self._curl(url)
        if not text:
            return None
        try:
            pages = json.loads(text).get("pages", [])
            for p in pages:
                title = p.get("title", "")
                if any(k in title.lower() for k in ("metro", "subway", "transit", "mrt", "rail")):
                    return title
        except json.JSONDecodeError:
            pass
        return None

    def _get_html(self, title: str) -> Optional[str]:
        encoded = quote(title.replace(" ", "_"), safe="/")
        url = f"https://api.wikimedia.org/core/v1/wikipedia/en/page/{encoded}/html"
        return self._curl(url)

    def _parse_infobox(self, city_name: str, html: str) -> dict:
        infobox = self._extract_infobox(html)
        context = infobox + "\n" + self._extract_first_paragraph(html)

        lines = self._re_first(r"(?:Number\s*of\s*lines|Lines)\s*[^\d]*(\d+)", context)
        stations = self._re_first(r"(?:Number\s*of\s*stations|Stations)\s*[^\d]*(\d+)", context)
        if stations == 0:
            stations = self._re_first(r"(?:Stations|stations)[^\d]*(\d+)", context)

        has_airport = bool(re.search(
            r"(?:airport\s*(?:express|link|rail|line|connection|station)|connects?\s*(?:to\s*)?(?:the\s*)?airport)",
            context, re.IGNORECASE
        ))

        fare = self._re_first(r"(?:Fare|Starting\s*fare)[^\d]*[¥$]?\s*(\d+)", context)
        if fare == 0:
            fare = 2

        payments = ["微信", "支付宝"]
        if re.search(r"card|Card|smart\s*card|contactless", context):
            payments.insert(0, "交通卡")

        crowd, taxi = self._estimate_soft(city_name)
        return {
            "name": city_name, "pinyin": "", "tier": "未知",
            "metro_lines": max(lines, 1), "metro_stations": max(stations, 5),
            "starting_fare": max(fare, 2) if 0 < fare < 20 else 2,
            "has_airport_express": has_airport, "payment_methods": payments,
            "crowdedness": crowd, "taxi_friendly": taxi, "peak_months": [],
        }

    def _extract_infobox(self, html: str) -> str:
        m = re.search(r'<table[^>]*class="[^"]*infobox[^"]*"[^>]*>(.*?)</table>', html, re.DOTALL)
        return m.group(1) if m else ""

    def _extract_first_paragraph(self, html: str) -> str:
        for m in re.finditer(r'<p[^>]*>(.*?)</p>', html, re.DOTALL):
            text = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            if len(text) > 50:
                return text
        return ""

    def _re_first(self, pattern: str, text: str) -> int:
        m = re.search(pattern, text, re.IGNORECASE)
        return int(m.group(1)) if m else 0

    def _estimate_soft(self, city_name: str) -> tuple[int, int]:
        big = {"Beijing", "Shanghai", "Guangzhou", "Shenzhen"}
        medium = {"Chengdu", "Hangzhou", "Chongqing", "Wuhan", "Nanjing",
                  "Xi'an", "Changsha", "Tianjin", "Zhengzhou", "Suzhou", "Qingdao"}
        for c in big:
            if c in city_name:
                return 2, 2
        for c in medium:
            if c in city_name:
                return 3, 3
        return 4, 4

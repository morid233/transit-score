"""FastAPI 路由 - 第2层"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from layer_data.city_loader import CityLoader
from layer_api.scoring_engine import ScoringEngine

app = FastAPI(title="Transit Radar API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

loader: CityLoader | None = None
engine: ScoringEngine | None = None


def init(loader_instance: CityLoader, engine_instance: ScoringEngine) -> None:
    global loader, engine
    loader = loader_instance
    engine = engine_instance


@app.get("/api/score/{city_name}")
def api_score_city(city_name: str, peak: bool = Query(False)):
    """单城评分: GET /api/score/昆明?peak=true"""
    if engine is None:
        return {"error": "服务未初始化"}
    result = engine.score_city(city_name, peak_season=peak)
    if result is None:
        return {"error": f"未找到城市数据: {city_name}"}
    return result


@app.get("/api/compare")
def api_compare_cities(
    q: str = Query("", description="城市名，逗号分隔"),
    peak: bool = Query(False, description="是否旅游旺季"),
):
    """多城对比: GET /api/compare?q=北京,上海&peak=true"""
    if engine is None:
        return {"error": "服务未初始化"}
    names = [n.strip() for n in q.split(",") if n.strip()]
    if not names:
        return {"error": "请提供城市名，如 ?q=北京,上海"}
    return engine.compare_cities(names, peak_season=peak)


@app.get("/api/cities")
def api_list_cities():
    """城市列表: GET /api/cities"""
    if loader is None:
        return {"error": "服务未初始化"}
    names = loader.get_city_names()
    return {"cities": names, "count": len(names)}

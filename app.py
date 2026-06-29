"""
app.py - Transit Radar 唯一入口

启动方式:
    cd transit-radar
    pip install -r requirements.txt
    python app.py

浏览器打开: http://localhost:8000
"""

import os
import uvicorn
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from layer_data.city_loader import CityLoader
from layer_api.scoring_engine import ScoringEngine
from layer_api.routes import app, init

# ── 启动时初始化 ──
loader = CityLoader()
loader.load()

engine = ScoringEngine(loader)
init(loader, engine)


# ── 首页：返回 index.html ──
@app.get("/")
def root():
    html_path = os.path.join(os.path.dirname(__file__), "layer_ui", "index.html")
    return FileResponse(html_path)


if __name__ == "__main__":
    print("=" * 50)
    print("  Transit Radar 启动中...")
    print("  浏览器打开: http://localhost:8000")
    print("=" * 50)
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

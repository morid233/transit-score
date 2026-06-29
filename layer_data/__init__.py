# ─────────────────────────────────
# 第3层: 库表数据层 (layer_data)
# 职责: 存取数据，不做业务判断
# 依赖: 不依赖 layer_ui / layer_api
# ─────────────────────────────────

from .city_loader import CityLoader

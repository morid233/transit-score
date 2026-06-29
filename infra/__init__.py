# ─────────────────────────────────
# 基础设施层 - 不属于任何业务层
# 三层都可以 import，但 infra 不 import 任何 layer
# ─────────────────────────────────

from .logger import log
from .config import Config

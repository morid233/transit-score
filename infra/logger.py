"""
日志工具 - 极简实现，零依赖
"""
from datetime import datetime


def log(message: str, level: str = "INFO") -> None:
    """打印带时间戳的日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")

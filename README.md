# 🚇 Transit Radar

输入任意城市名 → 实时查询交通数据 → 6 维评分 + 排名对比

**数据源**：Wikimedia REST API（实时） + 45 城市本地基础库（秒出）

---

## 功能

- 🔍 **实时评分**：输入城市名 → 自动查询 Wikimedia → 解析地铁线路/站点数 → 输出评分卡
- 📊 **多城对比**：加任意城市到对比列表 → 按总分排序
- 🏖️ **旺季模式**：一键切换旅游旺季 → 拥挤度和打车难度自动调整

## 评分维度

| 维度 | 权重 |
|------|------|
| 🚇 地铁规模 | 25% |
| 💳 支付便利 | 15% |
| ✈️ 机场通达 | 15% |
| 💰 票价友好 | 15% |
| ⚡ 拥挤程度 | 15% |
| 🚕 打车友好 | 15% |

## 启动

```bash
pip install -r requirements.txt
python app.py
# 浏览器打开 http://localhost:8000
```

## 架构

```
app.py                入口
layer_ui/index.html   表现层（单页前端）
layer_api/            逻辑层（评分引擎 + FastAPI 路由）
layer_data/           数据层（Wikimedia 抓取 + 本地基础库）
infra/                日志 + 配置
```

## 技术栈

Python · FastAPI · Wikimedia REST API · HTML/CSS/JS

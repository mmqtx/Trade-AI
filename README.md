# 🤖 Crypto Agent - AI驱动的多智能体加密货币交易助手

一个高度解耦、可扩展的多智能体系统，用于加密货币合约交易，基于 FastAPI 构建，并集成通义千问 (Qwen LLM) 提供智能分析能力。

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## ✨ 核心特性

### 🧠 AI智能分析
- **通义千问集成**: 使用 Qwen LLM 进行智能市场分析
- **AI驱动信号**: 基于LLM的交易信号生成和风险评估
- **自然语言交互**: Telegram机器人支持中文问答

### 🤖 多智能体架构
三大专业智能体协同工作：

1. **信号检测智能体 (Signal Detection Agent)**
   - AI增强的技术分析
   - 自动扫描交易机会
   - 多时间周期分析

2. **风险管理智能体 (Risk Management Agent)**
   - AI评估的仓位管理
   - 动态止损止盈
   - 风险等级评估

3. **市场分析智能体 (Market Analysis Agent)**
   - 综合市场分析
   - 情绪指标跟踪
   - 支撑阻力位识别

### 🔌 交易所集成
- Binance 支持（支持测试网和实盘）
- 工厂模式设计，易于扩展其他交易所
- 统一的交易所接口抽象

### 📱 Telegram交互机器人
- **实时通知**: 交易信号和市场分析推送
- **命令交互**: `/analyze`、`/suggest`、`/help`
- **内联按钮**: 便捷的操作菜单
- **AI问答**: 发送任何交易相关问题，AI助手用中文回答
- **完全中文化**: 界面和分析结果全部支持中文

### 🏗️ 架构设计
- 高度解耦的模块化设计
- 依赖注入支持
- 优雅的错误处理和重试机制
- 结构化日志记录
- 健康检查端点

## 📋 系统要求

- **Python**: 3.11+
- **Poetry**: 用于依赖管理
- **通义千问API Key**: 必需
- **Binance API**: 可选（用于实时数据）
- **Telegram Bot Token**: 可选（用于机器人通知）

## 🚀 快速开始

### 1. 安装依赖

```bash
git clone https://github.com/yourusername/crypto-agent.git
cd crypto-agent
poetry install
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的凭证：

```env
# ========== 必需配置 ==========
# LLM 配置 (通义千问)
LLM_API_KEY=sk-your_qwen_api_key_here
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=2000

# ========== 可选配置 ==========
# Binance 交易所配置
BINANCE_API_KEY=your_binance_api_key
BINANCE_API_SECRET=your_binance_api_secret
BINANCE_TESTNET=True  # 开发时建议使用测试网

# Telegram 机器人配置
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
TELEGRAM_ENABLED=True

# 智能体配置 (必须是 JSON 数组格式)
AGENTS_ENABLED=["signal_detection","risk_management","market_analysis"]
AGENT_UPDATE_INTERVAL=60

# 应用配置
APP_NAME=Crypto Agent
APP_VERSION=1.0.0
HOST=0.0.0.0
PORT=8000
DEBUG=True

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/crypto_agent.log
```

### 3. 启动应用

```bash
poetry run python -m api.main
```

应用将在 `http://localhost:8000` 启动

### 4. 访问功能

#### 🌐 API 文档
浏览器访问: `http://localhost:8000/docs`

#### 📱 Telegram 机器人
1. 在 Telegram 中搜索你的 bot
2. 发送 `/start` 开始使用
3. 尝试以下功能：
   - 点击按钮或输入命令
   - 发送任何交易相关问题（如："什么是RSI指标？"）
   - 使用 `/analyze` 查看市场分析
   - 使用 `/suggest` 查找交易信号

## 📊 API 端点

### 健康检查
```bash
# 基本健康检查
curl http://localhost:8000/api/health/

# 详细健康状态（包含智能体状态）
curl http://localhost:8000/api/health/detailed
```

### 智能体管理
```bash
# 列出所有智能体
curl http://localhost:8000/api/agents/

# 获取智能体状态
curl http://localhost:8000/api/agents/market_analysis/state

# 手动执行智能体
curl -X POST http://localhost:8000/api/agents/market_analysis/execute

# 启用/禁用智能体
curl -X POST http://localhost:8000/api/agents/signal_detection/toggle
```

### 交易信号
```bash
# 检测交易信号（使用 LLM）
curl -X POST http://localhost:8000/api/signals/detect

# 评估信号风险
curl -X POST http://localhost:8000/api/signals/assess-risk \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTCUSDT",
    "signal_type": "BUY",
    "price": "45000",
    "confidence": 0.85
  }'
```

## 🏗️ 项目结构

```
crypto-agent/
├── agents/                      # 智能体实现
│   ├── __init__.py
│   ├── base.py                  # BaseAgent（含 LLM 集成）
│   ├── signal/
│   │   ├── __init__.py
│   │   └── detection_agent.py   # 信号检测智能体
│   ├── risk/
│   │   ├── __init__.py
│   │   └── management_agent.py  # 风险管理智能体
│   └── market/
│       ├── __init__.py
│       └── analysis_agent.py    # 市场分析智能体
│
├── core/                        # 核心基础设施
│   ├── __init__.py
│   ├── config.py                # 配置管理
│   ├── exchange/                # 交易所抽象层
│   │   ├── __init__.py
│   │   ├── base.py              # 交易所基类
│   │   ├── binance.py           # Binance 实现
│   │   └── factory.py           # 交易所工厂
│   └── logging_config.py        # 日志配置
│
├── services/                    # 业务服务
│   ├── __init__.py
│   └── notification/            # 通知服务
│       ├── __init__.py
│       ├── telegram.py          # Telegram 通知
│       ├── telegram_bot.py      # Telegram 交互机器人
│       ├── dispatcher.py        # 通知分发器
│       └── bot_agent_bridge.py  # Bot与智能体桥接
│
├── schemas/                     # Pydantic 数据模型
│   ├── __init__.py
│   ├── common.py                # 通用模型（Signal, RiskAssessment等）
│   ├── agent.py                 # 智能体配置模型
│   └── market.py                # 市场数据模型
│
├── api/                         # FastAPI 应用
│   ├── __init__.py
│   ├── main.py                  # 应用入口
│   ├── dependencies.py          # 依赖注入
│   ├── routes/                  # API 路由
│   │   ├── __init__.py
│   │   ├── agents.py            # 智能体端点
│   │   ├── signals.py           # 信号端点
│   │   └── health.py            # 健康检查端点
│   └── middleware/              # 中间件
│       ├── __init__.py
│       └── error_handler.py     # 错误处理
│
├── tests/                       # 测试套件
│   ├── conftest.py              # Pytest fixtures
│   ├── test_agents/
│   ├── test_core/
│   └── test_services/
│
├── pyproject.toml               # Poetry 配置
├── .env.example                 # 环境变量模板
├── .gitignore
└── README.md
```

## 🧠 LLM 集成详解

所有智能体都继承自 `BaseAgent`，自动获得 LLM 能力：

### BaseAgent 提供的 LLM 方法

```python
from agents.base import BaseAgent

class MyAgent(BaseAgent):
    async def run(self, input_data=None):
        # 方法1: 获取文本响应
        response = await self.call_llm(
            prompt="分析当前市场趋势...",
            system_prompt="你是一位专业的交易分析师..."
        )

        # 方法2: 获取结构化 JSON 响应
        data = await self.call_llm_json(
            prompt="请用JSON格式提供技术分析..."
        )
        # 返回: {"trend": "BULLISH", "confidence": 0.85, ...}

        return response
```

### LLM 应用场景

1. **信号检测智能体**: 使用 LLM 分析市场数据并生成带理由的交易信号
2. **风险管理智能体**: 使用 LLM 评估风险并计算仓位大小
3. **市场分析智能体**: 使用 LLM 生成综合市场报告和情绪分析
4. **Telegram 机器人**: 使用 LLM 回答用户的交易相关问题

## 🔧 添加新智能体

添加新智能体非常简单：

```python
from agents.base import BaseAgent
from schemas.agent import AgentConfig

class MyCustomAgent(BaseAgent[None, str]):
    """自定义智能体"""

    async def validate_input(self, input_data=None):
        """验证输入"""
        return True

    async def run(self, input_data=None) -> str:
        """主逻辑"""
        # 使用 LLM 进行分析
        insight = await self.call_llm(
            prompt="分析当前市场状况...",
            system_prompt="你是一位专业的交易顾问"
        )

        return insight
```

然后在 `api/main.py` 中注册：

```python
my_agent = MyCustomAgent(
    config=AgentConfig(...),
    exchange=exchange,
    notification_dispatcher=notification_dispatcher
)
await my_agent.initialize()
agents_registry["my_agent"] = my_agent
```

## 🔌 添加新交易所

实现 `BaseExchange` 接口：

```python
from core.exchange.base import BaseExchange

class MyExchange(BaseExchange):
    async def connect(self):
        # 实现连接逻辑
        pass

    async def get_ticker(self, symbol: str):
        # 实现获取价格逻辑
        pass

    # 实现其他必需方法...
```

在 `core/exchange/factory.py` 中添加：

```python
@staticmethod
async def create_exchange():
    exchange_type = settings.exchange_name.lower()

    if exchange_type == "binance":
        return await BinanceExchange.create()
    elif exchange_type == "my_exchange":
        return await MyExchange.create()
    # ...
```

## 📱 Telegram 机器人使用指南

### 可用命令

- `/start` - 显示主菜单和操作按钮
- `/analyze` - 执行 AI 市场分析
- `/suggest` - 扫描交易信号
- `/help` - 显示帮助信息

### AI 问答功能

直接发送任何交易相关问题，AI 会用中文回答：

**示例问题**：
- "什么是 RSI 指标？"
- "解释一下支撑位和阻力位"
- "什么是仓位管理？"
- "当前市场适合交易吗？"
- "如何设置止损？"

### 按钮操作

机器人提供内联按钮，点击即可：
- 🔍 深度分析 - 执行市场分析
- 🎯 交易信号 - 检测交易机会
- 🛡️ 风险评估 - 评估市场风险
- 🏠 主菜单 - 返回主菜单

## 🧪 测试

```bash
# 运行所有测试
poetry run pytest

# 运行测试并生成覆盖率报告
poetry run pytest --cov=.

# 运行特定测试文件
poetry run pytest tests/test_agents/test_base_agent.py

# 查看详细输出
poetry run pytest -v
```

## 📝 配置说明

### LLM 配置

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `LLM_API_KEY` | 通义千问API密钥 | 必需 |
| `LLM_BASE_URL` | API基础URL | 通义千问兼容端点 |
| `LLM_MODEL` | 模型名称 | `qwen-plus` |
| `LLM_TEMPERATURE` | 温度参数(0-1) | `0.7` |
| `LLM_MAX_TOKENS` | 最大token数 | `2000` |

### 智能体配置

| 参数 | 说明 | 格式 |
|------|------|------|
| `AGENTS_ENABLED` | 启用的智能体列表 | JSON数组 |
| `AGENT_UPDATE_INTERVAL` | 更新间隔(秒) | 整数 |

**重要**: `AGENTS_ENABLED` 必须是 JSON 数组格式：
```env
AGENTS_ENABLED=["signal_detection","risk_management","market_analysis"]
```

## 🛡️ 安全注意事项

1. **API 密钥保护**
   - 永远不要提交包含真实 API 密钥的 `.env` 文件
   - 使用 `.env.example` 作为模板
   - 定期轮换 API 密钥

2. **测试网优先**
   - 开发时使用 `BINANCE_TESTNET=True`
   - 在测试网充分测试后再使用实盘

3. **风险控制**
   - 从小额开始测试
   - 设置合理的止损止盈
   - 不要投入无法承受损失的资金

4. **LLM 安全**
   - 审查 LLM 提示词，防止提示注入
   - 验证 LLM 返回的结构化数据
   - 实现 LLM 失败时的降级逻辑

## 🔍 故障排查

### 问题: LLM 调用失败
**解决方案**:
- 检查 `LLM_API_KEY` 是否正确
- 确认网络可以访问通义千问 API
- 查看日志 `logs/crypto_agent.log`

### 问题: Binance 连接失败
**解决方案**:
- 检查是否在支持的地区（可能需要 VPN）
- 确认 API 密钥正确
- 尝试使用测试网: `BINANCE_TESTNET=True`
- 智能体会优雅降级，LLM 聊天功能仍可用

### 问题: Telegram 机器人无响应
**解决方案**:
- 验证 `TELEGRAM_BOT_TOKEN` 和 `TELEGRAM_CHAT_ID`
- 检查 `TELEGRAM_ENABLED=True`
- 查看日志确认 bot 是否成功启动

### 问题: 智能体返回空结果
**解决方案**:
- 检查交易所连接是否正常
- 确认智能体在 `AGENTS_ENABLED` 中
- 查看日志中的错误信息
- 市场条件可能不符合信号生成标准（这是正常的）

## 🎯 未来规划

- [ ] 支持更多交易所（OKX、Bybit等）
- [ ] 添加更多技术指标智能体
- [ ] 实现回测功能
- [ ] 添加策略优化器
- [ ] 支持多语言界面
- [ ] Web UI 界面
- [ ] 持久化存储（数据库）
- [ ] 性能监控和分析

## 📚 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🤝 贡献

欢迎贡献！本项目设计为易于扩展：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 贡献方向
- 新智能体实现
- 新交易所集成
- 新通知渠道
- 文档改进
- Bug 修复
- 性能优化

## 📞 支持与反馈

- 📧 提交 Issue: [GitHub Issues](https://github.com/yourusername/crypto-agent/issues)
- 📖 查看文档: [Wiki](https://github.com/yourusername/crypto-agent/wiki)
- 💬 讨论交流: [Discussions](https://github.com/yourusername/crypto-agent/discussions)

## ⚠️ 免责声明

本项目仅供教育和研究目的使用。加密货币交易存在高风险，可能导致资金损失。使用本项目的任何功能所造成的损失，项目维护者不承担责任。请在充分了解风险的情况下谨慎使用。

---

**如果觉得这个项目有帮助，请给个 ⭐ Star！**

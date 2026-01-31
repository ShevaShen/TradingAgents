# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

TradingAgents is a multi-agent LLM financial trading framework built with LangGraph. It simulates a real-world trading firm with specialized AI agents for market analysis, research, trading decisions, and risk management.

## Commands

### Run the CLI
```bash
python -m cli.main
```

### Run programmatically
```bash
python main.py
```

### Install dependencies
```bash
pip install -r requirements.txt
```

### Run a quick test
```bash
python test.py
```

## Required Environment Variables

```bash
export OPENAI_API_KEY=<your-key>
export ALPHA_VANTAGE_API_KEY=<your-key>
```

Or create a `.env` file (see `.env.example`).

## Architecture

### Agent Workflow (LangGraph StateGraph)

The system uses a directed graph workflow orchestrated by `TradingAgentsGraph` in `tradingagents/graph/trading_graph.py`:

1. **Analyst Phase** (parallel data gathering via tool nodes):
   - Market Analyst → `tools_market` (OHLCV, technical indicators)
   - Social Media Analyst → `tools_social` (news/sentiment)
   - News Analyst → `tools_news` (news, insider info)
   - Fundamentals Analyst → `tools_fundamentals` (financial statements)

2. **Research Phase** (bull/bear debate):
   - Bull Researcher ↔ Bear Researcher (configurable rounds via `max_debate_rounds`)
   - Research Manager judges and synthesizes

3. **Trading Phase**:
   - Trader generates investment plan

4. **Risk Management Phase** (three-way debate):
   - Risky Analyst ↔ Safe Analyst ↔ Neutral Analyst (configurable rounds via `max_risk_discuss_rounds`)
   - Risk Judge makes final trade decision

### Key State Types (`tradingagents/agents/utils/agent_states.py`)

- `AgentState`: Main state passed through the graph, extends `MessagesState`
- `InvestDebateState`: Tracks bull/bear researcher debate
- `RiskDebateState`: Tracks risk management discussion

### Data Flow Layer (`tradingagents/dataflows/`)

Vendor-agnostic data interface with automatic fallback:
- `interface.py`: Routes method calls to appropriate vendor based on config
- Vendors: `yfinance`, `alpha_vantage`, `openai`, `google`, `local`
- Categories: `core_stock_apis`, `technical_indicators`, `fundamental_data`, `news_data`

### Configuration (`tradingagents/default_config.py`)

Key settings:
- `llm_provider`: "openai", "anthropic", "google", "ollama", "openrouter"
- `deep_think_llm` / `quick_think_llm`: Model names for reasoning vs speed
- `data_vendors`: Category-level vendor selection
- `tool_vendors`: Per-tool vendor override

### Memory System

Each agent role has a `FinancialSituationMemory` for reflection:
- `reflect_and_remember(returns_losses)` updates memories based on trading outcomes
- Memories stored via ChromaDB

## Key Entry Points

- `TradingAgentsGraph.propagate(ticker, date)`: Run full analysis, returns `(final_state, decision)`
- `TradingAgentsGraph.reflect_and_remember(returns)`: Post-trade reflection to update agent memories

## Agent Creation Pattern

All agents follow factory pattern in `tradingagents/agents/`:
- `create_<role>_analyst(llm)` for analysts
- `create_<role>_researcher(llm, memory)` for researchers
- `create_trader(llm, memory)` for trader
- `create_<risk_style>_debator(llm)` for risk team

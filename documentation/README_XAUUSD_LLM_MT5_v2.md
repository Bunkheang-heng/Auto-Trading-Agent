# XAUUSD MT5 LLM Trader (Demo Account Only)

## Purpose
This project is a **demo-account-only** automated trading system for **XAUUSD** using:
- **MetaTrader 5** as the broker terminal and execution engine
- **Python** as the controller
- **OpenAI API** as the decision-making LLM
- **macOS** as the local development environment

The goal is to let the LLM:
- read recent XAUUSD market context
- decide whether to **BUY**, **SELL**, or **HOLD**
- optionally set **SL** and **TP**
- execute the trade automatically on an **MT5 demo account**

This system is for **testing, education, and simulation only**.

---

## Project Goal
Build a local Python application that:
1. Connects to a running MT5 terminal on macOS
2. Pulls XAUUSD market data on a fixed timeframe
3. Detects each new candle close
4. Sends a structured market snapshot to an OpenAI model
5. Receives a strict JSON decision
6. Parses that decision
7. Places a paper/demo trade in MT5
8. Logs every decision, order, and result

---

## Recommended First Version
Keep the first version very narrow and stable.

### Initial trading spec
- **Symbol:** XAUUSD
- **Account:** MT5 demo account only
- **Timeframe:** M5
- **Trigger:** on each new candle close only
- **Position model:** only one open position at a time
- **Execution:** market orders only
- **Lot size:** fixed lot size at first
- **Decision output:** `BUY`, `SELL`, or `HOLD`
- **Optional fields:** `stop_loss`, `take_profit`, `confidence`, `reason`

### Why this spec
This reduces complexity and makes testing much easier:
- fewer moving parts
- easier debugging
- easier log review
- lower chance of broken execution logic

---

## System Architecture

```text
MT5 Terminal (macOS)
    -> Python MT5 Connector
    -> Market Snapshot Builder
    -> OpenAI Decision Engine
    -> Decision Parser
    -> MT5 Order Executor
    -> Logger / Trade Journal
```

### Modules
The codebase should be split into the following modules:

#### 1. `config`
Responsible for:
- environment variables
- API keys
- symbol settings
- timeframe settings
- lot size
- polling frequency
- risk and execution preferences

#### 2. `mt5_connector`
Responsible for:
- initializing connection to MT5 terminal
- checking terminal connectivity
- fetching candle data
- fetching tick data
- fetching symbol info
- fetching account info
- fetching current open positions
- sending trade requests

#### 3. `market_snapshot`
Responsible for converting raw MT5 market data into a clean structured decision payload.

Should include:
- last 50 candles
- current bid/ask
- spread
- candle high/low/close summary
- optional indicators such as SMA, EMA, RSI, ATR
- current position state
- account info summary

#### 4. `llm_engine`
Responsible for:
- building the prompt
- calling the OpenAI API
- enforcing JSON-only response
- validating response structure

#### 5. `decision_schema`
Defines the strict response schema expected from the LLM.

Expected fields:
- `action`: `BUY | SELL | HOLD`
- `confidence`: number from 0 to 1
- `lot_size`: number
- `stop_loss`: number or null
- `take_profit`: number or null
- `reason`: short string

#### 6. `executor`
Responsible for:
- translating parsed LLM output into MT5 order requests
- handling order types
- setting sl/tp
- preventing invalid execution requests
- recording execution result

#### 7. `scheduler`
Responsible for:
- detecting new candle close
- triggering the decision cycle exactly once per candle
- avoiding duplicate submissions

#### 8. `logger`
Responsible for logging:
- raw prompt input
- raw LLM response
- parsed decision
- MT5 order request
- MT5 execution result
- timestamps
- position state after execution

#### 9. `main`
Main app runner that ties everything together.

---

## Suggested Folder Structure

```text
xauusd-llm-mt5/
├── README.md
├── requirements.txt
├── .env.example
├── src/
│   ├── main.py
│   ├── config.py
│   ├── mt5_connector.py
│   ├── market_snapshot.py
│   ├── llm_engine.py
│   ├── decision_schema.py
│   ├── executor.py
│   ├── scheduler.py
│   └── logger.py
├── logs/
│   ├── decisions.jsonl
│   ├── orders.jsonl
│   └── errors.log
└── docs/
    └── architecture.md
```

---

## Runtime Flow

Each cycle should work like this:

1. App waits for a new M5 candle close on XAUUSD
2. App pulls latest market data from MT5
3. App builds a compact structured market snapshot
4. App sends the snapshot to the OpenAI model
5. Model returns strict JSON
6. App validates and parses JSON
7. If decision is `HOLD`, do nothing and log it
8. If decision is `BUY` or `SELL`, send a market order to MT5 demo
9. Save all logs
10. Wait for the next candle close

---

## LLM Decision Contract
The LLM should not return free text outside the schema.

### Required output behavior
The model must return exactly one of:
- `BUY`
- `SELL`
- `HOLD`

### Suggested response schema

```json
{
  "action": "BUY",
  "confidence": 0.82,
  "lot_size": 0.01,
  "stop_loss": 2318.50,
  "take_profit": 2334.00,
  "reason": "Bullish short-term momentum with supportive candle structure."
}
```

### Notes
- `HOLD` should be valid and common
- `reason` should stay short
- `lot_size` should be fixed or bounded in config
- `stop_loss` and `take_profit` can be nullable if omitted intentionally

---

## Prompt Design
Use a consistent prompt and structured input.

### Input package to the model
For each decision cycle, provide:
- symbol
- timeframe
- latest bid/ask
- spread
- current open position
- last 30 to 50 candles
- optional indicators
- clear instruction to return JSON only

### System prompt idea
The model should be framed as:
- an autonomous **demo trading decision engine**
- specialized only for **XAUUSD**
- limited to a **single timeframe**
- required to output valid JSON only
- allowed to choose `HOLD` when uncertain

---

## Prompt for AI to Build the Full Project
Use the prompt below with an AI coding assistant to generate the entire codebase.

---

# MASTER BUILD PROMPT

You are a senior Python engineer and quantitative trading systems builder.

Build a full local project for **macOS** that automates **XAUUSD trading on a MetaTrader 5 demo account** using **Python** and the **OpenAI API**.

## Project requirements
The system must:
- connect to a locally running **MetaTrader 5 terminal**
- trade **XAUUSD only**
- run on **M5 timeframe**
- trigger exactly once per **new candle close**
- use the **OpenAI API** to decide whether to `BUY`, `SELL`, or `HOLD`
- execute market orders automatically in **MT5 demo account only**
- log every decision and every execution result
- run as a clean modular Python project

## Functional requirements
Create the following modules:
- `config.py`
- `mt5_connector.py`
- `market_snapshot.py`
- `llm_engine.py`
- `decision_schema.py`
- `executor.py`
- `scheduler.py`
- `logger.py`
- `main.py`

## Architecture requirements
1. `mt5_connector.py`
   - initialize and shut down MT5 connection
   - verify symbol availability for XAUUSD
   - fetch latest 50 candles on M5
   - fetch live tick data
   - fetch account info
   - fetch current open positions for XAUUSD
   - send market order requests with optional SL/TP
   - return clear error messages

2. `market_snapshot.py`
   - transform raw MT5 data into a structured snapshot
   - include current bid, ask, spread
   - include OHLCV summary from recent candles
   - include simple indicators such as SMA 10, SMA 20, RSI 14, ATR 14
   - include current position status
   - output a compact dictionary suitable for prompting

3. `decision_schema.py`
   - define a strict response schema for the LLM
   - required fields:
     - `action`: one of `BUY`, `SELL`, `HOLD`
     - `confidence`: float from 0 to 1
     - `lot_size`: float
     - `stop_loss`: float or null
     - `take_profit`: float or null
     - `reason`: string
   - include validation helpers

4. `llm_engine.py`
   - build a clean prompt for the OpenAI API
   - use a current OpenAI Python SDK approach
   - enforce structured JSON output
   - parse and validate the model response
   - support configurable model name through env var
   - raise helpful errors if output is invalid

5. `executor.py`
   - convert validated LLM decision into MT5 order request
   - support `BUY`, `SELL`, `HOLD`
   - skip execution on `HOLD`
   - use configurable fixed lot size by default
   - optionally use LLM lot size if enabled by config
   - support SL and TP
   - prevent duplicate order submission in the same cycle

6. `scheduler.py`
   - detect new M5 candle close for XAUUSD
   - trigger exactly once per candle
   - avoid duplicate execution during the same candle

7. `logger.py`
   - save logs in `logs/`
   - write JSONL entries for:
     - input snapshot
     - LLM raw output
     - parsed decision
     - execution request
     - execution result
     - errors

8. `main.py`
   - initialize all components
   - run an infinite loop waiting for each new candle close
   - collect data
   - build prompt
   - request LLM decision
   - execute in MT5 demo
   - log everything
   - handle exceptions without crashing the loop

## Configuration requirements
Create a `.env.example` with:
- `OPENAI_API_KEY=`
- `OPENAI_MODEL=`
- `TRADE_SYMBOL=XAUUSD`
- `TIMEFRAME=M5`
- `FIXED_LOT_SIZE=0.01`
- `USE_MODEL_LOT_SIZE=false`
- `MAX_SPREAD_POINTS=`
- `ENABLE_TRADING=true`
- `DEMO_ONLY=true`
- `LOG_DIR=logs`

Also include config flags for:
- one-position-only mode
- allow reversal mode
- maximum slippage
- optional confidence threshold

## Decision policy requirements
The LLM must behave as an autonomous demo trading agent.

Use a prompt that tells the model:
- it is trading **XAUUSD only**
- timeframe is **M5**
- it must return only valid JSON
- it can choose `HOLD` whenever uncertain
- it should make a short-term directional decision for the next candle window
- it must keep `reason` concise
- it must not output markdown

## Execution requirements
- market order only
- one open position at a time by default
- if there is already an open position, configurable behavior:
  - either ignore same-direction entries
  - or close and reverse if opposite direction is signaled
- use MT5-compatible order filling settings where possible
- validate symbol info before execution
- fail safely on execution errors

## Logging requirements
For every cycle, log:
- timestamp
- symbol
- timeframe
- snapshot payload
- prompt text or prompt variables
- raw model response
- parsed decision
- order request
- MT5 response
- any exception stack trace

## Code quality requirements
- Python 3.11+
- modular and readable
- type hints everywhere reasonable
- docstrings for public functions
- helpful comments only where needed
- no giant single-file script
- no hardcoded API keys
- clean error handling
- production-style project layout

## Deliverables
Generate:
1. complete source code files
2. `requirements.txt`
3. `.env.example`
4. `README.md`
5. clear setup instructions for macOS
6. clear instructions for connecting to MT5 terminal
7. instructions for running in demo mode

## Important constraints
- this is for **demo account testing only**
- build around **MetaTrader5 Python package**
- do not build a web app
- do not use Docker unless optional
- do not include live trading brokerage integrations beyond MT5
- do not add unnecessary UI
- focus on a working local automation loop

Now generate the full project.

---

## Additional Prompt for Improving the Strategy Prompt
After the project exists, use this second prompt to refine only the LLM decision logic.

# STRATEGY PROMPT REFINER

Improve the prompt used for the LLM trading decision engine for **XAUUSD on M5**.

Goals:
- keep output strictly JSON
- improve decision consistency
- reduce overtrading
- encourage `HOLD` when signal quality is weak
- make reasons concise and useful

Constraints:
- the model can only return `BUY`, `SELL`, or `HOLD`
- it receives recent candles, spread, indicators, and current position info
- it must not output markdown
- it must not output extra explanation outside JSON
- it should focus on short-term directional bias only

Return:
1. improved system prompt
2. improved user prompt template
3. strict JSON schema suggestion
4. suggestions for reducing noisy decisions

---

## Suggested Development Sequence
Build in this order:

1. MT5 connectivity
2. market data pull for XAUUSD
3. candle-close detection
4. OpenAI decision call
5. JSON validation
6. order execution in MT5 demo
7. logging
8. loop stability improvements

---

## Testing Plan
### Stage 1: connection test
- confirm MT5 terminal is reachable
- confirm XAUUSD symbol is visible and selectable

### Stage 2: data test
- fetch candles successfully
- fetch tick and spread successfully

### Stage 3: decision test
- generate a snapshot
- send to model
- get valid JSON back

### Stage 4: execution test
- place one small demo trade manually through the system
- verify it appears in MT5

### Stage 5: automation test
- run for multiple candle cycles
- confirm no duplicate orders per candle
- confirm all actions are logged

---

## Future Improvements
Once the first version works, possible upgrades include:
- M15 mode
- multi-symbol support
- session filters
- news filter input
- trailing stop logic
- result analytics dashboard
- self-review prompts
- confidence-based position sizing

---

## Setup Notes for macOS
Because this project uses MT5 on macOS, the terminal must already be installed, logged in, and running before the Python bot starts.

Before running the bot:
- install MT5 on your Mac
- log into your broker demo account
- make sure XAUUSD is available in Market Watch
- keep the terminal open
- test that the Python environment can access the `MetaTrader5` package successfully

---

## Final Recommendation
Start simple:
- XAUUSD only
- M5 only
- fixed 0.01 lot
- one position at a time
- market order only
- log everything

Do not optimize too early.
First make sure the full loop works end to end.

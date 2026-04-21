# AI Agent Renegotiation

A study project built with **LangChain** and **LangGraph** that simulates an AI-powered debt renegotiation assistant. The agent uses mocked customer and offer data to guide users through a debt renegotiation flow — transparently, safely, and in compliance with BACEN regulations and the Código de Defesa do Consumidor.

## Architecture

The agent is implemented as a **LangGraph StateGraph** with the following nodes:

```
START
  └─► input_validation        # Rule-based guard: checks message length, empty inputs, harmful content
        └─► input_validation_agent  # LLM-based guard: detects manipulation, language mismatch, etc.
              └─► reneg_agent       # Main renegotiation agent (GPT-4.1) with tool access
                    ├─► tools       # Tool execution node
                    └─► output_val_agent  # LLM validates the agent's response before delivery
                          └─► END
```

### Tools available to the agent

| Tool | Description |
|---|---|
| `get_available_debts` | Fetches overdue debts for the current customer from a CSV file |
| `get_available_offers` | Retrieves renegotiation offers available for given debt IDs |
| `filter_offers` | Filters offers using pandas query expressions |
| `double_check_offer` | Validates that a presented offer actually exists in the data |
| `calculator` | Evaluates safe arithmetic expressions (no `eval`) |

### Validation layers

1. **First input layer** (rule-based): blocks messages that are too long (>600 chars), empty, or match harmful content patterns.
2. **Second input layer** (LLM-based): uses `gpt-4.1-nano` with structured output to detect manipulation attempts, language mismatches, and prompt injection.
3. **Output validation layer** (LLM-based): reviews the agent's response before it reaches the user and can route back to the `reneg_agent` with feedback if the message is not approved.

## Project Structure

```
.
├── pyproject.toml
├── src/
│   ├── graph.py                  # Graph entrypoint (CLI mode)
│   ├── streamlit_app.py          # Streamlit chat UI
│   └── agent/
│       └── utils/
│           ├── state.py          # LangGraph state and Pydantic schemas
│           ├── nodes.py          # Node functions (validation + agent)
│           ├── tools.py          # LangChain tools
│           ├── prompts.py        # System prompts
│           └── dummy-data/
│               ├── dummy-debts.csv
│               ├── dummy-offers.csv
│               └── generate_offers.py
```

## Prerequisites

- Python 3.12+
- An OpenAI API key (the agent uses `gpt-4.1` and `gpt-4.1-nano`)

## Setup

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd ai-agent-renegotiation
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**

   ```bash
   pip install -e .
   ```

   > The project uses `pyproject.toml`. Core dependencies: `langchain`, `langgraph`, `langchain-openai`, `streamlit`, `pandas`, `python-dotenv`.

4. **Configure environment variables**

   Create a `.env` file at the project root:

   ```env
   OPENAI_API_KEY=sk-...
   ```

## Running the project

### Option 1 — Streamlit UI (recommended)

```bash
streamlit run src/streamlit_app.py
```

Open the URL shown in the terminal (usually `http://localhost:8501`).

### Option 2 — CLI

```bash
python -m src.graph
```

Type your message at the `User:` prompt. Enter `quit` or `exit` to stop.

## Dummy data

The `dummy-data/` folder contains pre-generated CSV files that simulate a real database:

- **`dummy-debts.csv`** — overdue debts per customer (lending and credit-card products).
- **`dummy-offers.csv`** — renegotiation offers per debt (financing or single-payment, with discount percentages and expiration dates).

The default `customer_id` used in the config is `c1a2b3d4-e5f6-7890-abcd-ef1234567890`. You can change it in `src/graph.py` under the `config` dict.

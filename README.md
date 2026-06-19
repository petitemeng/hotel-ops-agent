# Hotel Ops Assistant — AI Agent with Tool Calling

A small AI agent that answers hotel operations questions (occupancy, arrivals,
revenue) by calling tools that query a database — a simplified version of the
"AI harness" pattern: **LLM + tools + memory + guardrails + real data**.

## Why this project

Hotels run on fragmented data (PMS, RMS, POS, emails, spreadsheets). This
project simulates that with a small SQLite "PMS" database and builds an agent
on top of it that can answer natural-language questions by calling the right
tool and reasoning over real data — not guessing.

## Architecture

```
User question
     │
     ▼
┌─────────────────┐
│   LLM (agent)    │  Decides which tool to call based on the question
│  + system prompt │  System prompt = guardrails (hotel-ops only)
└────────┬─────────┘
         │ function call
         ▼
┌─────────────────┐
│     Tools        │  get_occupancy, get_free_rooms,
│  (tools.py)      │  get_todays_arrivals_departures, calculate_revenue
└────────┬─────────┘
         │ SQL query
         ▼
┌─────────────────┐
│   hotel.db       │  SQLite "PMS": rooms + bookings tables
│   (SQLite)       │
└─────────────────┘
         │
         ▼
   Tool result → fed back to LLM → natural language answer
```

## Features

- **Tool calling**: agent picks from 4 tools based on the question
- **Real data**: tools query an actual SQLite database, no hardcoded answers
- **Memory**: keeps last 10 messages of conversation history
- **Guardrails**: system prompt restricts the agent to hotel-ops questions only

## Example questions

- "How many rooms are free tonight?"
- "Who's arriving today?"
- "What's our occupancy rate right now?"
- "How much revenue will we make in the next 3 days?"
- "What's the capital of France?" → politely declines (guardrail)

## Setup

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=your_key_here

python setup_db.py    # creates hotel.db with sample data
python test_tools.py  # sanity-check the tools (no API key needed)
python agent.py       # start chatting with the agent
```

## Tech stack

- Python
- OpenAI API (function/tool calling)
- SQLite

## Possible extensions

- Add a `book_room` tool (write actions, with confirmation guardrail)
- Swap SQLite for Postgres
- Add a simple FastAPI wrapper + small web UI
- Add evals: a set of test questions with expected tool calls

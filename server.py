"""
server.py
FastAPI web server wrapping the Hotel Ops Agent.
Serves the chat UI and exposes a /chat endpoint.

Run:
    pip install fastapi uvicorn
    export OPENAI_API_KEY=your_key
    python setup_db.py
    python server.py
"""

import json
import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI
from tools import TOOLS
from datetime import date

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = f"""You are an AI assistant for hotel operations staff. Today's date is {date.today().isoformat()}.

You help staff quickly answer questions about:
- Room occupancy and availability
- Today's arrivals and departures
- Revenue for a given period

Rules:
- Only answer questions related to this hotel's operations data.
- If asked something unrelated, politely say you can only help with hotel operations questions.
- Always use the provided tools to get real data — never guess numbers.
- Keep answers concise and use bullet points for lists.
- If the user says "today", omit the date argument so the tool defaults to today.
"""

app = FastAPI()

# In-memory session store (resets on server restart)
sessions: dict[str, list] = {}


def build_tool_schema():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": spec["description"],
                "parameters": spec["parameters"],
            },
        }
        for name, spec in TOOLS.items()
    ]


def run_agent(user_message: str, history: list) -> tuple[str, list]:
    messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + history
        + [{"role": "user", "content": user_message}]
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=build_tool_schema(),
    )

    msg = response.choices[0].message

    if msg.tool_calls:
        messages.append(msg)
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments or "{}")
            try:
                result = TOOLS[tool_name]["function"](**args)
            except Exception as e:
                result = {"error": str(e)}
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            })
        final = client.chat.completions.create(model=MODEL, messages=messages)
        reply = final.choices[0].message.content
    else:
        reply = msg.content

    new_history = history + [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": reply},
    ]
    return reply, new_history[-10:]


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.post("/chat")
async def chat(req: ChatRequest):
    history = sessions.get(req.session_id, [])
    reply, new_history = run_agent(req.message, history)
    sessions[req.session_id] = new_history
    return {"reply": reply}


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("ui.html") as f:
        return f.read()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

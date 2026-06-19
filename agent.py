"""
agent.py
Hotel Ops Assistant using Google Gemini (free tier).

Architecture:
- Uses Gemini's function-calling to let the LLM decide which tool to use
- Tools query a local SQLite "PMS" (hotel.db) for real data
- Keeps short conversation memory (last N messages)
- Has a guardrail: only answers hotel-ops questions

Run:
    export GEMINI_API_KEY=your_key_here
    python setup_db.py
    python agent.py
"""

import json
import os
import google.generativeai as genai
from tools import TOOLS

genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

SYSTEM_PROMPT = """You are an AI assistant for hotel operations staff.

You help staff quickly answer questions about:
- Room occupancy and availability
- Today's arrivals and departures
- Revenue for a given period

Rules:
- Only answer questions related to this hotel's operations data.
- If asked something unrelated, politely say you can only help with hotel operations questions.
- Always use the provided tools to get real data — never guess numbers.
- Keep answers concise and easy to scan (use bullet points for lists).
- Dates are in YYYY-MM-DD format. If the user says "today", omit the date argument.
"""


def build_gemini_tools():
    """Convert our TOOLS dict into Gemini's function declaration format."""
    declarations = []
    for name, spec in TOOLS.items():
        declarations.append(
            genai.protos.FunctionDeclaration(
                name=name,
                description=spec["description"],
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={
                        k: genai.protos.Schema(
                            type=genai.protos.Type.STRING,
                            description=v.get("description", ""),
                        )
                        for k, v in spec["parameters"].get("properties", {}).items()
                    },
                    required=spec["parameters"].get("required", []),
                ),
            )
        )
    return [genai.protos.Tool(function_declarations=declarations)]


def run_agent(user_message: str, history: list[dict]) -> tuple[str, list[dict]]:
    """
    Runs one turn of the agent.
    history = list of {"role": "user"|"model", "parts": [text]} dicts
    """
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        system_instruction=SYSTEM_PROMPT,
        tools=build_gemini_tools(),
    )

    chat = model.start_chat(history=history)
    response = chat.send_message(user_message)

    # Handle tool calls
    reply_text = ""
    for part in response.parts:
        if fn := part.function_call:
            tool_name = fn.name
            args = dict(fn.args)

            if tool_name not in TOOLS:
                result = {"error": f"Unknown tool: {tool_name}"}
            else:
                try:
                    result = TOOLS[tool_name]["function"](**args)
                except Exception as e:
                    result = {"error": str(e)}

            # Send tool result back to model
            tool_response = chat.send_message(
                genai.protos.Content(
                    parts=[genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={"result": result},
                        )
                    )]
                )
            )
            reply_text = tool_response.text
        elif part.text:
            reply_text = part.text

    # Update memory (keep last 10 exchanges)
    new_history = list(chat.history)[-10:]

    return reply_text, new_history


def main():
    print("Hotel Ops Assistant (Gemini) — type 'exit' to quit\n")
    history = []

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        try:
            reply, history = run_agent(user_input, history)
            print(f"\nAssistant: {reply}\n")
        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    main()

AI Log Analyzer & Troubleshooting Agent

An automated technical support workflow built with Python, FastAPI, and Google Gemini that parses raw application logs, isolates error stack traces, generates root-cause hypotheses, and programmatically validates AI-suggested fixes before surfacing them.

Key Features

• Automated Log Parsing: Extracts ERROR, CRITICAL, and multi-line stack traces from noisy log files.
• Structured Root-Cause Analysis (RCA): Uses LLM structured outputs (Pydantic schemas) to enforce consistent diagnostic reports (Error Type, Hypothesis, Root Cause, Suggested Fix, Confidence Score).
• Guardrail & Validation Layer: Verifies AI-generated solutions instead of accepting them blindly:
	• Validates Python fixes using ast.parse().
	• Validates JSON payloads using json.loads().
	• Blocks destructive SQL queries (DROP, TRUNCATE, DELETE) and flags low-confidence predictions (< 0.65) for human escalation.
• REST API Ready: Exposes a /analyze-log FastAPI endpoint for integration into CI/CD pipelines or support ticketing workflows.

Tech Stack

• Language: Python 3.10+
• AI / LLM: Google GenAI SDK (gemini-3.5-flash-lite)
• Backend & Validation: FastAPI, Pydantic, Python ast

Quick Start


1. Clone & Install Dependencies

bash
git clone https://github.com/Pranathi80239/ai-log-troubleshooting-agent.git
cd ai-log-troubleshooting-agent
pip install -r requirements.txt
Use code with caution.

2. Set Your API Key

Get a free API key from Google AI Studio and set it in your terminal:

# Windows (PowerShell)
$env:GEMINI_API_KEY="your_API_key"

# Windows (Command Prompt)
set GEMINI_API_KEY="your_API_key"

# Linux/macOS
export GEMINI_API_KEY="your_API_key"


3. Run via CLI or FastAPI Server

Run locally on sample logs:

python main.py

Start the FastAPI server:

uvicorn main:app --reload

Visit http://127.0.0.1:8000/docs to test the /analyze-log endpoint interactively.


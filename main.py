import json
import os
import re
import ast
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="AI Log Analyzer & Troubleshooting Agent")

# Initialize Gemini client (automatically reads GEMINI_API_KEY from environment)
client = genai.Client()


class DiagnosisReport(BaseModel):
    error_type: str = Field(description="Category of error (e.g., DatabaseError, APIError, SyntaxError)")
    root_cause: str = Field(description="Clear technical explanation of why the error occurred")
    hypothesis: str = Field(description="Diagnostic hypothesis used to isolate the issue")
    suggested_fix: str = Field(description="Actionable code, SQL, or configuration fix")
    fix_language: str = Field(description="Language of the suggested fix: python, sql, json, or text")
    confidence_score: float = Field(description="Confidence score between 0.0 and 1.0")


class VerifiedResponse(BaseModel):
    raw_log_snippet: str
    diagnosis: DiagnosisReport
    validation_passed: bool
    validation_notes: str


def extract_error_blocks(log_text: str) -> List[str]:
    """Filters raw logs to isolate ERROR/CRITICAL lines along with stack trace context."""
    lines = log_text.splitlines()
    blocks = []
    current_block = []

    for line in lines:
        if any(level in line for level in ["ERROR", "CRITICAL", "Exception", "Traceback"]):
            if current_block:
                blocks.append("\n".join(current_block))
            current_block = [line]
        elif current_block and (line.startswith(" ") or line.startswith("\t") or "Caused by:" in line):
            current_block.append(line)
        else:
            if current_block:
                blocks.append("\n".join(current_block))
                current_block = []

    if current_block:
        blocks.append("\n".join(current_block))

    return blocks if blocks else [log_text[-1500:]]


def validate_ai_solution(diagnosis: DiagnosisReport) -> tuple[bool, str]:
    """
    Validates AI-generated output rather than accepting it blindly.
    Checks confidence thresholds and verifies syntax for Python/JSON fixes.
    """
    if diagnosis.confidence_score < 0.65:
        return False, f"Low confidence score ({diagnosis.confidence_score}). Escalate to human engineer."

    code = diagnosis.suggested_fix.strip()
    lang = diagnosis.fix_language.lower()

    if lang == "python":
        try:
            ast.parse(code)
            return True, "Python syntax verified via AST parser."
        except SyntaxError as e:
            return False, f"AI generated invalid Python syntax: {e}"

    if lang == "json":
        try:
            json.loads(code)
            return True, "JSON structure verified."
        except json.JSONDecodeError as e:
            return False, f"AI generated malformed JSON: {e}"

    if lang == "sql":
        if re.search(r"\b(DROP\s+TABLE|TRUNCATE|DELETE\s+FROM\s+\w+\s*;)\b", code, re.IGNORECASE):
            return False, "Blocked potentially destructive SQL command."
        return True, "SQL safety check passed."

    return True, "Schema and confidence checks passed."


def analyze_log_snippet(snippet: str) -> VerifiedResponse:
    prompt = f"""
    You are a Senior Site Reliability & Technical Support Engineer.
    Analyze the following application error log. Formulate a diagnostic hypothesis,
    identify the root cause, and provide a clean, directly usable fix.

    Log Snippet:
    {snippet}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DiagnosisReport,
            temperature=0.2,
        ),
    )

    diagnosis = DiagnosisReport.model_validate_json(response.text)
    is_valid, notes = validate_ai_solution(diagnosis)

    return VerifiedResponse(
        raw_log_snippet=snippet,
        diagnosis=diagnosis,
        validation_passed=is_valid,
        validation_notes=notes,
    )


@app.post("/analyze-log", response_model=List[VerifiedResponse])
def analyze_log_endpoint(log_content: str):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY environment variable not set.")

    blocks = extract_error_blocks(log_content)
    results = [analyze_log_snippet(block) for block in blocks]
    return results


if __name__ == "__main__":
    sample_file = "sample_error.log"
    if os.path.exists(sample_file):
        with open(sample_file, "r") as f:
            logs = f.read()
        print("Running AI Troubleshooting Agent on sample_error.log...\n")
        for idx, res in enumerate(analyze_log_endpoint(logs), 1):
            print(f"--- Issue #{idx}: {res.diagnosis.error_type} ---")
            print(f"Hypothesis : {res.diagnosis.hypothesis}")
            print(f"Root Cause : {res.diagnosis.root_cause}")
            print(f"Fix ({res.diagnosis.fix_language}): {res.diagnosis.suggested_fix}")
            print(f"Validation : {'PASSED' if res.validation_passed else 'FAILED'} ({res.validation_notes})\n")

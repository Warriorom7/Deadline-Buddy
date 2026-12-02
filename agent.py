
import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key not found. Check your .env file.")

client = genai.Client(api_key=API_KEY)


def analyze_notice(notice_text):

    prompt = f"""
    You are Deadline-Buddy, an AI assistant for college students.

    Analyze this college notice and extract useful information.

    Return ONLY valid JSON in this exact format:

    {{
        "summary": "Short notice summary",
        "tasks": [
            {{
                "title": "Task title",
                "deadline": "YYYY-MM-DD or Not mentioned",
                "priority": "High, Medium, or Low",
                "description": "What the student needs to do"
            }}
        ],
        "fees": "Fee amount or Not mentioned"
    }}

    Rules:
    - Never invent dates or fee amounts.
    - Use YYYY-MM-DD date format.
    - If no task is mentioned, return an empty tasks list.
    - Return JSON only, without Markdown.

    Notice:
    {notice_text}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)

from tools import save_task


def process_notice(notice_text):
    """Analyze a notice and save extracted tasks."""

    result = analyze_notice(notice_text)

    saved_tasks = []

    for task in result.get("tasks", []):
        saved = save_task(
            title=task["title"],
            deadline=task["deadline"],
            priority=task["priority"],
            description=task["description"]
        )

        saved_tasks.append(saved)

    return {
        "summary": result["summary"],
        "fees": result["fees"],
        "saved_tasks": saved_tasks
    }

import json
import re
from app.nlp.llm_client import LLMClient
from app.models.task import Task


class TaskExtractor:

    def __init__(self):
        self.llm = LLMClient()

    def extract_tasks(self, transcript: str):

        prompt = f"""
Extract all tasks from the text.

Return STRICTLY in JSON format:
[
  {{
    "task": "...",
    "owner": "...",
    "deadline": "..."
  }}
]

Text:
{transcript}
"""

        response = self.llm.generate(prompt)

        print("LLM RAW RESPONSE:", response)

        try:
            # Extract JSON even if model adds extra text
            match = re.search(r"\[.*\]", response, re.DOTALL)
            if not match:
                return []

            json_text = match.group()

            parsed = json.loads(json_text)

            return [Task(**t) for t in parsed]

        except Exception as e:
            print("Parsing error:", e)
            return []
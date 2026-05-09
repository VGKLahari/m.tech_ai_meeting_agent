import requests
import json


class LLMClient:

    def __init__(self):
        self.url = "http://localhost:11434/api/generate"

    def generate(self, prompt: str):

        payload = {
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        }

        response = requests.post(self.url, json=payload)

        data = response.json()

        # 🔥 PRINT REAL RESPONSE
        print("OLLAMA RESPONSE:", data)

        if "response" not in data:
            return "[]"

        return data["response"]
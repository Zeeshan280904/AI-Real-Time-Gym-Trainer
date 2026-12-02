from google.genai import types
from services.config.workout_config import PROMPT


class LLMCoach:
    def __init__(self, gemini_client):
        self.client = gemini_client
        self.system_prompt = PROMPT

    def give_feedback(self, event, issue):
        prompt = f"Event: {event}"

        if issue:
            prompt += f"\nForm Issue: {issue}"

        response = self.client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=self.system_prompt,
                temperature=0.7,
                max_output_tokens=60,
            ),
        )

        return (response.text or "").strip()
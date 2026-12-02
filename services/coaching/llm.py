from services.config.workout_config import PROMPT

class LLMCoach:
    def __init__(self, gemini_client):
        self.client = gemini_client
        self.history = [] 
        self.system_prompt = PROMPT

    def give_feedback(self, event, issue):
        prompt = f"Event: {event}"

        if issue:
            prompt+= f"Form Issue: {issue}"

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.history[-10],
            {"role":"user", "content":prompt}
        ]

        response = self.client.chat.completions.create(
            model="gemini-3.6-flash",
            messages=messages
        )

        text = response.choices[0].message.text.strip()

        self.history.append({"role": "assistant", "content": text})

        return text
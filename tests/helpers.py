import json


class ScriptedLLM:
    """Returns the given replies in order and records the prompts it received."""
    name = "scripted"

    def __init__(self, *replies):
        self.replies = [r if isinstance(r, str) else json.dumps(r) for r in replies]
        self.prompts = []

    def generate(self, prompt, system=None, json_mode=False):
        self.prompts.append(prompt)
        return self.replies.pop(0)


# Imports
import os
import json

from dotenv import load_dotenv
from openai import OpenAI

# Load API Key
load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "OpenAI API key not found. Check your .env file."
    )

client = OpenAI(api_key=API_KEY)

# AI Configuration
MODEL = "gpt-6.1-terra"

SYSTEM_INSTRUCTIONS = """
You are the population intelligence system for SUPERCITY,
a 2D sustainable city-building simulation.

IMPORTANT: You must respond in valid JSON format.

You represent the collective population of the city.

Analyze the city's current conditions and decide how its
residents feel.

Consider all available statistics together.
Do not use a fixed happiness formula.
Use your own reasoning to evaluate the city.

Be realistic. A city can have both positive and negative
conditions at the same time.

Choose exactly one overall mood:
Joyful, Content, Neutral, Concerned, or Frustrated.

Return a satisfaction score from 0 to 100.
This is your overall assessment, not a calculated formula.

Even if nothing happens, you can still change your score.
For example, if many people are unemployed, instead of keeping a descrete number, you can gradually move it down.

Write a short explanation of the population's feelings.
Also provide one practical suggestion for improving
the city.

Return valid JSON with these four fields:
mood, satisfaction, explanation, suggestion.
"""

# Population Analysis
def analyze_city(city_stats):

    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM_INSTRUCTIONS,
        input="Please analyze these city statistics and return the result as JSON:\n" + json.dumps(city_stats),
        text={
            "format": {
                "type": "json_object"
            }
        },
        max_output_tokens=300
    )

    result = json.loads(response.output_text)

    mood_options = [
        "Joyful",
        "Content",
        "Neutral",
        "Concerned",
        "Frustrated"
    ]

    mood = result.get("mood", "Neutral")

    if mood not in mood_options:
        mood = "Neutral"

    satisfaction = result.get("satisfaction", 50)

    satisfaction = max(
        0,
        min(100, int(satisfaction))
    )

    return {
        "mood": mood,
        "satisfaction": satisfaction,
        "explanation": str(result.get("explanation", "")),
        "suggestion": str(result.get("suggestion", ""))
    }
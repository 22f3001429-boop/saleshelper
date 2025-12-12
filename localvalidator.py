# local_validator.py

import re
import json
from transformers import pipeline
from difflib import SequenceMatcher


def extract_json(text: str):
    """
    Extract a valid JSON block from the LLM output.
    """
    try:
        match = re.search(r"\{[\s\S]*?\}", text)
        if match:
            return json.loads(match.group(0))
    except Exception as e:
        print("⚠️ JSON parsing error:", e)

    return {"raw_output": text.strip()}


class LocalValidator:
    def __init__(self, model_name="Llama-model"):
        print(f"📦 Loading Llama-2 model: {model_name}")

        try:
            self.pipe = pipeline(
                "text-generation",
                model=model_name,
                device_map="auto",      # GPU/CPU auto-detect
                torch_dtype="auto",
                max_new_tokens=200
            )
        except Exception as e:
            print("❌ Could not load Llama-2:", e)
            print("⚠️ Fallback: Using fuzzy matching only.")
            self.pipe = None

    def validate(self, product_name: str, competitor_title: str, source: str):
        """
        Validate whether competitor product matches our product.
        """

        def fuzzy_fallback():
            similarity = SequenceMatcher(
                None,
                product_name.lower(),
                competitor_title.lower()
            ).ratio()

            return {
                "match": similarity >= 0.70,
                "confidence": round(similarity, 2),
                "reason": "Fuzzy match fallback (LLM unavailable)."
            }

        if self.pipe is None:
            return fuzzy_fallback()

        prompt = f"""
You are a strict product matching AI.
Compare the two product names and return ONLY a JSON object. 
No text outside JSON.

Our product: "{product_name}"
Competitor product: "{competitor_title}"
Source: "{source}"

Output JSON format:
{{
  "match": true/false,
  "confidence": number between 0 and 1,
  "reason": "short explanation"
}}
"""

        try:
            response = self.pipe(
                prompt,
                max_new_tokens=150,
                do_sample=False,
                temperature=0.0
            )[0]["generated_text"]

            parsed = extract_json(response)

            if "raw_output" in parsed:
                return fuzzy_fallback()

            return parsed

        except Exception as e:
            print("⚠️ Validator Error:", e)
            return fuzzy_fallback()

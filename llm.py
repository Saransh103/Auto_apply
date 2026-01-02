from openai import OpenAI
import streamlit as st
import re
import json

import re
import json
import re
import json
import re
from typing import Any, Dict


def extract_valid_json(llm_output: str) -> Dict[str, Any]:
    """
    Robustly extracts and fixes JSON from LLM output.
    Handles markdown, malformed JSON, and common LLM mistakes.
    Returns a valid Python dict or raises ValueError.
    """

    if not llm_output or not isinstance(llm_output, str):
        raise ValueError("Invalid input: LLM output must be a non-empty string")

    text = llm_output.strip()

    # --------------------------------------------------
    # 1. Try direct JSON parse (best case)
    # --------------------------------------------------
    try:
        return json.loads(text)
    except Exception:
        pass

    # --------------------------------------------------
    # 2. Extract JSON from markdown blocks ```json or ```
    # --------------------------------------------------
    code_block_patterns = [
        r"```json\s*(\{.*?\})\s*```",
        r"```\s*(\{.*?\})\s*```",
    ]

    json_str = None
    for pattern in code_block_patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            json_str = match.group(1)
            break

    # --------------------------------------------------
    # 3. Fallback: extract first {...} block heuristically
    # --------------------------------------------------
    if json_str is None:
        brace_stack = []
        start = None
        for i, ch in enumerate(text):
            if ch == "{":
                if not brace_stack:
                    start = i
                brace_stack.append(ch)
            elif ch == "}":
                if brace_stack:
                    brace_stack.pop()
                    if not brace_stack and start is not None:
                        json_str = text[start:i + 1]
                        break

    if json_str is None:
        raise ValueError("No JSON object found in LLM output")

    # --------------------------------------------------
    # 4. Normalize common LLM JSON issues
    # --------------------------------------------------
    fixed = json_str

    # Normalize smart quotes
    fixed = fixed.replace("“", '"').replace("”", '"').replace("’", "'")

    # Convert single quotes to double quotes (careful heuristic)
    fixed = re.sub(r"(?<!\\)'", '"', fixed)

    # Remove trailing commas
    fixed = re.sub(r",\s*([}\]])", r"\1", fixed)

    # Escape raw newlines inside strings
    fixed = re.sub(
        r'(".*?")',
        lambda m: m.group(1).replace("\n", "\\n"),
        fixed,
        flags=re.DOTALL,
    )

    # --------------------------------------------------
    # 5. Final parse attempt
    # --------------------------------------------------
    try:
        return json.loads(fixed)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Failed to parse JSON after normalization.\nError: {e}\n\nExtracted:\n{fixed}"
        )



def call_llm(prompt):
    """
    Calls the LLM using OpenRouter API with safe exception handling.
    Returns the model output string OR an error message.
    """
    try:
        # load_dotenv()
        # api_key = os.getenv("API_KEY")
        base_url=st.secrets["open_ai_endpoint"]
        api_key = st.secrets["open_ai_key"]
        model=st.secrets["open_ai_model"]
        # print("Base URL",base_url)
        # print("api_key",api_key)
        # print("model",model)
        if not api_key:
            return "❌ ERROR: Missing API_KEY in .env file."

        client = OpenAI(
            base_url=base_url,
            api_key=api_key,
        )

        # ------------------------------
        # API CALL
        # ------------------------------
        # print("[this is the prompt input]",prompt)
        try:
            response = client.chat.completions.create(
                model=model, 
                # response_format={type: 'json_object'},
                messages=[{"role": "user", "content": prompt}],
                extra_body={
                    "reasoning": {"enabled": True},
                    "temprature":{"value":0.1}
                    # "response_format": {"type": "json_object"}
                }
            )
        except Exception as e:
            return f"❌ ERROR: Failed to call LLM API → {str(e)}"

        # ------------------------------
        # VALIDATE RESPONSE
        # ------------------------------
        try:
            output = response.choices[0].message.content
            print("Raw LLM output:", repr(output))  # Debug: print raw output
            output = extract_valid_json(output)
            print("Parsed output:", output, type(output))
            if not output:
                return "❌ ERROR: Empty response received from LLM."
        except Exception as e:
            print(f"❌ ERROR: Invalid response format → {str(e)}")
            return f"❌ ERROR: Invalid response format → {str(e)}"

        return output

    except Exception as e:
        return f"❌ Unexpected error inside call_llm(): {str(e)}"

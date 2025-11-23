from openai import OpenAI
import streamlit as st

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
        if not api_key:
            return "❌ ERROR: Missing API_KEY in .env file."

        client = OpenAI(
            base_url=base_url,
            api_key=api_key,
        )

        # ------------------------------
        # API CALL
        # ------------------------------
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                extra_body={"reasoning": {"enabled": True}}
            )
        except Exception as e:
            return f"❌ ERROR: Failed to call LLM API → {str(e)}"

        # ------------------------------
        # VALIDATE RESPONSE
        # ------------------------------
        try:
            output = response.choices[0].message.content
            if not output:
                return "❌ ERROR: Empty response received from LLM."
        except Exception as e:
            return f"❌ ERROR: Invalid response format → {str(e)}"

        return output

    except Exception as e:
        return f"❌ Unexpected error inside call_llm(): {str(e)}"

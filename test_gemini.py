import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

# Try different models
models_to_try = [
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-2.5-flash",
    "gemini-pro"
]

for model_name in models_to_try:
    print(f"Trying model: {model_name}...")
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("Say hello in Hebrew")
        print(f"Success with {model_name}: {response.text.strip()}")
        break
    except Exception as e:
        print(f"Failed with {model_name}: {e}")

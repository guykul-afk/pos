import os
import sys
import google.generativeai as genai
from dotenv import load_dotenv

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")

with open("sources/notebooklm_extracted_knowledge.txt", "r", encoding="utf-8") as f:
    text = f.read()

prompt = f"""
Analyze the following text from the source document.
Extract all significant philosophical entities (Thinkers, Core Concepts, General Concepts, Schools of Thought, Thought Experiments, Theses/Arguments, Source Texts, Debate Discourses, Methodologies, Historical Epochs).

For each extracted entity, provide the output strictly structured as a JSON list of objects. Each object must have these exact keys:
1. "id": A unique, URL-safe string slug using English letters and underscores.
2. "type": One of: "Core_Concept", "Concept", "Thinker", "Thesis_Argument", "SchoolOfThought", "SourceText", "Thought_Experiment", "Debate_Discourse", "Methodology", "Historical_Epoch".
3. "title": The name of the entity in Hebrew.
4. "description": A concise, one-sentence description.
5. "thinker": Name of the main thinker associated (formatted as "[[Thinker Name]]" or null).
6. "core_question": The main question this entity addresses or null.
7. "influenced_by": A list of names or IDs of entities that influenced this.
8. "foundational_to": A list of names or IDs of entities that this is foundational to.
9. "tags": A list of relevant tags starting with '#'.
10. "body": A rich, detailed explanation of the entity in Hebrew formatted in Markdown.

Here is the source text to analyze:
---
{text}
---
Return ONLY a valid JSON list.
"""

print("Calling Gemini 2.5 Flash to extract...")
try:
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )
    print("Gemini Response:")
    print(response.text)
except Exception as e:
    print(f"Error: {e}")

import os
import json
import re
from pathlib import Path
import google.generativeai as genai
from pypdf import PdfReader
from dotenv import load_dotenv
from db_manager import VectorDBManager

# Load env variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SOURCES_DIR = Path(os.getenv("SOURCES_DIR", "./sources"))
VAULT_DIR = Path(os.getenv("VAULT_DIR", "./vault"))

# Ensure directories exist
SOURCES_DIR.mkdir(parents=True, exist_ok=True)
VAULT_DIR.mkdir(parents=True, exist_ok=True)

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("Warning: GEMINI_API_KEY is not set. Indexing will fail during LLM call.")

class OKFIndexer:
    """Parses source documents and extracts OKF Entities and relations using Gemini."""
    
    def __init__(self):
        self.db = VectorDBManager()
        # Using gemini-2.5-flash as the default model
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        
    def extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extracts text content from a PDF file."""
        print(f"Reading PDF: {pdf_path.name}...")
        reader = PdfReader(pdf_path)
        text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    def read_source_file(self, file_path: Path) -> str:
        """Reads a source file depending on its extension."""
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            return self.extract_text_from_pdf(file_path)
        elif suffix in [".txt", ".md"]:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    def call_gemini_to_extract_entities(self, doc_text: str, doc_name: str) -> list:
        """Sends the text to Gemini and retrieves a structured list of OKF entities."""
        print(f"Analyzing content of '{doc_name}' with Gemini...")
        
        prompt = f"""
Analyze the following text from the source document "{doc_name}". 
Extract all significant philosophical entities (Thinkers, Core Concepts, General Concepts, Schools of Thought, Thought Experiments, Theses/Arguments, Source Texts, Debate Discourses, Methodologies, Historical Epochs).

For each extracted entity, you MUST provide the output strictly structured as a JSON list of objects. Each object must have these exact keys:
1. "id": A unique, URL-safe string slug using English letters and underscores (e.g., "kant_a_priori", "plato_cave").
2. "type": One of: "Core_Concept", "Concept", "Thinker", "Thesis_Argument", "SchoolOfThought", "SourceText", "Thought_Experiment", "Debate_Discourse", "Methodology", "Historical_Epoch".
3. "title": The name of the entity in Hebrew (e.g., "אפריורי (A Priori)", "משה מנדלסון").
4. "description": A concise, one-sentence description.
5. "thinker": Name of the main thinker associated (formatted as "[[Thinker Name]]" or null).
6. "core_question": The main question this entity addresses (e.g. "כיצד אנו יודעים דברים?", or null).
7. "influenced_by": A list of names or IDs of entities that influenced this (e.g. ["[[דיוויד יום]]"]).
8. "foundational_to": A list of names or IDs of entities that this is foundational to.
9. "tags": A list of relevant tags starting with '#' (e.g. ["#Epistemology", "#Rationalism"]).
10. "body": A rich, detailed explanation of the entity in Hebrew formatted in Markdown. If applicable, include relevant quotes as blockquotes and map them back to the source text.

Here is the source text to analyze:
---
{doc_text[:120000]}
---
Return ONLY a valid JSON list. Do not write any markdown code block fences other than ```json ``` wrapper.
"""
        
        response = self.model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        try:
            # Parse the JSON response
            raw_text = response.text.strip()
            # In case the model wraps it in markdown blocks
            if raw_text.startswith("```json"):
                raw_text = re.sub(r"^```json\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
            elif raw_text.startswith("```"):
                raw_text = re.sub(r"^```\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
                
            entities = json.loads(raw_text)
            if not isinstance(entities, list):
                entities = [entities]
            return entities
        except Exception as e:
            print(f"Error parsing JSON from Gemini: {e}")
            print(f"Raw Response: {response.text}")
            return []

    def save_entity_as_markdown(self, entity: dict, source_name: str) -> Path:
        """Saves an entity as a Markdown file with YAML frontmatter in the vault."""
        entity_id = entity.get("id", "unnamed_entity").replace(" ", "_")
        filename = f"{entity_id}.md"
        filepath = VAULT_DIR / filename
        
        # Build YAML frontmatter
        yaml_content = "---\n"
        yaml_content += f'type: "{entity.get("type", "Concept")}"\n'
        yaml_content += f'title: "{entity.get("title", "Untitled")}"\n'
        yaml_content += f'description: "{entity.get("description", "")}"\n'
        
        thinker = entity.get("thinker")
        if thinker:
            yaml_content += f'thinker: "{thinker}"\n'
            
        core_q = entity.get("core_question")
        if core_q:
            yaml_content += f'core_question: "{core_q}"\n'
            
        inf_by = entity.get("influenced_by", [])
        if inf_by:
            yaml_content += f'influenced_by: {json.dumps(inf_by, ensure_ascii=False)}\n'
            
        found_to = entity.get("foundational_to", [])
        if found_to:
            yaml_content += f'foundational_to: {json.dumps(found_to, ensure_ascii=False)}\n'
            
        tags = entity.get("tags", [])
        if tags:
            yaml_content += f'tags: {json.dumps(tags, ensure_ascii=False)}\n'
            
        yaml_content += f'source_document: "{source_name}"\n'
        yaml_content += f'timestamp: "2026-06-27T21:50:00"\n'
        yaml_content += "---\n\n"
        
        # Build body
        title = entity.get("title", "Untitled")
        body_text = entity.get("body", "")
        
        full_content = f"{yaml_content}# {title}\n\n{body_text}\n"
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(full_content)
            
        print(f"Saved OKF file: {filepath.name}")
        return filepath

    def index_source_file(self, file_path: Path) -> None:
        """Processes a single source file: extracts text, calls LLM, saves files, indexes to DB."""
        file_path = Path(file_path)
        if not file_path.exists():
            print(f"File not found: {file_path}")
            return
            
        try:
            text = self.read_source_file(file_path)
            if not text.strip():
                print(f"File '{file_path.name}' is empty.")
                return
                
            # Extract entities
            entities = self.call_gemini_to_extract_entities(text, file_path.name)
            print(f"Extracted {len(entities)} entities from {file_path.name}.")
            
            for entity in entities:
                # Save markdown file
                md_path = self.save_entity_as_markdown(entity, file_path.name)
                
                # Load markdown file content for Vector DB indexing
                with open(md_path, "r", encoding="utf-8") as f:
                    md_text = f.read()
                
                # Construct metadata for ChromaDB
                metadata = {
                    "id": entity.get("id"),
                    "type": entity.get("type"),
                    "title": entity.get("title"),
                    "thinker": str(entity.get("thinker")),
                    "source": file_path.name
                }
                
                # Index in ChromaDB
                self.db.add_document(
                    doc_id=entity.get("id"),
                    text=md_text,
                    metadata=metadata
                )
                print(f"Indexed in ChromaDB: {entity.get('id')}")
                
        except Exception as e:
            print(f"Failed to index file {file_path.name}: {e}")

    def index_all_sources(self) -> None:
        """Scans the sources directory and indexes all unsupported new files."""
        files = list(SOURCES_DIR.glob("*"))
        supported_files = [f for f in files if f.suffix.lower() in [".pdf", ".txt", ".md"]]
        
        if not supported_files:
            print(f"No files found in sources directory '{SOURCES_DIR.absolute()}'. Please add some PDF/TXT/MD files.")
            return
            
        print(f"Found {len(supported_files)} files in sources directory. Starting indexing process...")
        for file in supported_files:
            self.index_source_file(file)
        print("Indexing process completed successfully.")

if __name__ == "__main__":
    indexer = OKFIndexer()
    indexer.index_all_sources()

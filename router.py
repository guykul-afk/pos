import os
import json
import google.generativeai as genai
from dotenv import load_dotenv
from db_manager import VectorDBManager
from mcp_client import NotebookLMMCPClient
from typing import Dict, Any, List, Optional
from loguru import logger

load_dotenv()

class SmartRouter:
    """
    Smart query router that classifies intents and combines local OKF knowledge
    (ChromaDB) with global NotebookLM sources (MCP) to produce highly accurate,
    hallucination-free answers.
    """
    
    def __init__(self, mcp_client: NotebookLMMCPClient):
        self.mcp_client = mcp_client
        self.db = VectorDBManager()
        # Initialize Gemini API
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            genai.configure(api_key=gemini_key)
        else:
            logger.warning("GEMINI_API_KEY is not set. Gemini API calls will fail.")
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        
    async def analyze_query(self, query: str) -> Dict[str, Any]:
        """
        Classifies the query intent and extracts key entities or concepts.
        """
        prompt = f"""
        Analyze the following query from the user. Identify the route and any key entities or concepts.
        
        The possible routes are:
        - "exact": The query asks for specific definitions of entities, or direct relationships (e.g. "מה זה אפריורי?", "מי היה קאנט?").
        - "semantic": The query is conceptual, broad, or asks for summaries of general ideas (e.g. "הסבר את עקרונות הרציונליזם", "סכם לי את הרעיונות המרכזיים במחברת").
        - "hybrid": The query is complex, combining specific entity questions with conceptual explanation, or it's unclear which route is best.
        
        Return a JSON object with:
        1. "route": "exact", "semantic", or "hybrid"
        2. "entities": List of extracted entity names/concepts mentioned in the query (in Hebrew, e.g. ["קאנט", "אפריורי"])
        3. "reason": A short reason why this route was selected.
        
        Query: "{query}"
        
        Return ONLY valid JSON. Do not write any markdown code block fences other than ```json ``` wrapper.
        """
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            raw_text = response.text.strip()
            # Clean up potential markdown wrapper
            if raw_text.startswith("```json"):
                import re
                raw_text = re.sub(r"^```json\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
            elif raw_text.startswith("```"):
                import re
                raw_text = re.sub(r"^```\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
                
            data = json.loads(raw_text)
            return data
        except Exception as e:
            logger.error(f"Failed to analyze query: {e}")
            return {"route": "hybrid", "entities": [], "reason": f"Fallback due to error: {str(e)}"}
            
    async def retrieve_local_okf_context(self, entities: List[str]) -> str:
        """Queries the local ChromaDB for the extracted entities and returns concatenated markdown documents."""
        if not entities:
            return ""
        
        okf_docs = []
        for entity in entities:
            # Query the database
            results = self.db.query(entity, n_results=2)
            for r in results:
                doc = r.get("document", "")
                if doc and doc not in okf_docs:
                    okf_docs.append(doc)
                    
        if okf_docs:
            return "\n\n---\n\n".join(okf_docs)
        return ""
        
    async def chat(self, query: str, notebook_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Routes the chat query, retrieves context accordingly, and returns the unified grounded response.
        """
        # Step 1: Analyze query
        analysis = await self.analyze_query(query)
        route = analysis.get("route", "hybrid")
        entities = analysis.get("entities", [])
        
        logger.info(f"Routing query: '{query}' -> Route: {route}, Entities: {entities}")
        
        local_okf_context = ""
        notebook_response = ""
        
        # Step 2: Retrieve Contexts
        if route in ["exact", "hybrid"]:
            local_okf_context = await self.retrieve_local_okf_context(entities)
            
        if route in ["semantic", "hybrid"]:
            try:
                res = await self.mcp_client.chat(query, notebook_id)
                if res.get("status") == "success":
                    notebook_response = res.get("response", "")
            except Exception as e:
                logger.error(f"NotebookLM query failed: {e}")
                notebook_response = f"שגיאה בפנייה ל-NotebookLM: {str(e)}"

        # Step 3: Generation & Fusion
        if route == "exact" and local_okf_context:
            logger.info("Executing Exact route. Generative answer using local OKF only.")
            prompt = f"""
            השתמש במידע הבא מתוך מאגר הידע המקומי (OKF) כדי לענות על השאילתה של המשתמש בצורה מפורטת ומדויקת ביותר.
            
            מאגר הידע המקומי:
            ---
            {local_okf_context}
            ---
            
            שאילתת המשתמש: "{query}"
            
            ענה בעברית בצורה ברורה, תוך שימוש במבנה ובפרטים המופיעים במאגר הידע.
            """
            response = self.model.generate_content(prompt)
            return {
                "route": route,
                "response": response.text,
                "sources_used": ["local_okf"]
            }
            
        elif route == "semantic" and notebook_response:
            logger.info("Executing Semantic route. Returning NotebookLM response directly.")
            return {
                "route": route,
                "response": notebook_response,
                "sources_used": ["notebooklm"]
            }
            
        else:
            # Hybrid or fallback
            logger.info("Executing Hybrid / Fusion route.")
            
            # If we don't have local context but analysis chose exact/hybrid, we try NotebookLM
            if not notebook_response and route == "hybrid":
                try:
                    res = await self.mcp_client.chat(query, notebook_id)
                    notebook_response = res.get("response", "")
                except Exception:
                    pass
            
            # Fuse local and global knowledge
            prompt = f"""
            התקבלה שאילתה מהמשתמש: "{query}"
            
            לצורך מענה על השאילתה, ברשותך שני מקורות מידע:
            
            1. מידע מובנה מתוך מאגר הידע המקומי (OKF Knowledge Graph):
            ---
            {local_okf_context if local_okf_context else 'לא נמצא מידע ספציפי בגרף המקומי.'}
            ---
            
            2. תשובה מבוססת מקורות מתוך Google NotebookLM (Vector RAG):
            ---
            {notebook_response if notebook_response else 'לא התקבלה תשובה מ-NotebookLM.'}
            ---
            
            אנא מזג את המידע לתשובה אחת קוהרנטית, עשירה ומדויקת בעברית:
            - שמור על העובדות והקשרים המדויקים מגרף הידע המקומי (OKF).
            - שלב את התובנות הרחבות וההקשר הכללי שסיפק NotebookLM.
            - אם יש סתירות, תן עדיפות לעובדות המובנות ממאגר ה-OKF המקומי.
            - אל תמציא מידע שאינו מבוסס על שני המקורות הללו.
            """
            
            response = self.model.generate_content(prompt)
            sources = []
            if local_okf_context:
                sources.append("local_okf")
            if notebook_response:
                sources.append("notebooklm")
                
            return {
                "route": route,
                "response": response.text,
                "sources_used": sources
            }

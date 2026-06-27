import asyncio
import os
import sys
from pathlib import Path
from mcp_client import NotebookLMMCPClient
from indexer import OKFIndexer

# Reconfigure stdout/stderr for Hebrew on Windows
if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
if sys.stderr:
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

async def index_notebooklm():
    print("Connecting to Google NotebookLM via MCP client...")
    client = NotebookLMMCPClient()
    try:
        await client.start()
        
        # 1. Ask NotebookLM to list sources and extract detailed philosophy content
        prompt = """
אנא סקור את כל מקורות המידע הטעונים במחברת זו. 
עבור כל מקור (ספר, מאמר, מסמך), אנא תן לי סיכום מקיף ומפורט מאוד בעברית של:
1. ההוגים והפילוסופים המוזכרים בו.
2. מושגי היסוד והמונחים המרכזיים שנדונים בו.
3. התזות, הטיעונים או הניסויים המחשבתיים המוצגים בו.
4. הציטוטים החשובים ביותר שמופיעים במקור.

אנא הפק תגובה מפורטת ככל הניתן (כולל הסברים תיאורטיים מעמיקים) כדי שאוכל להשתמש במידע זה לבניית מאגר ידע מקומי (OKF).
"""
        print("Sending request to NotebookLM to synthesize all sources...")
        res = await client.chat(prompt)
        
        notebook_response = res.get("response", "")
        if not notebook_response:
            print("Error: Received empty response from NotebookLM.")
            return
            
        print("\n--- Synthesis Received from NotebookLM ---")
        print(f"Length of response: {len(notebook_response)} characters.")
        
        # 2. Write the synthesized text to a temporary source file
        sources_dir = Path("./sources")
        sources_dir.mkdir(parents=True, exist_ok=True)
        temp_source_file = sources_dir / "notebooklm_extracted_knowledge.txt"
        
        with open(temp_source_file, "w", encoding="utf-8") as f:
            f.write(notebook_response)
        print(f"Saved synthesized knowledge text to: {temp_source_file}")
        
        # 3. Call OKF Indexer on this synthesized file
        print("\n--- Starting OKF Indexer on Extracted NotebookLM Knowledge ---")
        indexer = OKFIndexer()
        indexer.index_source_file(temp_source_file)
        print("--- OKF Indexer Finished ---")
        
        # 4. Clean up temporary source file if desired, or keep for audit
        print("Indexing completed successfully!")
        
    except Exception as e:
        print(f"An error occurred during indexing: {e}")
    finally:
        await client.stop()

if __name__ == "__main__":
    asyncio.run(index_notebooklm())

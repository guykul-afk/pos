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

async def index_plato_knowledge():
    print("Connecting to Google NotebookLM via MCP client to fetch Plato deep review...")
    client = NotebookLMMCPClient()
    try:
        await client.start()
        
        prompt = """
אנא ספק סקירה עמוקה, ארוכה, מפורטת ומקיפה ביותר בעברית על אפלטון והגותו הפילוסופית, כפי שהם עולים ממקורות המידע הטעונים במחברת.
התמקד בנושאים הבאים בצורה מורחבת ככל הניתן:
1. הדיאלוגים האפלטוניים (ובמיוחד הדיאלוג 'פיידון').
2. תורת האידיאות (הצורות) - מהותה, מטרתה והביקורות עליה.
3. ישארות הנפש וטיעוניו של סוקרטס בעניין.
4. משל המערה, משל הקו המחולק ואלגוריות מפתח נוספות.
5. יחסו של אפלטון למוות, לידע אפריורי (היזכרות), ולתפיסת המציאות הפיזית.
6. ציטוטים מפתח ומובאות ישירות מתוך מקורות המידע.

אנא הפק תגובה ארוכה ועשירה מאוד במידע תיאורטי מעמיק כדי שאוכל לחלץ ממנה ישויות OKF מדויקות.
"""
        print("Sending detailed Plato query to NotebookLM...")
        res = await client.chat(prompt)
        
        notebook_response = res.get("response", "")
        if not notebook_response:
            print("Error: Received empty response from NotebookLM.")
            return
            
        print("\n--- Synthesis on Plato Received ---")
        print(f"Length of response: {len(notebook_response)} characters.")
        
        # Save response to a text file in sources
        sources_dir = Path("./sources")
        sources_dir.mkdir(parents=True, exist_ok=True)
        plato_source_file = sources_dir / "plato_deep_review.txt"
        
        with open(plato_source_file, "w", encoding="utf-8") as f:
            f.write(notebook_response)
        print(f"Saved Plato deep review to: {plato_source_file}")
        
        # Call OKF Indexer on this new file
        print("\n--- Starting OKF Indexer on Plato Deep Review ---")
        indexer = OKFIndexer()
        indexer.index_source_file(plato_source_file)
        print("--- OKF Indexer Finished ---")
        print("Plato indexing completed successfully!")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        await client.stop()

if __name__ == "__main__":
    asyncio.run(index_plato_knowledge())

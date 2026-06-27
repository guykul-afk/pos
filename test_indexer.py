import os
import sys
from pathlib import Path

# Fix console encoding for Hebrew characters on Windows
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

from indexer import OKFIndexer
from db_manager import VectorDBManager

def create_sample_source():
    """Creates a sample philosophy text file in the sources directory."""
    sources_dir = Path("./sources")
    sources_dir.mkdir(parents=True, exist_ok=True)
    
    sample_file = sources_dir / "kant_epistemology.txt"
    sample_content = """
עמנואל קאנט (Immanuel Kant) היה פילוסוף גרמני בן תקופת הנאורות, ונחשב לאחד מגדולי הפילוסופים בעת החדשה.
בספרו המרכזי "ביקורת התבונה הטהורה" (Critique of Pure Reason), הוא דן במקורות הידע האנושי.

מושג יסוד מרכזי בהגותו של קאנט הוא ידיעה אפריורית (A Priori). זוהי ידיעה הקודמת לכל ניסיון חושי ואינה תלויה בו.
הידע האפריורי מאופיין בהכרחיות ובכלליות מוחלטת, והוא נובע מן התבונה בלבד. דוגמה לכך היא המתמטיקה וחוקי הלוגיקה.
קאנט שואל את שאלת המפתח: "כיצד ייתכנו משפטים סינתטיים אפריורי?" - כלומר, כיצד אנו יכולים לדעת משהו חדש על העולם שאינו נובע מהניסיון החושי אך עדיין אמיתי בהכרח.

מושג מרכזי נוסף בפילוסופיית המוסר שלו הוא הצו הקטגורי (Categorical Imperative). הצו הקטגורי הוא חוק מוסרי אבסולוטי שאינו תלוי בנסיבות או במטרות אישיות.
הניסוח המרכזי שלו אומר: "עשה מעשיך רק על פי אותו עיקרון שתרצה שיהפוך לחוק כללי".
הצו הקטגורי נשען ישירות על מושג האוטונומיה של הרצון והתבונה המעשית.
    """
    
    with open(sample_file, "w", encoding="utf-8") as f:
        f.write(sample_content.strip())
    print(f"Created sample file: {sample_file}")
    return sample_file

def run_test():
    # 1. Create sample file
    create_sample_source()
    
    # 2. Instantiate and run indexer
    print("\n--- Starting Indexer ---")
    indexer = OKFIndexer()
    indexer.index_all_sources()
    print("--- Indexer Finished ---\n")
    
    # 3. Check vault directory for files
    vault_dir = Path("./vault")
    generated_files = list(vault_dir.glob("*.md"))
    print(f"Generated {len(generated_files)} files in vault:")
    for f in generated_files:
        print(f" - {f.name}")
        
    # 4. Check ChromaDB
    print("\n--- Testing ChromaDB Query ---")
    db = VectorDBManager()
    query_text = "מה זה אפריורי לפי קאנט?"
    results = db.query(query_text, n_results=3)
    
    print(f"Query: '{query_text}'")
    print(f"Found {len(results)} matches:")
    for i, r in enumerate(results):
        print(f"\nMatch {i+1} (Distance: {r.get('distance', 'N/A')}):")
        print(f"ID: {r['id']}")
        print(f"Metadata: {r['metadata']}")
        print(f"Document Preview: {r['document'][:200]}...")

if __name__ == "__main__":
    run_test()

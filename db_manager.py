import os
from pathlib import Path
from typing import Dict, Any, List
import chromadb
from chromadb.config import Settings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_db")
COLLECTION_NAME = "okf_knowledge_base"

# Ensure database directory exists
Path(CHROMA_DB_DIR).mkdir(parents=True, exist_ok=True)

class VectorDBManager:
    """Manages the local ChromaDB vector database for OKF semantic search."""
    
    def __init__(self):
        # Initialize persistent client
        self.client = chromadb.PersistentClient(
            path=CHROMA_DB_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME
        )
        
    def add_document(self, doc_id: str, text: str, metadata: Dict[str, Any]) -> None:
        """Adds or updates a document block in the vector store."""
        # ChromaDB requires string values for metadata, let's convert lists or dicts to strings/primitives
        flat_metadata = {}
        for k, v in metadata.items():
            if isinstance(v, (list, dict)):
                flat_metadata[k] = str(v)
            else:
                flat_metadata[k] = v
                
        self.collection.upsert(
            documents=[text],
            metadatas=[flat_metadata],
            ids=[doc_id]
        )
        
    def query(self, query_text: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Queries the vector store for similar documents."""
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        parsed_results = []
        if not results or not results["documents"]:
            return parsed_results
            
        for i in range(len(results["documents"][0])):
            parsed_results.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i] if "distances" in results else None
            })
            
        return parsed_results

# Simple self-test
if __name__ == "__main__":
    db = VectorDBManager()
    db.add_document(
        doc_id="test_1",
        text="אפריורי היא ידיעה הקודמת לניסיון ואינה תלויה בו. מקורה בתבונה הטהורה.",
        metadata={"type": "Core_Concept", "thinker": "עמנואל קאנט"}
    )
    print("Added document. Querying...")
    res = db.query("מה זה אפריורי?")
    for r in res:
        print(f"ID: {r['id']}, Doc: {r['document']}, Metadata: {r['metadata']}")

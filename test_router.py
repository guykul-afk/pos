import asyncio
import sys
from mcp_client import NotebookLMMCPClient
from router import SmartRouter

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

async def test_router():
    print("Initializing NotebookLM MCP Client...")
    mcp_client = NotebookLMMCPClient()
    await mcp_client.start()
    
    try:
        router = SmartRouter(mcp_client)
        
        # Test Case 1: Exact route (should route to OKF mainly)
        query_exact = "מהו הצו הקטגורי?"
        print(f"\n--- Testing Query 1 (Exact): '{query_exact}' ---")
        res_exact = await router.chat(query_exact)
        print(f"Selected Route: {res_exact['route']}")
        print(f"Sources Used: {res_exact['sources_used']}")
        print(f"Response Preview:\n{res_exact['response'][:500]}...\n")
        
        # Test Case 2: Semantic route (should route to NotebookLM)
        query_semantic = "סכם לי את עיקרי הדברים במחברת"
        print(f"--- Testing Query 2 (Semantic): '{query_semantic}' ---")
        res_semantic = await router.chat(query_semantic)
        print(f"Selected Route: {res_semantic['route']}")
        print(f"Sources Used: {res_semantic['sources_used']}")
        print(f"Response Preview:\n{res_semantic['response'][:500]}...\n")
        
        # Test Case 3: Hybrid route (should query both and fuse)
        query_hybrid = "מי היה עמנואל קאנט ומה הקשר של הצו הקטגורי לדיונים הכלליים במקורות?"
        print(f"--- Testing Query 3 (Hybrid): '{query_hybrid}' ---")
        res_hybrid = await router.chat(query_hybrid)
        print(f"Selected Route: {res_hybrid['route']}")
        print(f"Sources Used: {res_hybrid['sources_used']}")
        print(f"Response:\n{res_hybrid['response']}\n")
        
    except Exception as e:
        print(f"Test failed: {e}")
    finally:
        print("Stopping NotebookLM MCP Client...")
        await mcp_client.stop()

if __name__ == "__main__":
    asyncio.run(test_router())

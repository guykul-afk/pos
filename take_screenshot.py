import asyncio
import os
import time
from pathlib import Path
from mcp_client import NotebookLMMCPClient

async def capture():
    print("Starting client...")
    client = NotebookLMMCPClient()
    try:
        await client.start()
        # Initialize browser instance
        import google.generativeai as genai
        # Let's get the client under the hood
        # In mcp_client.py, we run a subprocess. We don't have direct access to driver from NotebookLMMCPClient in Python since it's a subprocess.
        # Ah! The client is run as a subprocess: "python -m notebooklm_mcp.server config.json"
        # So the browser is inside the subprocess, we can't easily call save_screenshot from here unless we modify notebooklm_mcp server.
        pass
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(capture())

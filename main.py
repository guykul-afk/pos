from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from mcp_client import NotebookLMMCPClient
from router import SmartRouter
import uvicorn
from contextlib import asynccontextmanager

# Global client instance
mcp_client = NotebookLMMCPClient()
smart_router = SmartRouter(mcp_client)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start the MCP Client and connection to NotebookLM
    try:
        await mcp_client.start()
        print("✅ Connection to NotebookLM MCP Server established.")
    except Exception as e:
        print(f"❌ Failed to connect to NotebookLM MCP Server: {e}")
    
    yield
    
    # Shutdown: Stop the MCP client
    print("Stopping NotebookLM MCP Server connection...")
    await mcp_client.stop()
    print("✅ Connection closed.")

app = FastAPI(
    title="Local OKF NotebookLM API Server",
    description="Backend API to interact with Google NotebookLM via Model Context Protocol (MCP)",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    notebook_id: Optional[str] = None

class ChatResponse(BaseModel):
    status: str
    response: str
    notebook_id: Optional[str] = None
    error: Optional[str] = None

@app.get("/notebook", summary="Get Default Notebook ID")
async def get_notebook_id():
    """Retrieve the active Notebook ID connected to the MCP Server"""
    try:
        notebook_id = await mcp_client.get_notebook_id()
        return {"notebook_id": notebook_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat", response_model=ChatResponse, summary="Send message to smart GraphRAG router")
async def chat_with_notebook(request: ChatRequest):
    """Sends a query through the SmartRouter combining local OKF and NotebookLM"""
    try:
        res = await smart_router.chat(request.message, request.notebook_id)
        return ChatResponse(
            status="success",
            response=res.get("response", ""),
            notebook_id=request.notebook_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health", summary="Health check endpoint")
async def health():
    return {"status": "ok", "mcp_connection": mcp_client.session is not None}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

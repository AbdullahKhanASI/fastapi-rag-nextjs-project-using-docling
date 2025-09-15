import logging
from contextlib import asynccontextmanager
from typing import List, Dict, Any

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from .config import settings
from .ingestion import ingestion_service
from .retrieval import retrieval_service, RetrievalQuery
from .generation import generation_service, ChatRequest, ChatResponse


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    logger.info("Starting RAG Chatbot API")
    yield
    logger.info("Shutting down RAG Chatbot API")


# Create FastAPI application
app = FastAPI(
    title="RAG Chatbot API",
    description="A comprehensive RAG chatbot API with PDF processing, vector search, and AI chat capabilities",
    version="0.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint for health check."""
    return {
        "message": "RAG Chatbot API is running",
        "version": "0.1.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    """Detailed health check endpoint."""
    try:
        # Check database connectivity
        collections = ingestion_service.qdrant_client.get_collections()
        return {
            "status": "healthy",
            "database": "connected",
            "collections": len(collections.collections)
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")


# Document Management Endpoints
@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a PDF document."""
    logger.info(f"Uploading document: {file.filename}")
    
    try:
        result = await ingestion_service.process_pdf(file)
        return result
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents")
async def list_documents():
    """List all uploaded documents."""
    try:
        documents = await ingestion_service.list_documents()
        return {"documents": documents}
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and all its chunks."""
    try:
        result = await ingestion_service.delete_document(document_id)
        return result
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Retrieval Endpoints
@app.post("/search")
async def search_documents(query: RetrievalQuery):
    """Search for relevant document chunks."""
    try:
        results = await retrieval_service.retrieve_documents(query)
        return {"results": results}
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Chat Endpoints
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Generate a chat response using RAG."""
    try:
        if request.use_streaming:
            # For non-streaming, we still generate normally
            request.use_streaming = False
            
        response = await generation_service.generate_response(request)
        return response
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Generate a streaming chat response using RAG."""
    try:
        async def generate():
            async for chunk in generation_service.generate_streaming_response(request):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
        )
    except Exception as e:
        logger.error(f"Error in streaming chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Document Analysis Endpoints
@app.get("/documents/{document_id}/summary")
async def get_document_summary(document_id: str):
    """Get a summary of a specific document."""
    try:
        summary = await generation_service.summarize_document(document_id)
        return {"document_id": document_id, "summary": summary}
    except Exception as e:
        logger.error(f"Error summarizing document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{document_id}/topics")
async def get_document_topics(document_id: str):
    """Extract key topics from a specific document."""
    try:
        topics = await generation_service.extract_key_topics(document_id)
        return {"document_id": document_id, "topics": topics}
    except Exception as e:
        logger.error(f"Error extracting topics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Context Enhancement Endpoints
@app.get("/chunks/{chunk_id}/context")
async def get_chunk_context(chunk_id: str, window: int = 2):
    """Get surrounding context for a specific chunk."""
    try:
        # Extract document_id from chunk_id (assuming format: doc_hash_chunk_index)
        parts = chunk_id.split("_chunk_")
        if len(parts) != 2:
            raise HTTPException(status_code=400, detail="Invalid chunk_id format")
        
        document_id = parts[0]
        context = await retrieval_service.get_document_context(
            document_id, chunk_id, window
        )
        return {"chunk_id": chunk_id, "context": context}
    except Exception as e:
        logger.error(f"Error getting chunk context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chunks/{chunk_id}/similar")
async def get_similar_chunks(chunk_id: str, limit: int = 5):
    """Find chunks similar to the given chunk."""
    try:
        similar = await retrieval_service.get_similar_chunks(chunk_id, limit)
        return {"chunk_id": chunk_id, "similar_chunks": similar}
    except Exception as e:
        logger.error(f"Error finding similar chunks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info"
    )

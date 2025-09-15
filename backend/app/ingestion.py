import logging
import tempfile
from pathlib import Path
from typing import List, Dict, Any
import hashlib
import uuid

import aiofiles
from docling.document_converter import DocumentConverter, ConversionResult
from fastapi import HTTPException, UploadFile
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from pydantic import BaseModel

from .config import settings

logger = logging.getLogger(__name__)


class DocumentChunk(BaseModel):
    content: str
    metadata: Dict[str, Any]
    chunk_id: str


class IngestionService:
    def __init__(self):
        self.converter = DocumentConverter()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        self.embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=settings.openai_api_key
        )
        self.qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )
        
        # Ensure collection exists
        self._setup_collection()
    
    def _setup_collection(self):
        """Initialize Qdrant collection if it doesn't exist."""
        try:
            collections = self.qdrant_client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if settings.qdrant_collection_name not in collection_names:
                self.qdrant_client.create_collection(
                    collection_name=settings.qdrant_collection_name,
                    vectors_config=VectorParams(
                        size=3072,  # text-embedding-3-large dimension
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {settings.qdrant_collection_name}")
        except Exception as e:
            logger.error(f"Error setting up Qdrant collection: {e}")
            raise HTTPException(
                status_code=500,
                detail="Failed to setup vector database"
            )
    
    async def process_pdf(self, file: UploadFile) -> Dict[str, Any]:
        """Process uploaded PDF file and store in vector database."""
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported"
            )
        
        if file.size > settings.max_file_size:
            raise HTTPException(
                status_code=400,
                detail=f"File size exceeds limit of {settings.max_file_size} bytes"
            )
        
        try:
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                tmp_file_path = tmp_file.name
            
            # Generate document ID
            file_hash = hashlib.md5(content).hexdigest()
            document_id = f"doc_{file_hash}"
            
            # Check if document already exists
            if await self._document_exists(document_id):
                Path(tmp_file_path).unlink()
                return {
                    "document_id": document_id,
                    "filename": file.filename,
                    "status": "already_exists",
                    "chunks_count": 0
                }
            
            # Convert PDF using docling
            result = self.converter.convert(tmp_file_path)
            
            # Clean up temporary file
            Path(tmp_file_path).unlink()
            
            # Extract text content
            text_content = self._extract_text_from_result(result)
            
            if not text_content.strip():
                raise HTTPException(
                    status_code=400,
                    detail="No text content found in PDF"
                )
            
            # Create chunks
            chunks = await self._create_chunks(
                text_content, 
                document_id, 
                file.filename
            )
            
            # Store in vector database
            await self._store_chunks(chunks)
            
            return {
                "document_id": document_id,
                "filename": file.filename,
                "status": "processed",
                "chunks_count": len(chunks)
            }
            
        except Exception as e:
            logger.error(f"Error processing PDF: {e}")
            # Clean up temporary file if it exists
            try:
                Path(tmp_file_path).unlink()
            except:
                pass
            raise HTTPException(
                status_code=500,
                detail=f"Failed to process PDF: {str(e)}"
            )
    
    def _extract_text_from_result(self, result: ConversionResult) -> str:
        """Extract text content from docling conversion result."""
        text_parts = []
        
        # Extract main text content
        if result.document and result.document.texts:
            for text in result.document.texts:
                text_parts.append(text.text)
        
        # Extract from markdown if available
        if hasattr(result, 'md_text') and result.md_text:
            text_parts.append(result.md_text)
        
        return "\n\n".join(text_parts)
    
    async def _create_chunks(
        self, 
        text: str, 
        document_id: str, 
        filename: str
    ) -> List[DocumentChunk]:
        """Split text into chunks with metadata."""
        chunks = self.text_splitter.split_text(text)
        
        document_chunks = []
        for i, chunk_text in enumerate(chunks):
            chunk = DocumentChunk(
                content=chunk_text,
                metadata={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": i,
                    "total_chunks": len(chunks)
                },
                chunk_id=f"{document_id}_chunk_{i}"
            )
            document_chunks.append(chunk)
        
        return document_chunks
    
    async def _store_chunks(self, chunks: List[DocumentChunk]):
        """Store chunks in vector database with embeddings."""
        texts = [chunk.content for chunk in chunks]
        
        # Generate embeddings
        embeddings = await self.embeddings.aembed_documents(texts)
        
        # Prepare points for Qdrant
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={
                    "content": chunk.content,
                    "chunk_id": chunk.chunk_id,
                    **chunk.metadata
                }
            )
            points.append(point)
        
        # Upload to Qdrant
        self.qdrant_client.upsert(
            collection_name=settings.qdrant_collection_name,
            points=points
        )
    
    async def _document_exists(self, document_id: str) -> bool:
        """Check if document already exists in the database."""
        try:
            result = self.qdrant_client.scroll(
                collection_name=settings.qdrant_collection_name,
                scroll_filter={
                    "must": [
                        {
                            "key": "document_id",
                            "match": {
                                "value": document_id
                            }
                        }
                    ]
                },
                limit=1
            )
            return len(result[0]) > 0
        except Exception:
            return False
    
    async def delete_document(self, document_id: str) -> Dict[str, Any]:
        """Delete all chunks of a document from vector database."""
        try:
            result = self.qdrant_client.delete(
                collection_name=settings.qdrant_collection_name,
                points_selector={
                    "filter": {
                        "must": [
                            {
                                "key": "document_id",
                                "match": {
                                    "value": document_id
                                }
                            }
                        ]
                    }
                }
            )
            return {
                "document_id": document_id,
                "status": "deleted",
                "operation_id": result.operation_id if result.operation_id else None
            }
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to delete document: {str(e)}"
            )
    
    async def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in the vector database."""
        try:
            # Get all unique documents
            result = self.qdrant_client.scroll(
                collection_name=settings.qdrant_collection_name,
                limit=1000,  # Adjust based on your needs
                with_payload=True
            )
            
            # Group by document_id
            documents = {}
            for point in result[0]:
                payload = point.payload
                doc_id = payload.get("document_id")
                if doc_id and doc_id not in documents:
                    documents[doc_id] = {
                        "document_id": doc_id,
                        "filename": payload.get("filename", "Unknown"),
                        "chunks_count": payload.get("total_chunks", 0)
                    }
            
            return list(documents.values())
        
        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to list documents: {str(e)}"
            )


# Global instance
ingestion_service = IngestionService()
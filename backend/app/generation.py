import logging
from typing import List, Dict, Any, AsyncGenerator, Optional
from pydantic import BaseModel

from openai import AsyncOpenAI
from fastapi import HTTPException

from .config import settings
from .retrieval import RetrievalService, RetrievalQuery, RetrievedDocument

logger = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    role: str  # "user", "assistant", "system"
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: List[ChatMessage] = []
    document_ids: Optional[List[str]] = None
    use_streaming: bool = True
    temperature: float = 0.7
    max_tokens: int = 2000


class ChatResponse(BaseModel):
    response: str
    sources: List[RetrievedDocument]
    conversation_history: List[ChatMessage]


class GenerationService:
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.retrieval_service = RetrievalService()
        
        # RAG system prompt
        self.system_prompt = """You are a helpful AI assistant that answers questions based on the provided context from documents. 

Instructions:
- Use only the information from the provided context to answer questions
- If the context doesn't contain enough information to answer the question, say so clearly
- Be concise and accurate in your responses
- When referencing information, mention which document or section it comes from if available
- If asked about something not in the context, politely explain that you can only answer based on the provided documents

Context will be provided in the following format:
[Document: filename.pdf - Chunk X/Y]
<content>

Answer based on this context."""
    
    async def generate_response(self, request: ChatRequest) -> ChatResponse:
        """Generate response using RAG approach."""
        try:
            # Retrieve relevant documents
            retrieval_query = RetrievalQuery(
                query=request.message,
                document_ids=request.document_ids,
                top_k=5,
                score_threshold=0.6
            )
            
            retrieved_docs = await self.retrieval_service.retrieve_documents(retrieval_query)
            
            if not retrieved_docs:
                # No relevant documents found
                response_text = "I couldn't find any relevant information in the uploaded documents to answer your question. Please make sure your question relates to the content of the uploaded PDFs."
                
                updated_history = request.conversation_history + [
                    ChatMessage(role="user", content=request.message),
                    ChatMessage(role="assistant", content=response_text)
                ]
                
                return ChatResponse(
                    response=response_text,
                    sources=[],
                    conversation_history=updated_history
                )
            
            # Build context from retrieved documents
            context = self._build_context(retrieved_docs)
            
            # Create messages for OpenAI
            messages = self._build_messages(
                request.message, 
                context, 
                request.conversation_history
            )
            
            # Generate response
            response = await self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=False  # We'll handle streaming separately
            )
            
            response_text = response.choices[0].message.content
            
            # Update conversation history
            updated_history = request.conversation_history + [
                ChatMessage(role="user", content=request.message),
                ChatMessage(role="assistant", content=response_text)
            ]
            
            return ChatResponse(
                response=response_text,
                sources=retrieved_docs,
                conversation_history=updated_history
            )
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate response: {str(e)}"
            )
    
    async def generate_streaming_response(
        self, 
        request: ChatRequest
    ) -> AsyncGenerator[str, None]:
        """Generate streaming response using RAG approach."""
        try:
            # Retrieve relevant documents
            retrieval_query = RetrievalQuery(
                query=request.message,
                document_ids=request.document_ids,
                top_k=5,
                score_threshold=0.6
            )
            
            retrieved_docs = await self.retrieval_service.retrieve_documents(retrieval_query)
            
            if not retrieved_docs:
                yield "I couldn't find any relevant information in the uploaded documents to answer your question. Please make sure your question relates to the content of the uploaded PDFs."
                return
            
            # Build context from retrieved documents
            context = self._build_context(retrieved_docs)
            
            # Create messages for OpenAI
            messages = self._build_messages(
                request.message, 
                context, 
                request.conversation_history
            )
            
            # Generate streaming response
            stream = await self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"Error generating streaming response: {e}")
            yield f"Error: Failed to generate response: {str(e)}"
    
    def _build_context(self, retrieved_docs: List[RetrievedDocument]) -> str:
        """Build context string from retrieved documents."""
        context_parts = []
        
        for i, doc in enumerate(retrieved_docs):
            filename = doc.metadata.get("filename", "Unknown")
            chunk_idx = doc.metadata.get("chunk_index", 0)
            total_chunks = doc.metadata.get("total_chunks", 0)
            
            context_part = f"[Document: {filename} - Chunk {chunk_idx + 1}/{total_chunks} (Relevance: {doc.score:.3f})]\n{doc.content}\n"
            context_parts.append(context_part)
        
        return "\n---\n".join(context_parts)
    
    def _build_messages(
        self,
        user_message: str,
        context: str,
        conversation_history: List[ChatMessage]
    ) -> List[Dict[str, str]]:
        """Build message list for OpenAI API."""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        # Add conversation history (limited to recent messages to stay within token limits)
        recent_history = conversation_history[-10:]  # Keep last 10 messages
        for msg in recent_history:
            messages.append({"role": msg.role, "content": msg.content})
        
        # Add current context and user message
        context_message = f"Here is the relevant context from the documents:\n\n{context}\n\nUser question: {user_message}"
        messages.append({"role": "user", "content": context_message})
        
        return messages
    
    async def summarize_document(self, document_id: str) -> str:
        """Generate a summary of a specific document."""
        try:
            # Retrieve all chunks for the document
            retrieval_query = RetrievalQuery(
                query="summary overview main points key information",
                document_ids=[document_id],
                top_k=20,  # Get more chunks for comprehensive summary
                score_threshold=0.3  # Lower threshold for summary
            )
            
            chunks = await self.retrieval_service.retrieve_documents(retrieval_query)
            
            if not chunks:
                return "No content found for this document."
            
            # Build content for summarization
            content_parts = []
            for chunk in sorted(chunks, key=lambda x: x.metadata.get("chunk_index", 0)):
                content_parts.append(chunk.content)
            
            full_content = "\n\n".join(content_parts)
            
            # Create summarization prompt
            summary_prompt = f"""Please provide a comprehensive summary of the following document content. 
Include the main topics, key points, and important information:

{full_content}

Summary:"""
            
            response = await self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that creates comprehensive document summaries."},
                    {"role": "user", "content": summary_prompt}
                ],
                temperature=0.3,  # Lower temperature for more focused summaries
                max_tokens=1000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error summarizing document: {e}")
            return f"Error generating summary: {str(e)}"
    
    async def extract_key_topics(self, document_id: str) -> List[str]:
        """Extract key topics from a document."""
        try:
            # Get document summary first
            summary = await self.summarize_document(document_id)
            
            # Extract topics from summary
            topic_prompt = f"""Based on this document summary, extract 5-10 key topics or themes. 
Return them as a simple list, one topic per line:

{summary}

Key topics:"""
            
            response = await self.openai_client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that identifies key topics from text."},
                    {"role": "user", "content": topic_prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            topics_text = response.choices[0].message.content
            topics = [topic.strip("- ").strip() for topic in topics_text.split("\n") if topic.strip()]
            
            return topics[:10]  # Limit to 10 topics
            
        except Exception as e:
            logger.error(f"Error extracting topics: {e}")
            return []


# Global instance
generation_service = GenerationService()
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain.schema import Document
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from .config import settings

logger = logging.getLogger(__name__)


class RetrievalQuery(BaseModel):
    query: str
    document_ids: Optional[List[str]] = None
    top_k: int = 5
    score_threshold: float = 0.7


class RetrievedDocument(BaseModel):
    content: str
    metadata: Dict[str, Any]
    score: float
    chunk_id: str


class RetrievalService:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=settings.openai_api_key
        )
        self.qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key
        )
        
        # Initialize vector store
        self.vector_store = QdrantVectorStore(
            client=self.qdrant_client,
            collection_name=settings.qdrant_collection_name,
            embedding=self.embeddings
        )
    
    async def retrieve_documents(
        self, 
        query: RetrievalQuery
    ) -> List[RetrievedDocument]:
        """Retrieve relevant documents based on query."""
        try:
            # Build filter if document_ids are specified
            search_filter = None
            if query.document_ids:
                # Create filter for specific documents
                document_conditions = [
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=doc_id)
                    ) for doc_id in query.document_ids
                ]
                
                search_filter = Filter(
                    should=document_conditions
                ) if len(document_conditions) > 1 else Filter(
                    must=[document_conditions[0]]
                )
            
            # Perform similarity search
            results = await self._similarity_search_with_score(
                query.query,
                k=query.top_k,
                filter=search_filter,
                score_threshold=query.score_threshold
            )
            
            # Convert to RetrievedDocument objects
            retrieved_docs = []
            for doc, score in results:
                retrieved_doc = RetrievedDocument(
                    content=doc.page_content,
                    metadata=doc.metadata,
                    score=float(score),
                    chunk_id=doc.metadata.get("chunk_id", "unknown")
                )
                retrieved_docs.append(retrieved_doc)
            
            logger.info(f"Retrieved {len(retrieved_docs)} documents for query")
            return retrieved_docs
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            raise Exception(f"Failed to retrieve documents: {str(e)}")
    
    async def _similarity_search_with_score(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Filter] = None,
        score_threshold: float = 0.7
    ) -> List[tuple[Document, float]]:
        """Perform similarity search with score filtering."""
        # Generate query embedding
        query_embedding = await self.embeddings.aembed_query(query)
        
        # Search in Qdrant
        search_result = self.qdrant_client.search(
            collection_name=settings.qdrant_collection_name,
            query_vector=query_embedding,
            query_filter=filter,
            limit=k,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False
        )
        
        # Convert to LangChain Document format
        results = []
        for scored_point in search_result:
            doc = Document(
                page_content=scored_point.payload.get("content", ""),
                metadata=scored_point.payload
            )
            results.append((doc, scored_point.score))
        
        return results
    
    async def get_document_context(
        self,
        document_id: str,
        chunk_id: str,
        context_window: int = 2
    ) -> List[str]:
        """Get surrounding chunks for better context."""
        try:
            # Get the target chunk to find its index
            target_chunk = self.qdrant_client.scroll(
                collection_name=settings.qdrant_collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="chunk_id",
                            match=MatchValue(value=chunk_id)
                        )
                    ]
                ),
                limit=1,
                with_payload=True
            )
            
            if not target_chunk[0]:
                return []
            
            chunk_index = target_chunk[0][0].payload.get("chunk_index", 0)
            
            # Get surrounding chunks
            start_index = max(0, chunk_index - context_window)
            end_index = chunk_index + context_window + 1
            
            # Search for chunks in the range
            surrounding_chunks = []
            for i in range(start_index, end_index):
                chunk_result = self.qdrant_client.scroll(
                    collection_name=settings.qdrant_collection_name,
                    scroll_filter=Filter(
                        must=[
                            FieldCondition(
                                key="document_id",
                                match=MatchValue(value=document_id)
                            ),
                            FieldCondition(
                                key="chunk_index",
                                match=MatchValue(value=i)
                            )
                        ]
                    ),
                    limit=1,
                    with_payload=True
                )
                
                if chunk_result[0]:
                    content = chunk_result[0][0].payload.get("content", "")
                    surrounding_chunks.append(content)
            
            return surrounding_chunks
            
        except Exception as e:
            logger.error(f"Error getting document context: {e}")
            return []
    
    async def hybrid_search(
        self,
        query: str,
        document_ids: Optional[List[str]] = None,
        semantic_weight: float = 0.7,
        keyword_weight: float = 0.3,
        top_k: int = 10
    ) -> List[RetrievedDocument]:
        """Perform hybrid search combining semantic and keyword matching."""
        # For now, we'll implement a simple weighted approach
        # In production, you might want to use a more sophisticated hybrid search
        
        # Semantic search
        semantic_query = RetrievalQuery(
            query=query,
            document_ids=document_ids,
            top_k=top_k,
            score_threshold=0.6
        )
        semantic_results = await self.retrieve_documents(semantic_query)
        
        # Apply semantic weight
        for result in semantic_results:
            result.score = result.score * semantic_weight
        
        # TODO: Implement keyword-based search and combine results
        # For now, return semantic results
        
        return sorted(semantic_results, key=lambda x: x.score, reverse=True)
    
    async def get_similar_chunks(
        self,
        chunk_id: str,
        top_k: int = 5
    ) -> List[RetrievedDocument]:
        """Find similar chunks to a given chunk."""
        try:
            # Get the embedding of the target chunk
            target_chunk = self.qdrant_client.scroll(
                collection_name=settings.qdrant_collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="chunk_id",
                            match=MatchValue(value=chunk_id)
                        )
                    ]
                ),
                limit=1,
                with_payload=True,
                with_vectors=True
            )
            
            if not target_chunk[0]:
                return []
            
            target_vector = target_chunk[0][0].vector
            
            # Search for similar chunks
            similar_chunks = self.qdrant_client.search(
                collection_name=settings.qdrant_collection_name,
                query_vector=target_vector,
                limit=top_k + 1,  # +1 to exclude the target chunk itself
                with_payload=True,
                with_vectors=False
            )
            
            # Convert to RetrievedDocument and exclude the target chunk
            results = []
            for scored_point in similar_chunks:
                if scored_point.payload.get("chunk_id") != chunk_id:
                    result = RetrievedDocument(
                        content=scored_point.payload.get("content", ""),
                        metadata=scored_point.payload,
                        score=float(scored_point.score),
                        chunk_id=scored_point.payload.get("chunk_id", "unknown")
                    )
                    results.append(result)
            
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Error finding similar chunks: {e}")
            return []


# Global instance
retrieval_service = RetrievalService()
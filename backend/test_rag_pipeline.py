#!/usr/bin/env python3
"""
Comprehensive test script for RAG pipeline components.
Tests ingestion, retrieval, and generation with a real PDF document.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️  python-dotenv not available, using environment variables directly")

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.ingestion import ingestion_service
from app.retrieval import retrieval_service, RetrievalQuery
from app.generation import generation_service, ChatRequest, ChatMessage
from app.config import settings


class RAGTester:
    def __init__(self):
        self.test_file_path = Path(__file__).parent / "test_files" / "the-illusion-of-thinking.pdf"
        self.document_id = None
        self.test_queries = [
            "What is the main theme or subject of this document?",
            "What are the key concepts or ideas discussed in the text?",
            "Can you summarize the important points made by the author?"
        ]
        
    async def run_full_test(self):
        """Run the complete RAG pipeline test."""
        print("🚀 Starting RAG Pipeline Test")
        print("=" * 50)
        
        try:
            # Step 1: Test Ingestion
            await self.test_ingestion()
            
            # Step 2: Test Retrieval
            await self.test_retrieval()
            
            # Step 3: Test Generation
            await self.test_generation()
            
            # Step 4: Cleanup
            await self.cleanup()
            
            print("\n✅ All tests completed successfully!")
            
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            
    async def test_ingestion(self):
        """Test PDF ingestion and processing."""
        print("\n📄 Testing PDF Ingestion")
        print("-" * 30)
        
        # Check if test file exists
        if not self.test_file_path.exists():
            raise FileNotFoundError(f"Test file not found: {self.test_file_path}")
        
        print(f"Test file: {self.test_file_path.name}")
        print(f"File size: {self.test_file_path.stat().st_size / (1024*1024):.2f} MB")
        
        # Create a mock UploadFile object
        class MockUploadFile:
            def __init__(self, file_path: Path):
                self.filename = file_path.name
                self.size = file_path.stat().st_size
                self.file_path = file_path
                self._content = None
                
            async def read(self):
                if self._content is None:
                    with open(self.file_path, 'rb') as f:
                        self._content = f.read()
                return self._content
        
        mock_file = MockUploadFile(self.test_file_path)
        
        # Process the PDF
        print("Processing PDF...")
        result = await ingestion_service.process_pdf(mock_file)
        
        print(f"✅ Ingestion Result:")
        print(f"   Document ID: {result['document_id']}")
        print(f"   Filename: {result['filename']}")
        print(f"   Status: {result['status']}")
        print(f"   Chunks Count: {result['chunks_count']}")
        
        self.document_id = result['document_id']
        
        # Verify document exists in database
        documents = await ingestion_service.list_documents()
        doc_found = any(doc['document_id'] == self.document_id for doc in documents)
        
        if doc_found:
            print("✅ Document successfully stored in vector database")
        else:
            raise Exception("Document not found in database after ingestion")
            
    async def test_retrieval(self):
        """Test document retrieval functionality."""
        print("\n🔍 Testing Document Retrieval")
        print("-" * 30)
        
        if not self.document_id:
            raise Exception("No document ID available. Run ingestion test first.")
        
        # Test different retrieval scenarios
        test_cases = [
            {
                "name": "General query",
                "query": "thinking and cognition",
                "top_k": 5
            },
            {
                "name": "Specific document query",
                "query": "illusion perception reality",
                "top_k": 3,
                "document_ids": [self.document_id]
            },
            {
                "name": "Broad search",
                "query": "main concepts key ideas",
                "top_k": 7
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\nTest Case {i}: {test_case['name']}")
            print(f"Query: '{test_case['query']}'")
            
            retrieval_query = RetrievalQuery(
                query=test_case['query'],
                document_ids=test_case.get('document_ids'),
                top_k=test_case['top_k'],
                score_threshold=0.6
            )
            
            results = await retrieval_service.retrieve_documents(retrieval_query)
            
            print(f"✅ Retrieved {len(results)} chunks")
            
            if results:
                print("   Top results:")
                for j, result in enumerate(results[:3], 1):
                    print(f"   {j}. Score: {result.score:.3f} | Chunk: {result.chunk_id}")
                    print(f"      Preview: {result.content[:100]}...")
            else:
                print("   ⚠️  No relevant chunks found")
                
    async def test_generation(self):
        """Test RAG generation with multiple queries."""
        print("\n🤖 Testing RAG Generation")
        print("-" * 30)
        
        if not self.document_id:
            raise Exception("No document ID available. Run ingestion test first.")
        
        conversation_history = []
        
        for i, query in enumerate(self.test_queries, 1):
            print(f"\n--- Query {i} ---")
            print(f"Question: {query}")
            
            # Create chat request
            chat_request = ChatRequest(
                message=query,
                conversation_history=conversation_history,
                document_ids=[self.document_id],
                use_streaming=False,
                temperature=0.7,
                max_tokens=500
            )
            
            # Generate response
            print("Generating response...")
            response = await generation_service.generate_response(chat_request)
            
            print(f"✅ Response generated:")
            print(f"   Length: {len(response.response)} characters")
            print(f"   Sources: {len(response.sources)} chunks")
            print(f"   Response:\n   {response.response}")
            
            if response.sources:
                print(f"\n   📚 Sources used:")
                for j, source in enumerate(response.sources[:3], 1):
                    print(f"   {j}. {source.metadata['filename']} (Score: {source.score:.3f})")
                    print(f"      Chunk {source.metadata['chunk_index'] + 1}/{source.metadata['total_chunks']}")
            
            # Update conversation history for next query
            conversation_history = response.conversation_history
            
            print("-" * 40)
            
    async def test_document_analysis(self):
        """Test document summary and topic extraction."""
        print("\n📊 Testing Document Analysis")
        print("-" * 30)
        
        if not self.document_id:
            raise Exception("No document ID available. Run ingestion test first.")
        
        # Test document summarization
        print("Generating document summary...")
        summary = await generation_service.summarize_document(self.document_id)
        print(f"✅ Summary generated ({len(summary)} characters):")
        print(f"   {summary}")
        
        # Test topic extraction
        print("\nExtracting key topics...")
        topics = await generation_service.extract_key_topics(self.document_id)
        print(f"✅ Topics extracted ({len(topics)} topics):")
        for i, topic in enumerate(topics, 1):
            print(f"   {i}. {topic}")
            
    async def test_hybrid_search(self):
        """Test hybrid search functionality."""
        print("\n🔍 Testing Hybrid Search")
        print("-" * 30)
        
        query = "cognitive processes and mental models"
        print(f"Query: {query}")
        
        results = await retrieval_service.hybrid_search(
            query=query,
            document_ids=[self.document_id] if self.document_id else None,
            top_k=5
        )
        
        print(f"✅ Hybrid search returned {len(results)} results")
        for i, result in enumerate(results, 1):
            print(f"   {i}. Score: {result.score:.3f} | {result.chunk_id}")
            
    async def cleanup(self):
        """Clean up test data."""
        print("\n🧹 Cleaning up test data")
        print("-" * 30)
        
        if self.document_id:
            try:
                await ingestion_service.delete_document(self.document_id)
                print(f"✅ Deleted document: {self.document_id}")
            except Exception as e:
                print(f"⚠️  Failed to delete document: {e}")
        else:
            print("No document to clean up")


async def main():
    """Main test runner."""
    print("RAG Pipeline Comprehensive Test")
    print("=" * 50)
    print(f"Test file: the-illusion-of-thinking.pdf")
    print(f"OpenAI Model: {settings.openai_model}")
    print(f"Embedding Model: {settings.openai_embedding_model}")
    print(f"Qdrant URL: {settings.qdrant_url}")
    print(f"Collection: {settings.qdrant_collection_name}")
    
    # Verify configuration
    if not settings.openai_api_key:
        print("❌ OPENAI_API_KEY not found in environment variables")
        return
    
    print("✅ Configuration loaded successfully")
    
    # Run tests
    tester = RAGTester()
    
    # Add document analysis and hybrid search tests
    original_run = tester.run_full_test
    
    async def extended_run():
        await original_run()
        
        # Additional tests if ingestion was successful
        if tester.document_id:
            try:
                await tester.test_document_analysis()
                await tester.test_hybrid_search()
            except Exception as e:
                print(f"⚠️  Additional tests failed: {e}")
    
    await extended_run()


if __name__ == "__main__":
    # Run the test
    asyncio.run(main())
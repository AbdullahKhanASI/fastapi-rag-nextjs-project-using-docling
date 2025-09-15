#!/usr/bin/env python3
"""
Quick test script for RAG pipeline - optimized for faster execution.
"""

import asyncio
import os
import sys
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️  python-dotenv not available, using environment variables directly")

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

async def quick_test():
    """Quick test of the RAG pipeline components."""
    print("🧪 Quick RAG Pipeline Test")
    print("=" * 40)
    
    # Test 1: Configuration
    print("1️⃣ Testing Configuration...")
    try:
        from app.config import settings
        print(f"   ✅ OpenAI Model: {settings.openai_model}")
        print(f"   ✅ Qdrant URL: {settings.qdrant_url}")
        print(f"   ✅ Collection: {settings.qdrant_collection_name}")
    except Exception as e:
        print(f"   ❌ Configuration failed: {e}")
        return
    
    # Test 2: Qdrant Connection
    print("\n2️⃣ Testing Qdrant Connection...")
    try:
        from qdrant_client import QdrantClient
        client = QdrantClient(url=settings.qdrant_url)
        collections = client.get_collections()
        print(f"   ✅ Connected to Qdrant ({len(collections.collections)} collections)")
    except Exception as e:
        print(f"   ❌ Qdrant connection failed: {e}")
        return
    
    # Test 3: OpenAI Connection
    print("\n3️⃣ Testing OpenAI Connection...")
    try:
        from openai import AsyncOpenAI
        openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Test a simple completion
        response = await openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Use mini for faster testing
            messages=[{"role": "user", "content": "Say 'Hello RAG!'"}],
            max_tokens=10
        )
        print(f"   ✅ OpenAI response: {response.choices[0].message.content}")
    except Exception as e:
        print(f"   ❌ OpenAI connection failed: {e}")
        return
    
    # Test 4: Embeddings
    print("\n4️⃣ Testing Embeddings...")
    try:
        from langchain_openai import OpenAIEmbeddings
        embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=settings.openai_api_key
        )
        
        # Test embedding generation
        test_text = "This is a test document for embeddings."
        embedding = await embeddings.aembed_query(test_text)
        print(f"   ✅ Generated embedding with {len(embedding)} dimensions")
    except Exception as e:
        print(f"   ❌ Embeddings failed: {e}")
        return
    
    # Test 5: Services Import
    print("\n5️⃣ Testing Service Imports...")
    try:
        from app.ingestion import ingestion_service
        from app.retrieval import retrieval_service
        from app.generation import generation_service
        print("   ✅ All services imported successfully")
    except Exception as e:
        print(f"   ❌ Service import failed: {e}")
        return
    
    # Test 6: Mock RAG Workflow (without actual PDF)
    print("\n6️⃣ Testing Mock RAG Workflow...")
    try:
        # Create a test collection if it doesn't exist
        if settings.qdrant_collection_name not in [col.name for col in collections.collections]:
            from qdrant_client.models import VectorParams, Distance
            client.create_collection(
                collection_name=settings.qdrant_collection_name,
                vectors_config=VectorParams(size=3072, distance=Distance.COSINE)
            )
            print("   ✅ Created test collection")
        
        # Test embedding and storage
        test_docs = [
            "The illusion of thinking involves cognitive biases and mental shortcuts.",
            "Human perception can be influenced by various psychological factors.",
            "Critical thinking requires awareness of our mental limitations."
        ]
        
        # Generate embeddings
        embeddings_list = await embeddings.aembed_documents(test_docs)
        print(f"   ✅ Generated {len(embeddings_list)} document embeddings")
        
        # Store in Qdrant
        from qdrant_client.models import PointStruct
        import uuid
        
        points = []
        for i, (doc, embedding) in enumerate(zip(test_docs, embeddings_list)):
            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={"content": doc, "test_doc": True, "index": i}
            )
            points.append(point)
        
        client.upsert(collection_name=settings.qdrant_collection_name, points=points)
        print(f"   ✅ Stored {len(points)} test documents in Qdrant")
        
        # Test retrieval
        query_embedding = await embeddings.aembed_query("What are cognitive biases?")
        search_results = client.search(
            collection_name=settings.qdrant_collection_name,
            query_vector=query_embedding,
            limit=2,
            with_payload=True
        )
        print(f"   ✅ Retrieved {len(search_results)} relevant documents")
        for result in search_results:
            print(f"      Score: {result.score:.3f} | {result.payload['content'][:50]}...")
        
        # Test generation
        context = search_results[0].payload['content']
        response = await openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Answer based on the provided context."},
                {"role": "user", "content": f"Context: {context}\n\nQuestion: What are cognitive biases?"}
            ],
            max_tokens=100
        )
        print(f"   ✅ Generated RAG response: {response.choices[0].message.content[:100]}...")
        
        # Cleanup test documents
        client.delete(
            collection_name=settings.qdrant_collection_name,
            points_selector={
                "filter": {"must": [{"key": "test_doc", "match": {"value": True}}]}
            }
        )
        print("   ✅ Cleaned up test documents")
        
    except Exception as e:
        print(f"   ❌ Mock RAG workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n🎉 All tests passed! Your RAG pipeline is ready.")
    print("\nNext steps:")
    print("1. Run the full test: python test_rag_pipeline.py")
    print("2. Start the FastAPI server: python -m uvicorn app.main:app --reload")
    print("3. Start the frontend: cd ../frontend && pnpm dev")

if __name__ == "__main__":
    asyncio.run(quick_test())
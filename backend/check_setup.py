#!/usr/bin/env python3
"""
Setup verification script for RAG pipeline.
Checks all dependencies and configurations before running tests.
"""

import os
import sys
from pathlib import Path

def check_setup():
    """Check if the setup is ready for testing."""
    print("🔍 RAG Pipeline Setup Check")
    print("=" * 40)
    
    all_good = True
    
    # 1. Check Python version
    print(f"Python version: {sys.version}")
    if sys.version_info < (3, 12):
        print("⚠️  Python 3.12+ recommended")
    else:
        print("✅ Python version OK")
    
    # 2. Check test file
    test_file = Path(__file__).parent / "test_files" / "the-illusion-of-thinking.pdf"
    print(f"\nTest file: {test_file.name}")
    if test_file.exists():
        size_mb = test_file.stat().st_size / (1024 * 1024)
        print(f"✅ Test file found ({size_mb:.1f} MB)")
    else:
        print(f"❌ Test file not found at: {test_file}")
        all_good = False
    
    # 3. Check environment file
    env_file = Path(__file__).parent / ".env"
    print(f"\nEnvironment file: {env_file.name}")
    if env_file.exists():
        print("✅ .env file found")
        
        # Load and check environment variables
        try:
            from dotenv import load_dotenv
            load_dotenv(env_file)
            
            required_vars = [
                'OPENAI_API_KEY',
                'QDRANT_URL',
                'QDRANT_COLLECTION_NAME'
            ]
            
            print("\nEnvironment variables:")
            for var in required_vars:
                value = os.getenv(var)
                if value:
                    if 'KEY' in var:
                        print(f"✅ {var}: {value[:8]}...{value[-4:]}")
                    else:
                        print(f"✅ {var}: {value}")
                else:
                    print(f"❌ {var}: Not set")
                    all_good = False
                    
        except ImportError:
            print("⚠️  python-dotenv not installed, cannot check environment variables")
            
    else:
        print(f"❌ .env file not found at: {env_file}")
        print("Please copy .env.example to .env and fill in your values")
        all_good = False
    
    # 4. Check dependencies
    print("\nChecking dependencies:")
    required_packages = [
        'fastapi',
        'openai', 
        'qdrant-client',
        'langchain',
        'docling',
        'pydantic',
        'python-dotenv'
    ]
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - not installed")
            all_good = False
    
    # 5. Check Qdrant connectivity (if configured)
    if os.getenv('QDRANT_URL'):
        print(f"\nTesting Qdrant connectivity...")
        try:
            from qdrant_client import QdrantClient
            client = QdrantClient(url=os.getenv('QDRANT_URL'))
            collections = client.get_collections()
            print(f"✅ Qdrant connected ({len(collections.collections)} collections)")
        except Exception as e:
            print(f"❌ Qdrant connection failed: {e}")
            print("Make sure Qdrant is running: docker run -p 6333:6333 qdrant/qdrant")
            all_good = False
    
    # 6. Summary
    print("\n" + "=" * 40)
    if all_good:
        print("🎉 Setup looks good! Ready to run tests.")
        print("\nTo run tests:")
        print("  python run_tests.py")
        print("\nOr run the full test suite:")
        print("  python test_rag_pipeline.py")
    else:
        print("⚠️  Setup issues found. Please fix the above problems first.")
        print("\nSetup steps:")
        print("1. Install dependencies: uv pip install -e .")
        print("2. Start Qdrant: docker run -p 6333:6333 qdrant/qdrant")
        print("3. Create .env file with your OpenAI API key")
        print("4. Run this check again: python check_setup.py")
    
    return all_good

if __name__ == "__main__":
    check_setup()
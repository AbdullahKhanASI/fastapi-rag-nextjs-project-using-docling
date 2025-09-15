#!/usr/bin/env python3
"""
Simple test runner for RAG pipeline.
Run this script to test ingestion, retrieval, and generation.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

async def main():
    """Run the RAG pipeline tests."""
    print("🧪 RAG Pipeline Test Runner")
    print("=" * 40)
    
    # Check prerequisites
    print("Checking prerequisites...")
    
    # Check test file
    test_file = Path(__file__).parent / "test_files" / "the-illusion-of-thinking.pdf"
    if not test_file.exists():
        print(f"❌ Test file not found: {test_file}")
        print("Please ensure the PDF file is in the test_files directory")
        return
    
    # Check environment variables
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        print(f"❌ Environment file not found: {env_file}")
        print("Please create a .env file with your configuration")
        return
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv(env_file)
    
    if not os.getenv('OPENAI_API_KEY'):
        print("❌ OPENAI_API_KEY not found in .env file")
        return
    
    print("✅ All prerequisites met")
    
    # Import and run the test
    try:
        from test_rag_pipeline import main as test_main
        await test_main()
    except ImportError as e:
        print(f"❌ Failed to import test modules: {e}")
        print("Make sure all dependencies are installed with: uv pip install -e .")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
# RAG Pipeline Testing Guide

This directory contains comprehensive tests for the RAG (Retrieval-Augmented Generation) pipeline using your test PDF document.

## Test Files

- `test_rag_pipeline.py` - Main comprehensive test suite
- `run_tests.py` - Simple test runner 
- `check_setup.py` - Setup verification script
- `test_files/the-illusion-of-thinking.pdf` - Test document

## Quick Start

### 1. Check Your Setup
```bash
python check_setup.py
```
This will verify:
- Python version and dependencies
- Test file presence
- Environment variables
- Qdrant connectivity

### 2. Run Tests
```bash
python run_tests.py
```
This will run the full RAG pipeline test with your PDF.

## What the Tests Do

### 📄 Ingestion Test
- Processes your PDF with Docling
- Generates embeddings with OpenAI
- Stores chunks in Qdrant vector database
- Verifies successful storage

### 🔍 Retrieval Test
Tests multiple query scenarios:
1. **General query**: "thinking and cognition"
2. **Specific document query**: "illusion perception reality" 
3. **Broad search**: "main concepts key ideas"

### 🤖 Generation Test
Tests RAG responses for these questions:
1. "What is the main theme or subject of this document?"
2. "What are the key concepts or ideas discussed in the text?"
3. "Can you summarize the important points made by the author?"

### 📊 Additional Tests
- Document summarization
- Key topic extraction
- Hybrid search functionality
- Similar chunk finding

## Prerequisites

1. **Environment Setup**
   ```bash
   # Install dependencies
   uv pip install -e .
   
   # Start Qdrant
   docker run -p 6333:6333 qdrant/qdrant
   ```

2. **Environment Variables** (in `.env` file)
   ```bash
   OPENAI_API_KEY=your_key_here
   QDRANT_URL=http://localhost:6333
   QDRANT_COLLECTION_NAME=documents
   ```

3. **Test Document**
   - Place `the-illusion-of-thinking.pdf` in `test_files/` directory
   - Or update the test script with your PDF filename

## Expected Output

The test will show:
- ✅ Successful operations
- ⚠️ Warnings for non-critical issues  
- ❌ Errors that need attention
- 📊 Results and metrics

### Sample Output
```
🚀 Starting RAG Pipeline Test
==================================================

📄 Testing PDF Ingestion
------------------------------
Test file: the-illusion-of-thinking.pdf
File size: 13.24 MB
Processing PDF...
✅ Ingestion Result:
   Document ID: doc_abc123...
   Filename: the-illusion-of-thinking.pdf
   Status: processed
   Chunks Count: 127

🔍 Testing Document Retrieval
------------------------------
Test Case 1: General query
Query: 'thinking and cognition'
✅ Retrieved 5 chunks
   Top results:
   1. Score: 0.847 | Chunk: doc_abc123_chunk_42
      Preview: The process of thinking involves multiple cognitive mechanisms...

🤖 Testing RAG Generation
------------------------------
--- Query 1 ---
Question: What is the main theme or subject of this document?
Generating response...
✅ Response generated:
   Length: 423 characters
   Sources: 4 chunks
   Response:
   Based on the document, the main theme centers around...
```

## Troubleshooting

### Common Issues

1. **"Test file not found"**
   - Ensure PDF is in `test_files/` directory
   - Check filename matches script expectations

2. **"OPENAI_API_KEY not found"**
   - Create `.env` file from `.env.example`
   - Add your OpenAI API key

3. **"Qdrant connection failed"**
   - Start Qdrant: `docker run -p 6333:6333 qdrant/qdrant`
   - Check QDRANT_URL in `.env` file

4. **"Module not found"**
   - Install dependencies: `uv pip install -e .`
   - Activate virtual environment if using one

5. **"No chunks retrieved"**
   - Check PDF content is text-based (not just images)
   - Verify OpenAI API key has sufficient credits
   - Try lowering score_threshold in retrieval queries

### Debug Tips

- Run `check_setup.py` first to identify issues
- Check individual service logs in the console output
- Verify Qdrant is accessible at http://localhost:6333
- Test with a simpler PDF if issues persist

## Customization

### Test Different PDFs
Update the filename in `test_rag_pipeline.py`:
```python
self.test_file_path = Path(__file__).parent / "test_files" / "your-file.pdf"
```

### Add More Test Queries
Modify the `test_queries` list:
```python
self.test_queries = [
    "Your custom question 1?",
    "Your custom question 2?",
    # Add more questions...
]
```

### Adjust Test Parameters
- Change chunk retrieval count (`top_k`)
- Modify similarity thresholds (`score_threshold`)
- Adjust generation parameters (`temperature`, `max_tokens`)

Happy testing! 🚀
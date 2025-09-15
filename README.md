# RAG Chatbot - FastAPI + Next.js

A comprehensive RAG (Retrieval-Augmented Generation) chatbot that allows users to upload PDF documents and chat with them using advanced AI. Built with FastAPI backend and Next.js frontend.

## Features

- 📄 **PDF Upload & Processing**: Upload complex PDFs with advanced parsing using Docling
- 🧠 **Intelligent Chat**: Chat with your documents using OpenAI GPT-4o
- 🔍 **Vector Search**: Efficient similarity search powered by Qdrant vector database
- 💬 **Conversation History**: Maintain context across chat sessions
- 📊 **Document Management**: Upload, list, and delete documents
- 🚀 **Real-time Streaming**: Stream responses for better user experience
- 📱 **Responsive UI**: Modern, mobile-friendly interface built with Tailwind CSS

## Tech Stack

### Backend
- **FastAPI**: Modern, fast web framework for Python APIs
- **Docling**: Advanced PDF parsing and document processing
- **OpenAI**: GPT-4o for generation & text-embedding-3-large for embeddings
- **Qdrant**: Vector database for similarity search
- **LangChain**: Framework for retrieval workflows
- **Pydantic**: Data validation and settings management

### Frontend
- **Next.js 15**: React framework with App Router
- **React 19**: Latest React with concurrent features
- **TypeScript**: Type-safe JavaScript
- **Tailwind CSS**: Utility-first CSS framework
- **React Dropzone**: File upload with drag-and-drop

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (for Qdrant vector database)
- OpenAI API key

## Quick Start

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd rag-chatbot-fastapi-nextjs
```

### 2. Start Qdrant Vector Database

```bash
docker run -d -p 6333:6333 qdrant/qdrant
```

### 3. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment using uv
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
uv pip install -e .

# Create environment file
cp .env.example .env
```

Edit `.env` file with your configuration:
```bash
OPENAI_API_KEY=your_openai_api_key_here
QDRANT_URL=http://localhost:6333
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 4. Frontend Setup

```bash
# Navigate to frontend directory (from root)
cd frontend

# Install dependencies using pnpm
pnpm install

# Create environment file
cp .env.example .env.local
```

Edit `.env.local` file:
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 5. Run the Application

#### Option A: Run Services Separately

**Terminal 1 - Backend:**
```bash
cd backend
source .venv/bin/activate  # If not already activated
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
pnpm dev
```

#### Option B: Using Docker Compose (Alternative)

```bash
docker-compose up --build
```

### 6. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## Usage

1. **Upload PDF**: Drag and drop a PDF file or click to select
2. **Wait for Processing**: The system will extract text and create embeddings
3. **Start Chatting**: Ask questions about your document
4. **View Sources**: See which parts of the document were used to generate responses

## Testing

### Quick Test (Backend Only)

```bash
cd backend
source .venv/bin/activate
python quick_test.py
```

### Comprehensive Test (With PDF)

Place a test PDF file at `backend/test_files/the-illusion-of-thinking.pdf` and run:

```bash
cd backend
source .venv/bin/activate
python test_rag_pipeline.py
```

## API Endpoints

- `POST /documents/upload` - Upload and process PDF
- `GET /documents` - List all documents
- `DELETE /documents/{id}` - Delete a document
- `POST /search` - Search document chunks
- `POST /chat` - Generate RAG response
- `POST /chat/stream` - Stream RAG response
- `GET /documents/{id}/summary` - Get document summary
- `GET /health` - Health check

## Project Structure

```
rag-chatbot-fastapi-nextjs/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           # FastAPI application
│   │   ├── config.py         # Configuration settings
│   │   ├── ingestion.py      # PDF processing
│   │   ├── retrieval.py      # Vector search
│   │   └── generation.py     # AI response generation
│   ├── pyproject.toml        # Python dependencies
│   ├── quick_test.py         # Quick functionality test
│   └── test_rag_pipeline.py  # Comprehensive test
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx      # Main application
│   │   │   └── globals.css
│   │   └── components/
│   │       ├── FileUpload.tsx
│   │       ├── DocumentList.tsx
│   │       └── ChatInterface.tsx
│   └── package.json
├── docker-compose.yml
├── CLAUDE.md                 # Development guidelines
└── README.md                 # This file
```

## Development

### Backend Development

```bash
cd backend
source .venv/bin/activate

# Run with auto-reload
python -m uvicorn app.main:app --reload --port 8000

# Code formatting
black .
isort .

# Type checking
mypy .
```

### Frontend Development

```bash
cd frontend

# Development server
pnpm dev

# Linting
pnpm lint

# Build for production
pnpm build
```

## Configuration

### Environment Variables

**Backend (.env):**
- `OPENAI_API_KEY` - Your OpenAI API key (required)
- `OPENAI_MODEL` - Model for text generation (default: gpt-4o)
- `OPENAI_EMBEDDING_MODEL` - Model for embeddings (default: text-embedding-3-large)
- `QDRANT_URL` - Qdrant database URL (default: http://localhost:6333)
- `QDRANT_API_KEY` - Qdrant API key (optional)
- `QDRANT_COLLECTION_NAME` - Collection name (default: documents)
- `CORS_ORIGINS` - Allowed origins for CORS (default: http://localhost:3000)
- `MAX_FILE_SIZE` - Maximum file size in bytes (default: 50MB)
- `CHUNK_SIZE` - Text chunk size (default: 1000)
- `CHUNK_OVERLAP` - Overlap between chunks (default: 200)

**Frontend (.env.local):**
- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8000)

## Troubleshooting

### Common Issues

1. **CORS Errors**: Check `CORS_ORIGINS` in backend environment
2. **API Connection Failed**: Verify backend is running on port 8000
3. **File Upload Errors**: Check file size limits and ensure only PDF files
4. **Vector Database Errors**: Ensure Qdrant is running on port 6333
5. **OpenAI API Errors**: Verify API key and check your usage limits

### Debug Steps

1. Check service status at http://localhost:8000/health
2. Review backend logs in the terminal
3. Check browser console for frontend errors
4. Verify environment variables are set correctly
5. Test API endpoints using the interactive docs at http://localhost:8000/docs

## Performance Notes

- **File Size**: Large PDFs may take longer to process
- **Embeddings**: Initial document processing requires OpenAI API calls
- **Memory**: Vector operations may require significant RAM for large documents
- **Search**: Query performance depends on collection size and similarity threshold

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues and questions, please check:
1. This README for setup instructions
2. The API documentation at http://localhost:8000/docs
3. Backend logs for error details
4. CLAUDE.md for development guidelines
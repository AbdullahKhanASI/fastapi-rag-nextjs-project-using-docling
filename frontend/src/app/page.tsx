'use client';

import { useState, useEffect } from 'react';
import FileUpload from '../components/FileUpload';
import DocumentList from '../components/DocumentList';
import ChatInterface from '../components/ChatInterface';

interface Document {
  document_id: string;
  filename: string;
  chunks_count: number;
}

export default function Home() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocuments, setSelectedDocuments] = useState<string[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'upload' | 'chat'>('upload');

  // Load documents on component mount
  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      setIsLoading(true);
      const response = await fetch('http://localhost:8000/documents');
      if (response.ok) {
        const data = await response.json();
        setDocuments(data.documents || []);
        
        // Auto-switch to chat if documents exist
        if (data.documents && data.documents.length > 0 && activeTab === 'upload') {
          setActiveTab('chat');
        }
      }
    } catch (error) {
      console.error('Failed to load documents:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (file: File) => {
    setIsUploading(true);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch('http://localhost:8000/documents/upload', {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const result = await response.json();
        console.log('Upload result:', result);
        
        // Reload documents list
        await loadDocuments();
        
        // Switch to chat tab
        setActiveTab('chat');
      } else {
        const error = await response.json();
        throw new Error(error.detail || 'Upload failed');
      }
    } catch (error) {
      console.error('Upload error:', error);
      alert(`Upload failed: ${error}`);
    } finally {
      setIsUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDocumentDelete = async (documentId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/documents/${documentId}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        // Remove from documents list
        setDocuments(prev => prev.filter(doc => doc.document_id !== documentId));
        
        // Remove from selected documents
        setSelectedDocuments(prev => prev.filter(id => id !== documentId));
      } else {
        const error = await response.json();
        throw new Error(error.detail || 'Delete failed');
      }
    } catch (error) {
      console.error('Delete error:', error);
      alert(`Delete failed: ${error}`);
    }
  };

  const handleDocumentSelect = (documentId: string) => {
    setSelectedDocuments(prev => 
      prev.includes(documentId)
        ? prev.filter(id => id !== documentId)
        : [...prev, documentId]
    );
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">
                  RAG Chatbot
                </h1>
              </div>
            </div>
            
            {/* Tab Navigation */}
            <div className="flex space-x-1 bg-gray-100 dark:bg-gray-700 rounded-lg p-1">
              <button
                onClick={() => setActiveTab('upload')}
                className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                  activeTab === 'upload'
                    ? 'bg-white dark:bg-gray-600 text-gray-900 dark:text-white shadow-sm'
                    : 'text-gray-500 dark:text-gray-300 hover:text-gray-700 dark:hover:text-gray-100'
                }`}
              >
                Documents ({documents.length})
              </button>
              <button
                onClick={() => setActiveTab('chat')}
                className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
                  activeTab === 'chat'
                    ? 'bg-white dark:bg-gray-600 text-gray-900 dark:text-white shadow-sm'
                    : 'text-gray-500 dark:text-gray-300 hover:text-gray-700 dark:hover:text-gray-100'
                }`}
              >
                Chat
                {selectedDocuments.length > 0 && (
                  <span className="ml-1 text-xs bg-blue-500 text-white px-1.5 py-0.5 rounded-full">
                    {selectedDocuments.length}
                  </span>
                )}
              </button>
            </div>

            <div className="flex items-center space-x-4">
              <div className="text-sm text-gray-500 dark:text-gray-400">
                {documents.length > 0 && (
                  <>
                    {selectedDocuments.length > 0 
                      ? `${selectedDocuments.length} of ${documents.length} selected`
                      : `${documents.length} document${documents.length !== 1 ? 's' : ''} available`
                    }
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'upload' ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Upload Section */}
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                  Upload Documents
                </h2>
                <p className="text-gray-600 dark:text-gray-300">
                  Upload PDF documents to chat with them using AI
                </p>
              </div>
              
              <FileUpload
                onUpload={handleFileUpload}
                isUploading={isUploading}
                uploadProgress={uploadProgress}
              />
            </div>

            {/* Documents List */}
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                  Your Documents
                </h2>
                <p className="text-gray-600 dark:text-gray-300">
                  Manage your uploaded documents and select which ones to chat with
                </p>
              </div>

              <DocumentList
                documents={documents}
                onDelete={handleDocumentDelete}
                onDocumentSelect={handleDocumentSelect}
                selectedDocuments={selectedDocuments}
                isLoading={isLoading}
              />

              {documents.length > 0 && (
                <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                  <button
                    onClick={() => setActiveTab('chat')}
                    className="w-full bg-blue-600 text-white py-3 px-4 rounded-lg hover:bg-blue-700 transition-colors font-medium"
                  >
                    Start Chatting →
                  </button>
                </div>
              )}
            </div>
          </div>
        ) : (
          /* Chat Section */
          <div className="h-[calc(100vh-200px)]">
            {documents.length === 0 ? (
              <div className="flex items-center justify-center h-full">
                <div className="text-center">
                  <div className="mx-auto h-12 w-12 text-gray-300 dark:text-gray-600 mb-4">
                    <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-medium text-gray-900 dark:text-gray-100 mb-2">
                    No documents uploaded
                  </h3>
                  <p className="text-gray-500 dark:text-gray-400 mb-6">
                    Upload some PDF documents first to start chatting with them
                  </p>
                  <button
                    onClick={() => setActiveTab('upload')}
                    className="bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    Upload Documents
                  </button>
                </div>
              </div>
            ) : (
              <ChatInterface
                selectedDocuments={selectedDocuments}
                onNewMessage={(message) => {
                  console.log('New message:', message);
                }}
              />
            )}
          </div>
        )}
      </main>
    </div>
  );
}

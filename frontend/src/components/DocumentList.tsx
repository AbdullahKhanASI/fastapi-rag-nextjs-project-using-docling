'use client';

import { useState } from 'react';

interface Document {
  document_id: string;
  filename: string;
  chunks_count: number;
}

interface DocumentListProps {
  documents: Document[];
  onDelete: (documentId: string) => void;
  onDocumentSelect?: (documentId: string) => void;
  selectedDocuments?: string[];
  isLoading?: boolean;
}

export default function DocumentList({ 
  documents, 
  onDelete, 
  onDocumentSelect, 
  selectedDocuments = [],
  isLoading 
}: DocumentListProps) {
  const [deletingIds, setDeletingIds] = useState<Set<string>>(new Set());

  const handleDelete = async (documentId: string) => {
    setDeletingIds(prev => new Set(prev).add(documentId));
    try {
      await onDelete(documentId);
    } finally {
      setDeletingIds(prev => {
        const next = new Set(prev);
        next.delete(documentId);
        return next;
      });
    }
  };

  const handleDocumentToggle = (documentId: string) => {
    if (onDocumentSelect) {
      onDocumentSelect(documentId);
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="animate-pulse bg-gray-200 dark:bg-gray-700 rounded-lg h-16"></div>
        ))}
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        <div className="mx-auto h-12 w-12 text-gray-300 dark:text-gray-600 mb-4">
          <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
        <p className="text-lg font-medium">No documents uploaded</p>
        <p className="text-sm">Upload a PDF to get started</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
          Uploaded Documents ({documents.length})
        </h3>
        {onDocumentSelect && (
          <button
            onClick={() => {
              // Toggle all documents
              const allSelected = documents.every(doc => selectedDocuments.includes(doc.document_id));
              documents.forEach(doc => {
                if (allSelected && selectedDocuments.includes(doc.document_id)) {
                  onDocumentSelect(doc.document_id);
                } else if (!allSelected && !selectedDocuments.includes(doc.document_id)) {
                  onDocumentSelect(doc.document_id);
                }
              });
            }}
            className="text-sm text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300"
          >
            {documents.length > 0 && documents.every(doc => selectedDocuments.includes(doc.document_id))
              ? 'Deselect All'
              : 'Select All'
            }
          </button>
        )}
      </div>

      {documents.map((document) => {
        const isDeleting = deletingIds.has(document.document_id);
        const isSelected = selectedDocuments.includes(document.document_id);

        return (
          <div
            key={document.document_id}
            className={`
              relative bg-white dark:bg-gray-800 border rounded-lg p-4 transition-all duration-200
              ${isSelected 
                ? 'border-blue-500 bg-blue-50 dark:bg-blue-950' 
                : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
              }
              ${isDeleting ? 'opacity-50' : ''}
            `}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3 flex-1 min-w-0">
                {onDocumentSelect && (
                  <input
                    type="checkbox"
                    checked={isSelected}
                    onChange={() => handleDocumentToggle(document.document_id)}
                    className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  />
                )}
                
                <div className="flex-shrink-0">
                  <div className="h-10 w-10 bg-red-100 dark:bg-red-900 rounded-lg flex items-center justify-center">
                    <svg className="h-6 w-6 text-red-600 dark:text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                    </svg>
                  </div>
                </div>

                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
                    {document.filename}
                  </h4>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {document.chunks_count} chunks processed
                  </p>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={() => handleDelete(document.document_id)}
                  disabled={isDeleting}
                  className="p-2 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
                  title="Delete document"
                >
                  {isDeleting ? (
                    <div className="animate-spin h-4 w-4 border-2 border-current border-t-transparent rounded-full"></div>
                  ) : (
                    <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  )}
                </button>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
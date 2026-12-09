'use client'

import { useState, useEffect } from 'react'
import { Check, FileText, Loader2 } from 'lucide-react'
import axios from 'axios'

interface Document {
    doc_id: string
    filename: string
    type: string
    chunks: number
}

interface DocumentSelectorProps {
    selectedDocs: string[]
    onSelectionChange: (docIds: string[]) => void
    className?: string
}

export default function DocumentSelector({
    selectedDocs,
    onSelectionChange,
    className = ''
}: DocumentSelectorProps) {
    const [documents, setDocuments] = useState<Document[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        fetchDocuments()
    }, [])

    const fetchDocuments = async () => {
        try {
            setLoading(true)
            const response = await axios.get('http://localhost:8000/api/generate/documents', { timeout: 360000 }) // 6 minutes timeout

            if (response.data.success) {
                setDocuments(response.data.documents)
            } else {
                setError('Failed to fetch documents')
            }
        } catch (err) {
            console.error('Error fetching documents:', err)
            setError('Error loading documents')
        } finally {
            setLoading(false)
        }
    }

    const toggleDocument = (docId: string) => {
        if (selectedDocs.includes(docId)) {
            onSelectionChange(selectedDocs.filter(id => id !== docId))
        } else {
            onSelectionChange([...selectedDocs, docId])
        }
    }

    const selectAll = () => {
        onSelectionChange(documents.map(doc => doc.doc_id))
    }

    const selectNone = () => {
        onSelectionChange([])
    }

    const getFileIcon = (type: string) => {
        switch (type) {
            case 'pdf':
                return '📄'
            case 'pptx':
                return '📊'
            case 'excel':
                return '📈'
            case 'image':
                return '🖼️'
            case 'audio':
                return '🎵'
            case 'video':
                return '🎬'
            default:
                return '📄'
        }
    }

    if (loading) {
        return (
            <div className={`card ${className}`}>
                <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-6 h-6 animate-spin mr-2" />
                    <span>Loading documents...</span>
                </div>
            </div>
        )
    }

    if (error) {
        return (
            <div className={`card ${className}`}>
                <div className="text-center py-8">
                    <p className="text-red-600 mb-4">{error}</p>
                    <button
                        onClick={fetchDocuments}
                        className="btn btn-primary"
                    >
                        Retry
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className={`card ${className}`}>
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Select Documents</h3>
                <div className="flex space-x-2">
                    <button
                        onClick={selectAll}
                        className="text-sm text-primary-600 hover:text-primary-700"
                    >
                        Select All
                    </button>
                    <span className="text-gray-300">|</span>
                    <button
                        onClick={selectNone}
                        className="text-sm text-primary-600 hover:text-primary-700"
                    >
                        Select None
                    </button>
                </div>
            </div>

            <div className="space-y-2">
                {documents.map((doc) => (
                    <div
                        key={doc.doc_id}
                        className={`flex items-center p-3 rounded-lg border cursor-pointer transition-colors ${selectedDocs.includes(doc.doc_id)
                            ? 'border-primary-500 bg-primary-50'
                            : 'border-gray-200 hover:border-gray-300'
                            }`}
                        onClick={() => toggleDocument(doc.doc_id)}
                    >
                        <div className="flex-shrink-0 mr-3">
                            {selectedDocs.includes(doc.doc_id) ? (
                                <Check className="w-5 h-5 text-primary-600" />
                            ) : (
                                <div className="w-5 h-5 border-2 border-gray-300 rounded"></div>
                            )}
                        </div>

                        <div className="flex-1 min-w-0">
                            <div className="flex items-center space-x-2">
                                <span className="text-lg">{getFileIcon(doc.type)}</span>
                                <span className="font-medium text-gray-900 truncate">
                                    {doc.filename}
                                </span>
                            </div>
                            <div className="flex items-center space-x-4 text-sm text-gray-500 mt-1">
                                <span className="capitalize">{doc.type}</span>
                                <span>{doc.chunks} chunks</span>
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            {documents.length === 0 && (
                <div className="text-center py-8 text-gray-500">
                    <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                    <p>No documents available</p>
                    <p className="text-sm">Upload some documents first</p>
                </div>
            )}

            {selectedDocs.length > 0 && (
                <div className="mt-4 p-3 bg-primary-50 rounded-lg">
                    <p className="text-sm text-primary-700">
                        <strong>{selectedDocs.length}</strong> document{selectedDocs.length !== 1 ? 's' : ''} selected
                    </p>
                </div>
            )}
        </div>
    )
}

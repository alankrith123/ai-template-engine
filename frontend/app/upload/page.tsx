'use client'

import { useState } from 'react'
import FileUploader from '../../components/FileUploader'
import { Database, CheckCircle } from 'lucide-react'
import axios from 'axios'

interface UploadStats {
  total_chunks: number
  documents: number
  chunks_per_document: Record<string, number>
}

export default function UploadPage() {
  const [uploadStats, setUploadStats] = useState<UploadStats | null>(null)
  const [loading, setLoading] = useState(false)

  const loadStats = async () => {
    setLoading(true)
    try {
      const response = await axios.get('http://localhost:8000/api/upload/stats')
      setUploadStats(response.data.index_stats)
    } catch (error) {
      console.error('Failed to load stats:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleUploadComplete = (results: any[]) => {
    // Reload stats after upload
    loadStats()
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          Upload Documents
        </h1>
        <p className="text-gray-600">
          Upload your source documents to build the knowledge base for content generation.
          Supported formats include PDF, PowerPoint, Excel, images, audio, and video files.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        {/* Upload Section */}
        <div className="space-y-6">
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              Select Files
            </h2>
            <FileUploader onUploadComplete={handleUploadComplete} />
          </div>
        </div>

        {/* Stats Section */}
        <div className="space-y-6">
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-900">
                Index Statistics
              </h2>
              <button
                onClick={loadStats}
                disabled={loading}
                className="btn btn-secondary"
              >
                {loading ? (
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-gray-600"></div>
                ) : (
                  'Refresh'
                )}
              </button>
            </div>

            {uploadStats ? (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-blue-50 p-4 rounded-lg">
                    <div className="flex items-center">
                      <Database className="w-6 h-6 text-blue-600 mr-2" />
                      <div>
                        <p className="text-sm text-blue-600">Total Chunks</p>
                        <p className="text-2xl font-bold text-blue-900">
                          {uploadStats.total_chunks}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-green-50 p-4 rounded-lg">
                    <div className="flex items-center">
                      <CheckCircle className="w-6 h-6 text-green-600 mr-2" />
                      <div>
                        <p className="text-sm text-green-600">Documents</p>
                        <p className="text-2xl font-bold text-green-900">
                          {uploadStats.documents}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>

                {uploadStats.documents > 0 && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">
                      Documents Overview:
                    </h3>
                    <div className="space-y-2 max-h-40 overflow-y-auto">
                      {Object.entries(uploadStats.chunks_per_document).map(([docId, chunks]) => (
                        <div key={docId} className="flex justify-between items-center text-sm">
                          <span className="text-gray-600 truncate">
                            {docId.substring(0, 8)}...
                          </span>
                          <span className="font-medium text-gray-900">
                            {chunks} chunks
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-8">
                <Database className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600">
                  No documents uploaded yet. Upload files to see statistics.
                </p>
                <button
                  onClick={loadStats}
                  className="btn btn-primary mt-4"
                >
                  Check Status
                </button>
              </div>
            )}
          </div>

          {/* Supported Formats */}
          <div className="card">
            <h3 className="font-semibold text-gray-900 mb-3">
              Supported Formats
            </h3>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div className="flex items-center">
                <span className="text-lg mr-2">📄</span>
                <span>PDF Documents</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">📊</span>
                <span>PowerPoint (PPTX)</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">📈</span>
                <span>Excel Files</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">🖼️</span>
                <span>Images (JPG, PNG)</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">🎥</span>
                <span>Video Files</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">🎵</span>
                <span>Audio Files</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">📝</span>
                <span>Word Documents</span>
              </div>
              <div className="flex items-center">
                <span className="text-lg mr-2">📄</span>
                <span>Text Files</span>
              </div>
            </div>
          </div>

          {/* Processing Info */}
          <div className="card bg-blue-50 border-blue-200">
            <h3 className="font-semibold text-blue-900 mb-2">
              Processing Information
            </h3>
            <ul className="text-sm text-blue-800 space-y-1">
              <li>• PDFs: Text extracted per page</li>
              <li>• PPTX: Text from slides</li>
              <li>• Excel: Data converted to text</li>
              <li>• Images: OCR text extraction</li>
              <li>• Audio/Video: Speech-to-text</li>
              <li>• All content indexed for retrieval</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}

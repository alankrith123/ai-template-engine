'use client'

import { useState, useCallback } from 'react'
import { Upload, File, X, CheckCircle, AlertCircle } from 'lucide-react'
import axios from 'axios'

interface UploadResult {
  filename: string
  file_id?: string
  file_type?: string
  status: string
  error?: string
  chunks: number
}

interface FileUploadProps {
  onUploadComplete?: (results: UploadResult[]) => void
}

export default function FileUploader({ onUploadComplete }: FileUploadProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [files, setFiles] = useState<File[]>([])
  const [uploading, setUploading] = useState(false)
  const [uploadResults, setUploadResults] = useState<UploadResult[]>([])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)

    const droppedFiles = Array.from(e.dataTransfer.files)
    setFiles(prev => [...prev, ...droppedFiles])
  }, [])

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const selectedFiles = Array.from(e.target.files)
      setFiles(prev => [...prev, ...selectedFiles])
    }
  }, [])

  const removeFile = useCallback((index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }, [])

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase()

    switch (ext) {
      case 'pdf':
        return '📄'
      case 'pptx':
      case 'ppt':
        return '📊'
      case 'xlsx':
      case 'xls':
      case 'csv':
        return '📈'
      case 'jpg':
      case 'jpeg':
      case 'png':
      case 'gif':
        return '🖼️'
      case 'mp4':
      case 'avi':
      case 'mov':
        return '🎥'
      case 'mp3':
      case 'wav':
        return '🎵'
      case 'docx':
      case 'doc':
        return '📝'
      default:
        return '📄'
    }
  }

  const uploadFiles = async () => {
    if (files.length === 0) return

    setUploading(true)
    setUploadResults([])

    try {
      const formData = new FormData()
      files.forEach(file => {
        formData.append('files', file)
      })

      const response = await axios.post('http://localhost:8000/api/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })

      const results = response.data.results
      setUploadResults(results)

      if (onUploadComplete) {
        onUploadComplete(results)
      }

      // Clear files after successful upload
      setFiles([])

    } catch (error) {
      console.error('Upload error:', error)
      setUploadResults([{
        filename: 'Upload Failed',
        status: 'error',
        error: 'Failed to upload files. Please try again.',
        chunks: 0
      }])
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Drop Zone */}
      <div
        className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${isDragging
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-300 hover:border-gray-400'
          }`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          Drop files here or click to browse
        </h3>
        <p className="text-gray-600 mb-4">
          Supports PDF, PPTX, Excel, Images, Audio, Video, and Text files
        </p>
        <input
          type="file"
          multiple
          accept=".pdf,.pptx,.ppt,.xlsx,.xls,.csv,.jpg,.jpeg,.png,.gif,.mp4,.avi,.mov,.mp3,.wav,.txt,.docx,.doc"
          onChange={handleFileSelect}
          className="hidden"
          id="file-input"
        />
        <label
          htmlFor="file-input"
          className="btn btn-primary cursor-pointer"
        >
          Select Files
        </label>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="space-y-3">
          <h4 className="font-medium text-gray-900">Selected Files</h4>
          {files.map((file, index) => (
            <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <div className="flex items-center space-x-3">
                <span className="text-xl">{getFileIcon(file.name)}</span>
                <div>
                  <p className="font-medium text-gray-900">{file.name}</p>
                  <p className="text-sm text-gray-600">{formatFileSize(file.size)}</p>
                </div>
              </div>
              <button
                onClick={() => removeFile(index)}
                className="text-gray-400 hover:text-red-500"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          ))}

          <button
            onClick={uploadFiles}
            disabled={uploading}
            className="btn btn-primary w-full"
          >
            {uploading ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                Uploading...
              </>
            ) : (
              'Upload Files'
            )}
          </button>
        </div>
      )}

      {/* Upload Results */}
      {uploadResults.length > 0 && (
        <div className="space-y-3">
          <h4 className="font-medium text-gray-900">Upload Results</h4>
          {uploadResults.map((result, index) => (
            <div key={index} className="flex items-start space-x-3 p-3 bg-white rounded-lg border">
              {result.status === 'success' && (
                <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
              )}
              {result.status === 'error' && (
                <AlertCircle className="w-5 h-5 text-red-500 mt-0.5" />
              )}
              {result.status === 'warning' && (
                <AlertCircle className="w-5 h-5 text-yellow-500 mt-0.5" />
              )}

              <div className="flex-1">
                <p className="font-medium text-gray-900">{result.filename}</p>
                {result.error && (
                  <p className="text-sm text-red-600">{result.error}</p>
                )}
                {result.status === 'success' && (
                  <p className="text-sm text-gray-600">
                    Processed {result.chunks} chunks • Type: {result.file_type}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

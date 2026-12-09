'use client'

import { useState, useEffect } from 'react'
import Preview from '../../components/Preview'
import DocumentSelector from '../../components/DocumentSelector'
import { FileText, Upload, MessageSquare } from 'lucide-react'
import Link from 'next/link'
import axios from 'axios'

interface Template {
  title: string
  sections: Array<{
    id: string
    title: string
    requirements: {
      tone: string
      length: string
      focus: string
    }
  }>
  output_formats: string[]
  metadata: object
}

export default function PreviewPage() {
  const [template, setTemplate] = useState<Template | null>(null)
  const [hasDocuments, setHasDocuments] = useState(false)
  const [loading, setLoading] = useState(true)
  const [selectedDocs, setSelectedDocs] = useState<string[]>([])

  useEffect(() => {
    checkStatus()
  }, [])

  const checkStatus = async () => {
    try {
      // Check if there are uploaded documents
      const uploadResponse = await axios.get('http://localhost:8000/api/upload/stats')
      const hasUploads = uploadResponse.data.index_stats.total_chunks > 0
      setHasDocuments(hasUploads)

      // Try to load example template
      const templateResponse = await axios.get('http://localhost:8000/api/template/example')
      if (templateResponse.data.success) {
        setTemplate(templateResponse.data.template)
      }
    } catch (error) {
      console.error('Failed to check status:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
          <p className="text-gray-600 mt-4">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          Preview & Export
        </h1>
        <p className="text-gray-600">
          Generate content for your template sections and export to DOCX or PPTX formats.
          All generated content includes automatic citations from your uploaded documents.
        </p>
      </div>

      {/* Status Checks */}
      {(!hasDocuments || !template) && (
        <div className="mb-8 space-y-4">
          {!hasDocuments && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <div className="flex items-start">
                <Upload className="w-5 h-5 text-yellow-600 mt-0.5 mr-3" />
                <div>
                  <h3 className="text-sm font-medium text-yellow-800">
                    No Documents Uploaded
                  </h3>
                  <p className="text-sm text-yellow-700 mt-1">
                    You need to upload documents first to generate content with citations.
                  </p>
                  <Link
                    href="/upload"
                    className="inline-flex items-center mt-2 text-sm font-medium text-yellow-800 hover:text-yellow-900"
                  >
                    Upload Documents →
                  </Link>
                </div>
              </div>
            </div>
          )}

          {!template && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-start">
                <MessageSquare className="w-5 h-5 text-blue-600 mt-0.5 mr-3" />
                <div>
                  <h3 className="text-sm font-medium text-blue-800">
                    No Template Configured
                  </h3>
                  <p className="text-sm text-blue-700 mt-1">
                    Create or customize a template to define your document structure.
                  </p>
                  <Link
                    href="/chat"
                    className="inline-flex items-center mt-2 text-sm font-medium text-blue-800 hover:text-blue-900"
                  >
                    Edit Template →
                  </Link>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Document Selection */}
      {hasDocuments && template && (
        <div className="mb-8">
          <DocumentSelector
            selectedDocs={selectedDocs}
            onSelectionChange={setSelectedDocs}
          />
        </div>
      )}

      {/* Preview Component */}
      <Preview template={template} selectedDocs={selectedDocs} />

      {/* Help Section */}
      <div className="mt-12 card bg-gray-50">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          How to Use Preview & Export
        </h3>

        <div className="grid md:grid-cols-2 gap-6">
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Generation Process:</h4>
            <ul className="text-sm text-gray-600 space-y-1">
              <li>1. Select documents you want to use for content generation</li>
              <li>2. Click "Generate" for individual sections</li>
              <li>3. Or use "Generate All" to create all content</li>
              <li>4. Content is generated with automatic citations</li>
              <li>5. Citations reference your selected documents</li>
            </ul>
          </div>

          <div>
            <h4 className="font-medium text-gray-900 mb-2">Export Options:</h4>
            <ul className="text-sm text-gray-600 space-y-1">
              <li>• DOCX: Structured Word document with sections</li>
              <li>• PPTX: PowerPoint slides (one per section)</li>
              <li>• Both formats include references section</li>
              <li>• Citations are properly formatted and numbered</li>
            </ul>
          </div>
        </div>

        <div className="mt-6 p-4 bg-white rounded-lg border border-gray-200">
          <h4 className="font-medium text-gray-900 mb-2">Citation Format:</h4>
          <p className="text-sm text-gray-600 mb-2">
            Generated content includes citations like [^1], [^2] that reference specific pages,
            slides, or timestamps in your source documents.
          </p>
          <div className="text-xs text-gray-500 bg-gray-50 p-2 rounded">
            Example: "Market revenue increased by 15% [^1] while operational costs decreased [^2]."
          </div>
        </div>
      </div>
    </div>
  )
}
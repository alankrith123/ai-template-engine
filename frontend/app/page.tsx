'use client'

import { FileText, Upload, MessageSquare, Eye, Download } from 'lucide-react'
import Link from 'next/link'

export default function HomePage() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      {/* Hero Section */}
      <div className="text-center mb-16">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          AI Template Engine
        </h1>
        <p className="text-xl text-gray-600 max-w-3xl mx-auto">
          Transform your documents into structured reports with AI-powered content generation, 
          automatic citations, and professional formatting.
        </p>
      </div>

      {/* Features Grid */}
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8 mb-16">
        <div className="card text-center">
          <Upload className="w-12 h-12 text-primary-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Multi-format Upload</h3>
          <p className="text-gray-600 text-sm">
            Support for PDF, PPTX, Excel, images, audio, and video files
          </p>
        </div>

        <div className="card text-center">
          <MessageSquare className="w-12 h-12 text-primary-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Template Chat</h3>
          <p className="text-gray-600 text-sm">
            Edit document templates using natural language instructions
          </p>
        </div>

        <div className="card text-center">
          <FileText className="w-12 h-12 text-primary-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">AI Generation</h3>
          <p className="text-gray-600 text-sm">
            Generate content with automatic citations and fact verification
          </p>
        </div>

        <div className="card text-center">
          <Download className="w-12 h-12 text-primary-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Export Formats</h3>
          <p className="text-gray-600 text-sm">
            Download as Word documents or PowerPoint presentations
          </p>
        </div>
      </div>

      {/* Quick Start */}
      <div className="card max-w-4xl mx-auto">
        <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
          Quick Start Guide
        </h2>
        
        <div className="grid md:grid-cols-4 gap-6">
          <div className="text-center">
            <div className="w-8 h-8 bg-primary-600 text-white rounded-full flex items-center justify-center mx-auto mb-3 font-bold">
              1
            </div>
            <h3 className="font-semibold mb-2">Upload Files</h3>
            <p className="text-sm text-gray-600">Upload your source documents</p>
            <Link href="/upload" className="btn btn-primary mt-3 inline-block">
              Upload
            </Link>
          </div>

          <div className="text-center">
            <div className="w-8 h-8 bg-primary-600 text-white rounded-full flex items-center justify-center mx-auto mb-3 font-bold">
              2
            </div>
            <h3 className="font-semibold mb-2">Edit Template</h3>
            <p className="text-sm text-gray-600">Customize your document structure</p>
            <Link href="/chat" className="btn btn-primary mt-3 inline-block">
              Chat
            </Link>
          </div>

          <div className="text-center">
            <div className="w-8 h-8 bg-primary-600 text-white rounded-full flex items-center justify-center mx-auto mb-3 font-bold">
              3
            </div>
            <h3 className="font-semibold mb-2">Preview</h3>
            <p className="text-sm text-gray-600">Review generated content</p>
            <Link href="/preview" className="btn btn-primary mt-3 inline-block">
              Preview
            </Link>
          </div>

          <div className="text-center">
            <div className="w-8 h-8 bg-primary-600 text-white rounded-full flex items-center justify-center mx-auto mb-3 font-bold">
              4
            </div>
            <h3 className="font-semibold mb-2">Download</h3>
            <p className="text-sm text-gray-600">Export as DOCX or PPTX</p>
            <button className="btn btn-primary mt-3" disabled>
              <Download className="w-4 h-4 mr-2" />
              Export
            </button>
          </div>
        </div>
      </div>

      {/* Demo Flow */}
      <div className="mt-16 text-center">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Demo Flow
        </h2>
        <div className="bg-gray-100 rounded-lg p-6 max-w-4xl mx-auto">
          <div className="space-y-4 text-left">
            <div className="flex items-start space-x-3">
              <span className="flex-shrink-0 w-6 h-6 bg-green-500 text-white rounded-full flex items-center justify-center text-sm">✓</span>
              <span>Upload PDF + PPTX + Excel files</span>
            </div>
            <div className="flex items-start space-x-3">
              <span className="flex-shrink-0 w-6 h-6 bg-green-500 text-white rounded-full flex items-center justify-center text-sm">✓</span>
              <span>Chat: "Add Executive Summary. Tone formal. Output DOCX + PPTX."</span>
            </div>
            <div className="flex items-start space-x-3">
              <span className="flex-shrink-0 w-6 h-6 bg-green-500 text-white rounded-full flex items-center justify-center text-sm">✓</span>
              <span>Preview shows executive summary with footnotes [^1], [^2], [^3]</span>
            </div>
            <div className="flex items-start space-x-3">
              <span className="flex-shrink-0 w-6 h-6 bg-green-500 text-white rounded-full flex items-center justify-center text-sm">✓</span>
              <span>Chat: "Change Market Overview → Customer Segments, 150 words"</span>
            </div>
            <div className="flex items-start space-x-3">
              <span className="flex-shrink-0 w-6 h-6 bg-green-500 text-white rounded-full flex items-center justify-center text-sm">✓</span>
              <span>Download structured DOCX report + PPTX slides</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

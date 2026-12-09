'use client'

import { useState, useEffect } from 'react'
import ChatBox from '../../components/ChatBox'
import { Settings, FileText, Download } from 'lucide-react'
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
  metadata: {
    author?: string
    created_date?: string
    version?: string
  }
}

export default function ChatPage() {
  const [template, setTemplate] = useState<Template | null>(null)
  const [showTemplateJson, setShowTemplateJson] = useState(false)

  // Load example template on mount
  useEffect(() => {
    loadExampleTemplate()
  }, [])

  const loadExampleTemplate = async () => {
    try {
      const response = await axios.get('http://localhost:8000/api/template/example')
      if (response.data.success) {
        setTemplate(response.data.template)
      }
    } catch (error) {
      console.error('Failed to load example template:', error)
    }
  }

  const createNewTemplate = async () => {
    try {
      const response = await axios.post('http://localhost:8000/api/template/create', {
        title: 'New Business Document'
      })
      if (response.data.success) {
        setTemplate(response.data.template)
      }
    } catch (error) {
      console.error('Failed to create template:', error)
    }
  }

  const downloadTemplate = () => {
    if (!template) return

    const dataStr = JSON.stringify(template, null, 2)
    const dataBlob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(dataBlob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${template.title.replace(/\s+/g, '_').toLowerCase()}_template.json`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          Template Editor
        </h1>
        <p className="text-gray-600">
          Use natural language to modify your document template. 
          The AI will understand your instructions and update the template structure accordingly.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-8 h-[calc(100vh-200px)]">
        {/* Chat Interface */}
        <div className="card flex flex-col h-full">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">
              Template Assistant
            </h2>
            <div className="flex space-x-2">
              <button
                onClick={createNewTemplate}
                className="btn btn-secondary"
              >
                New Template
              </button>
              <button
                onClick={loadExampleTemplate}
                className="btn btn-secondary"
              >
                Load Example
              </button>
            </div>
          </div>
          
          <div className="flex-1">
            <ChatBox 
              template={template} 
              onTemplateUpdate={setTemplate}
            />
          </div>
        </div>

        {/* Template Preview */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">
              Current Template
            </h2>
            <div className="flex space-x-2">
              <button
                onClick={() => setShowTemplateJson(!showTemplateJson)}
                className="btn btn-secondary"
                title="Toggle JSON view"
              >
                <Settings className="w-4 h-4" />
              </button>
              {template && (
                <button
                  onClick={downloadTemplate}
                  className="btn btn-secondary"
                  title="Download template"
                >
                  <Download className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>

          {template ? (
            <div className="space-y-4">
              {showTemplateJson ? (
                <div className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-auto max-h-96">
                  <pre className="text-sm">
                    {JSON.stringify(template, null, 2)}
                  </pre>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Template Header */}
                  <div className="border-b border-gray-200 pb-4">
                    <h3 className="text-lg font-semibold text-gray-900">
                      {template.title}
                    </h3>
                    <div className="flex items-center space-x-4 text-sm text-gray-600 mt-2">
                      <span>{template.sections.length} sections</span>
                      <span>Formats: {template.output_formats.join(', ')}</span>
                    </div>
                  </div>

                  {/* Sections */}
                  <div className="space-y-4">
                    <h4 className="font-medium text-gray-900">Sections:</h4>
                    {template.sections.map((section, index) => (
                      <div key={section.id} className="bg-gray-50 p-4 rounded-lg">
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <h5 className="font-medium text-gray-900">
                              {index + 1}. {section.title}
                            </h5>
                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 mt-2 text-sm">
                              <div>
                                <span className="text-gray-600">Tone:</span>
                                <span className="ml-1 font-medium text-gray-900">
                                  {section.requirements.tone}
                                </span>
                              </div>
                              <div>
                                <span className="text-gray-600">Length:</span>
                                <span className="ml-1 font-medium text-gray-900">
                                  {section.requirements.length}
                                </span>
                              </div>
                              <div>
                                <span className="text-gray-600">Focus:</span>
                                <span className="ml-1 font-medium text-gray-900">
                                  {section.requirements.focus || 'General'}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Output Formats */}
                  <div className="border-t border-gray-200 pt-4">
                    <h4 className="font-medium text-gray-900 mb-2">Output Formats:</h4>
                    <div className="flex space-x-2">
                      {template.output_formats.map((format) => (
                        <span
                          key={format}
                          className="inline-flex items-center px-3 py-1 bg-blue-100 text-blue-800 text-sm font-medium rounded-full"
                        >
                          <FileText className="w-3 h-3 mr-1" />
                          {format.toUpperCase()}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-12">
              <FileText className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                No Template Loaded
              </h3>
              <p className="text-gray-600 mb-4">
                Start chatting to create or modify a template, or load an example.
              </p>
              <div className="space-x-2">
                <button
                  onClick={createNewTemplate}
                  className="btn btn-primary"
                >
                  Create New Template
                </button>
                <button
                  onClick={loadExampleTemplate}
                  className="btn btn-secondary"
                >
                  Load Example
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div className="mt-8 card bg-blue-50 border-blue-200">
        <h3 className="font-semibold text-blue-900 mb-3">
          Template Editing Instructions
        </h3>
        <div className="grid md:grid-cols-2 gap-4 text-sm text-blue-800">
          <div>
            <h4 className="font-medium mb-2">Example Commands:</h4>
            <ul className="space-y-1">
              <li>• "Add Executive Summary section"</li>
              <li>• "Change tone to casual for all sections"</li>
              <li>• "Make Market Analysis 300 words"</li>
              <li>• "Remove the Introduction section"</li>
            </ul>
          </div>
          <div>
            <h4 className="font-medium mb-2">Available Options:</h4>
            <ul className="space-y-1">
              <li>• Tones: formal, casual, professional, analytical</li>
              <li>• Lengths: short (50-100), medium (150-250), long (300-500)</li>
              <li>• Formats: docx, pptx</li>
              <li>• Custom focus areas for each section</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}

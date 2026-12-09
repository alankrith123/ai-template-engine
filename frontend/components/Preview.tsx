'use client'

import { useState, useEffect } from 'react'
import { Download, FileText, Presentation, RefreshCw, Eye } from 'lucide-react'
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
  metadata: Record<string, any>
}

interface SectionContent {
  success: boolean
  text: string
  citations: Array<{
    source_ref: string
    doc_id: string
    page_info: string
    metadata: Record<string, any>
    relevance_score?: number
    source_snippet?: string
  }>
  plan?: object
}

interface PreviewProps {
  template: Template | null
  selectedDocs?: string[]
}

export default function Preview({ template, selectedDocs = [] }: PreviewProps) {
  const [sectionsContent, setSectionsContent] = useState<Record<string, SectionContent>>({})
  const [generating, setGenerating] = useState<Record<string, boolean>>({})
  const [references, setReferences] = useState('')
  const [exporting, setExporting] = useState<Record<string, boolean>>({})

  const generateSection = async (sectionId: string) => {
    if (!template) return

    const section = template.sections.find(s => s.id === sectionId)
    if (!section) {
      console.error('Section not found:', sectionId, 'Available sections:', template.sections.map(s => s.id))
      return
    }

    console.log('Starting generation for section:', sectionId)
    console.log('Section data:', section)
    console.log('Selected docs:', selectedDocs)
    console.log('Template:', template)

    setGenerating(prev => ({ ...prev, [sectionId]: true }))

    try {
      const requestData = {
        section_info: section,
        query: `${section.title} ${section.requirements.focus}`,
        max_chunks: 3,
        doc_ids: selectedDocs
      }

      console.log('Sending request to:', `http://localhost:8000/api/generate/section/${sectionId}`)
      console.log('Request data:', requestData)

      const response = await axios.post(`http://localhost:8000/api/generate/section/${sectionId}`, requestData, {
        timeout: 360000 // 6 minutes timeout
      })

      console.log('Response received:', response.status)
      console.log('Response data:', response.data)

      if (response.data.success) {
        console.log('Generation successful for section:', sectionId)
        setSectionsContent(prev => ({
          ...prev,
          [sectionId]: response.data
        }))
      } else {
        console.error('Generation failed for section:', sectionId, 'Error:', response.data.error)
        setSectionsContent(prev => ({
          ...prev,
          [sectionId]: {
            success: false,
            text: `Error: ${response.data.error}`,
            citations: []
          }
        }))
      }
    } catch (error) {
      console.error('Generation error for section:', sectionId, error)
      console.error('Error details:', {
        message: error.message,
        response: error.response?.data,
        status: error.response?.status,
        config: error.config
      })
      setSectionsContent(prev => ({
        ...prev,
        [sectionId]: {
          success: false,
          text: 'Failed to generate content. Please try again.',
          citations: []
        }
      }))
    } finally {
      setGenerating(prev => ({ ...prev, [sectionId]: false }))
    }
  }

  const generateAllSections = async () => {
    if (!template) return

    console.log('Starting generation for all sections')
    console.log('Template sections:', template.sections.map(s => ({ id: s.id, title: s.title })))
    console.log('Selected docs:', selectedDocs)

    for (const section of template.sections) {
      console.log(`Generating section: ${section.id} - ${section.title}`)
      await generateSection(section.id)
    }

    // Get references after all sections are generated
    try {
      console.log('Fetching references...')
      const refResponse = await axios.get('http://localhost:8000/api/generate/references')
      if (refResponse.data.success) {
        setReferences(refResponse.data.references)
        console.log('References fetched successfully')
      } else {
        console.error('References fetch failed:', refResponse.data)
      }
    } catch (error) {
      console.error('References error:', error)
    }
  }

  const exportDocument = async (format: 'docx' | 'pptx') => {
    if (!template) return

    setExporting(prev => ({ ...prev, [format]: true }))

    try {
      const response = await axios.post(`http://localhost:8000/api/export/${format}`, {
        template_data: template,
        sections_content: sectionsContent,
        format: format,
        include_references: true
      })

      if (response.data.success) {
        // Trigger download
        const downloadUrl = response.data.download_url
        const link = document.createElement('a')
        link.href = downloadUrl
        link.download = response.data.filename
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
      } else {
        alert(`Export failed: ${response.data.error}`)
      }
    } catch (error) {
      console.error('Export error:', error)
      alert('Export failed. Please try again.')
    } finally {
      setExporting(prev => ({ ...prev, [format]: false }))
    }
  }

  const renderCitationLink = (text: string) => {
    // Replace [^n] with clickable links
    return text.replace(/\[\^(\d+)\]/g, (match, num) => {
      return `<sup><a href="#ref-${num}" class="text-blue-600 hover:text-blue-800">[${num}]</a></sup>`
    })
  }

  if (!template) {
    return (
      <div className="text-center py-12">
        <Eye className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          No Template Available
        </h3>
        <p className="text-gray-600">
          Please create a template first using the Chat interface.
        </p>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Document Selection Warning */}
      {selectedDocs.length === 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <div className="flex items-start">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-yellow-800">
                No Documents Selected
              </h3>
              <div className="mt-2 text-sm text-yellow-700">
                <p>Please select documents above to generate content with citations from your uploaded files.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{template.title}</h1>
          <p className="text-gray-600 mt-1">
            {template.sections.length} sections • {template.output_formats.join(', ')} formats
          </p>
        </div>

        <div className="flex space-x-2">
          <button
            onClick={generateAllSections}
            disabled={Object.values(generating).some(Boolean) || selectedDocs.length === 0}
            className="btn btn-primary"
          >
            {Object.values(generating).some(Boolean) ? (
              <>
                <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4 mr-2" />
                Generate All
              </>
            )}
          </button>
        </div>
      </div>

      {/* Export Buttons */}
      <div className="flex space-x-4 p-4 bg-gray-50 rounded-lg">
        <button
          onClick={() => exportDocument('docx')}
          disabled={exporting.docx || Object.keys(sectionsContent).length === 0}
          className="btn btn-primary flex-1"
        >
          {exporting.docx ? (
            <>
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
              Exporting...
            </>
          ) : (
            <>
              <FileText className="w-4 h-4 mr-2" />
              Export DOCX
            </>
          )}
        </button>

        <button
          onClick={() => exportDocument('pptx')}
          disabled={exporting.pptx || Object.keys(sectionsContent).length === 0}
          className="btn btn-primary flex-1"
        >
          {exporting.pptx ? (
            <>
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
              Exporting...
            </>
          ) : (
            <>
              <Presentation className="w-4 h-4 mr-2" />
              Export PPTX
            </>
          )}
        </button>
      </div>

      {/* Sections */}
      <div className="space-y-6">
        {template.sections.map((section) => {
          const content = sectionsContent[section.id]
          const isGenerating = generating[section.id]

          return (
            <div key={section.id} className="card">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h2 className="text-xl font-semibold text-gray-900">
                    {section.title}
                  </h2>
                  <div className="flex items-center space-x-4 text-sm text-gray-600 mt-1">
                    <span>Tone: {section.requirements.tone}</span>
                    <span>Length: {section.requirements.length}</span>
                    {section.requirements.focus && (
                      <span>Focus: {section.requirements.focus}</span>
                    )}
                  </div>
                </div>

                <button
                  onClick={() => generateSection(section.id)}
                  disabled={isGenerating || selectedDocs.length === 0}
                  className="btn btn-secondary"
                >
                  {isGenerating ? (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2" />
                      Generate
                    </>
                  )}
                </button>
              </div>

              <div className="prose max-w-none">
                {content ? (
                  content.success ? (
                    <div
                      dangerouslySetInnerHTML={{
                        __html: renderCitationLink(content.text)
                          .split('\n')
                          .map(line => `<p>${line}</p>`)
                          .join('')
                      }}
                    />
                  ) : (
                    <p className="text-red-600">{content.text}</p>
                  )
                ) : (
                  <p className="text-gray-500 italic">
                    Click "Generate" to create content for this section
                  </p>
                )}
              </div>

              {content && content.citations && content.citations.length > 0 && (
                <div className="mt-6 pt-4 border-t border-gray-200">
                  <h4 className="text-lg font-semibold text-gray-800 mb-4 flex items-center">
                    📚 Detailed Source Citations
                  </h4>
                  <div className="space-y-4">
                    {content.citations.map((citation, index) => (
                      <div key={index} className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded-lg border border-blue-200 shadow-sm">
                        {/* Citation Header */}
                        <div className="flex items-start justify-between mb-3">
                          <div className="flex items-center space-x-3">
                            <span className="text-sm font-mono bg-blue-600 text-white px-3 py-1 rounded-full font-bold">
                              {citation.source_ref}
                            </span>
                            <div>
                              <h5 className="text-sm font-semibold text-gray-900">
                                📄 {citation.metadata?.filename || 'Unknown Document'}
                              </h5>
                              <p className="text-xs text-gray-600">
                                {citation.metadata?.document_type || 'Document'} • {citation.metadata?.file_extension || 'FILE'}
                              </p>
                            </div>
                          </div>
                          <div className="text-right">
                            <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                              {Math.round((citation.relevance_score || 0) * 100)}% Match
                            </span>
                          </div>
                        </div>

                        {/* Page Information */}
                        <div className="mb-3 p-2 bg-white rounded border-l-4 border-blue-500">
                          <p className="text-sm font-medium text-gray-800">
                            📍 <strong>Location:</strong> {citation.page_info}
                          </p>
                        </div>

                        {/* Source Content */}
                        {citation.source_snippet && (
                          <div className="bg-white p-3 rounded-lg border border-gray-200">
                            <h6 className="text-xs font-semibold text-gray-700 mb-2 uppercase tracking-wide">
                              📝 Original Source Text:
                            </h6>
                            <blockquote className="text-sm text-gray-700 italic leading-relaxed border-l-2 border-blue-300 pl-3">
                              "{citation.source_snippet}"
                            </blockquote>
                          </div>
                        )}

                        {/* Additional Metadata */}
                        <div className="mt-3 flex flex-wrap gap-2 text-xs text-gray-500">
                          <span className="bg-gray-100 px-2 py-1 rounded">
                            📁 {citation.metadata?.type?.toUpperCase() || 'UNKNOWN'}
                          </span>
                          {citation.metadata?.upload_date && (
                            <span className="bg-gray-100 px-2 py-1 rounded">
                              📅 {citation.metadata.upload_date}
                            </span>
                          )}
                          {citation.metadata?.file_size && (
                            <span className="bg-gray-100 px-2 py-1 rounded">
                              💾 {citation.metadata.file_size}
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Summary */}
                  <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <p className="text-sm text-yellow-800">
                      <strong>💡 Note:</strong> These citations show exactly which parts of your uploaded documents were used to generate this content.
                      Click on the page numbers to verify the information in your original documents.
                    </p>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* References */}
      {references && (
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">References</h2>
          <div
            className="prose max-w-none text-sm"
            dangerouslySetInnerHTML={{
              __html: references
                .split('\n')
                .map(line => `<p>${line}</p>`)
                .join('')
            }}
          />
        </div>
      )}
    </div>
  )
}

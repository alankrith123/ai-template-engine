'use client'

import { useState } from 'react'
import { Play, Loader2, CheckCircle, XCircle, FileText } from 'lucide-react'
import axios from 'axios'

interface Section {
    id: string
    title: string
    requirements: {
        tone: string
        length: string
        focus: string
    }
}

interface Template {
    title: string
    sections: Section[]
    output_formats: string[]
    metadata: {
        author?: string
        created_date?: string
        version?: string
    }
}

interface GenerationResult {
    section_id: string
    success: boolean
    text: string
    citations: any[]
    chunks_found: number
    error?: string
}

interface ContentGeneratorProps {
    template: Template | null
    selectedDocs: string[]
}

export default function ContentGenerator({ template, selectedDocs }: ContentGeneratorProps) {
    const [isGenerating, setIsGenerating] = useState(false)
    const [results, setResults] = useState<Record<string, GenerationResult>>({})
    const [currentSection, setCurrentSection] = useState<string | null>(null)
    const [progress, setProgress] = useState(0)

    const generateAllSections = async () => {
        if (!template || !template.sections.length) {
            alert('No template or sections available')
            return
        }

        if (selectedDocs.length === 0) {
            alert('Please select at least one document')
            return
        }

        setIsGenerating(true)
        setResults({})
        setProgress(0)

        try {
            const totalSections = template.sections.length

            for (let i = 0; i < totalSections; i++) {
                const section = template.sections[i]
                setCurrentSection(section.id)
                setProgress((i / totalSections) * 100)

                try {
                    const response = await axios.post(
                        `/api/generate/section/${section.id}`,
                        {
                            section_info: section,
                            query: `${section.title} ${section.requirements.focus}`,
                            max_chunks: 3,
                            doc_ids: selectedDocs
                        },
                        { timeout: 180000 } // 3 minutes timeout
                    )

                    setResults(prev => ({
                        ...prev,
                        [section.id]: {
                            section_id: section.id,
                            success: response.data.success,
                            text: response.data.text || '',
                            citations: response.data.citations || [],
                            chunks_found: response.data.chunks_found || 0,
                            error: response.data.error
                        }
                    }))

                } catch (error: any) {
                    console.error(`Error generating section ${section.id}:`, error)
                    setResults(prev => ({
                        ...prev,
                        [section.id]: {
                            section_id: section.id,
                            success: false,
                            text: '',
                            citations: [],
                            chunks_found: 0,
                            error: error.response?.data?.detail || error.message || 'Generation failed'
                        }
                    }))
                }
            }

            setProgress(100)
        } catch (error) {
            console.error('Generation error:', error)
        } finally {
            setIsGenerating(false)
            setCurrentSection(null)
        }
    }

    const generateSingleSection = async (section: Section) => {
        if (selectedDocs.length === 0) {
            alert('Please select at least one document')
            return
        }

        setCurrentSection(section.id)

        try {
            const response = await axios.post(
                `/api/generate/section/${section.id}`,
                {
                    section_info: section,
                    query: `${section.title} ${section.requirements.focus}`,
                    max_chunks: 3,
                    doc_ids: selectedDocs
                },
                { timeout: 180000 } // 3 minutes timeout
            )

            setResults(prev => ({
                ...prev,
                [section.id]: {
                    section_id: section.id,
                    success: response.data.success,
                    text: response.data.text || '',
                    citations: response.data.citations || [],
                    chunks_found: response.data.chunks_found || 0,
                    error: response.data.error
                }
            }))

        } catch (error: any) {
            console.error(`Error generating section ${section.id}:`, error)
            setResults(prev => ({
                ...prev,
                [section.id]: {
                    section_id: section.id,
                    success: false,
                    text: '',
                    citations: [],
                    chunks_found: 0,
                    error: error.response?.data?.detail || error.message || 'Generation failed'
                }
            }))
        } finally {
            setCurrentSection(null)
        }
    }

    const getStatusIcon = (sectionId: string) => {
        if (currentSection === sectionId) {
            return <Loader2 className="w-4 h-4 animate-spin text-blue-500" />
        }

        const result = results[sectionId]
        if (!result) {
            return <div className="w-4 h-4 border-2 border-gray-300 rounded"></div>
        }

        return result.success ? (
            <CheckCircle className="w-4 h-4 text-green-500" />
        ) : (
            <XCircle className="w-4 h-4 text-red-500" />
        )
    }

    const getStatusText = (sectionId: string) => {
        if (currentSection === sectionId) {
            return 'Generating...'
        }

        const result = results[sectionId]
        if (!result) {
            return 'Not generated'
        }

        return result.success ? 'Generated' : 'Failed'
    }

    if (!template) {
        return (
            <div className="card">
                <div className="text-center py-8 text-gray-500">
                    <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                    <p>No template available</p>
                    <p className="text-sm">Create a template first</p>
                </div>
            </div>
        )
    }

    return (
        <div className="space-y-6">
            {/* Generation Controls */}
            <div className="card">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold">Content Generation</h3>
                    <button
                        onClick={generateAllSections}
                        disabled={isGenerating || selectedDocs.length === 0}
                        className="btn btn-primary flex items-center space-x-2"
                    >
                        {isGenerating ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                            <Play className="w-4 h-4" />
                        )}
                        <span>Generate All Sections</span>
                    </button>
                </div>

                {isGenerating && (
                    <div className="mb-4">
                        <div className="flex justify-between text-sm text-gray-600 mb-2">
                            <span>Progress</span>
                            <span>{Math.round(progress)}%</span>
                        </div>
                        <div className="w-full bg-gray-200 rounded-full h-2">
                            <div
                                className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                                style={{ width: `${progress}%` }}
                            ></div>
                        </div>
                        {currentSection && (
                            <p className="text-sm text-gray-600 mt-2">
                                Generating: {template.sections.find(s => s.id === currentSection)?.title}
                            </p>
                        )}
                    </div>
                )}

                {selectedDocs.length === 0 && (
                    <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                        <p className="text-sm text-yellow-700">
                            Please select documents to generate content from
                        </p>
                    </div>
                )}
            </div>

            {/* Sections List */}
            <div className="card">
                <h3 className="text-lg font-semibold mb-4">Template Sections</h3>
                <div className="space-y-3">
                    {template.sections.map((section) => (
                        <div key={section.id} className="border border-gray-200 rounded-lg p-4">
                            <div className="flex items-center justify-between mb-3">
                                <div className="flex items-center space-x-3">
                                    {getStatusIcon(section.id)}
                                    <div>
                                        <h4 className="font-medium">{section.title}</h4>
                                        <p className="text-sm text-gray-600">
                                            {section.requirements.tone} • {section.requirements.length} • {section.requirements.focus}
                                        </p>
                                    </div>
                                </div>
                                <div className="flex items-center space-x-3">
                                    <span className="text-sm text-gray-500">
                                        {getStatusText(section.id)}
                                    </span>
                                    <button
                                        onClick={() => generateSingleSection(section)}
                                        disabled={currentSection === section.id || selectedDocs.length === 0}
                                        className="btn btn-sm btn-outline"
                                    >
                                        Generate
                                    </button>
                                </div>
                            </div>

                            {/* Generated Content */}
                            {results[section.id] && (
                                <div className="mt-3 pt-3 border-t border-gray-100">
                                    {results[section.id].success ? (
                                        <div>
                                            <div className="flex items-center space-x-2 text-sm text-gray-600 mb-2">
                                                <span>Generated content ({results[section.id].chunks_found} chunks used)</span>
                                                {results[section.id].citations.length > 0 && (
                                                    <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">
                                                        {results[section.id].citations.length} citations
                                                    </span>
                                                )}
                                            </div>
                                            <div className="bg-gray-50 p-3 rounded text-sm">
                                                <pre className="whitespace-pre-wrap font-sans">
                                                    {results[section.id].text}
                                                </pre>
                                            </div>
                                        </div>
                                    ) : (
                                        <div className="text-red-600 text-sm">
                                            Error: {results[section.id].error}
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            </div>
        </div>
    )
}

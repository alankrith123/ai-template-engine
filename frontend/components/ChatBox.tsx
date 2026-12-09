'use client'

import { useState, useRef, useEffect } from 'react'
import { Send, Loader2, User, Bot } from 'lucide-react'
import axios from 'axios'

interface Message {
  id: string
  type: 'user' | 'assistant'
  content: string
  timestamp: Date
}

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

interface ChatBoxProps {
  template: Template | null
  onTemplateUpdate?: (template: Template) => void
}

export default function ChatBox({ template, onTemplateUpdate }: ChatBoxProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const addMessage = (type: 'user' | 'assistant', content: string) => {
    const newMessage: Message = {
      id: Date.now().toString(),
      type,
      content,
      timestamp: new Date()
    }
    setMessages(prev => [...prev, newMessage])
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMessage = input.trim()
    setInput('')
    addMessage('user', userMessage)
    setIsLoading(true)

    try {
      if (!template) {
        // Create default template first
        const createResponse = await axios.post(
          'http://localhost:8000/api/template/create',
          { title: 'Business Document' },
          { timeout: 10000 }
        )

        if (createResponse.data.success) {
          const newTemplate = createResponse.data.template

          // Now edit the template with user instruction
          const editResponse = await axios.post(
            'http://localhost:8000/api/chat/template',
            {
              instruction: userMessage,
              template_json: newTemplate
            },
            { timeout: 120000 } // 2 minutes
          )

          if (editResponse.data.success) {
            const updatedTemplate = editResponse.data.template
            onTemplateUpdate?.(updatedTemplate)
            addMessage(
              'assistant',
              `Created and updated template based on your request: "${userMessage}"`
            )
          } else {
            addMessage(
              'assistant',
              `Error updating template: ${editResponse.data.error || 'Unknown error'}`
            )
          }
        } else {
          addMessage('assistant', 'Error creating default template.')
        }
      } else {
        // Edit existing template
        const response = await axios.post(
          'http://localhost:8000/api/chat/template',
          {
            instruction: userMessage,
            template_json: template
          },
          { timeout: 120000 }
        )

        if (response.data.success) {
          const updatedTemplate = response.data.template
          onTemplateUpdate?.(updatedTemplate)
          addMessage(
            'assistant',
            `Updated template based on your request: "${userMessage}"`
          )
        } else {
          addMessage(
            'assistant',
            `Error: ${response.data.error || 'Failed to update template'}`
          )
        }
      }
    } catch (error) {
      console.error('Chat error:', error)
      addMessage('assistant', 'Sorry, I encountered an error. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const formatTimestamp = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  const getSuggestions = () => {
    if (!template) {
      return [
        'Create a business report template',
        'Add Executive Summary and Market Analysis sections',
        'Make it formal tone with long sections'
      ]
    } else {
      return [
        'Add a new section for Financial Overview',
        'Change the tone to casual for all sections',
        'Make Market Analysis section longer with 300 words',
        'Add PPTX to output formats'
      ]
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-8">
            <Bot className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Template Assistant
            </h3>
            <p className="text-gray-600 mb-6">
              Tell me how you want to modify your document template
            </p>

            <div className="space-y-2">
              <p className="text-sm font-medium text-gray-700">
                Try these suggestions:
              </p>
              {getSuggestions().map((suggestion, index) => (
                <button
                  key={index}
                  onClick={() => setInput(suggestion)}
                  className="block w-full text-left p-3 bg-gray-50 hover:bg-gray-100 rounded-lg text-sm transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${
              message.type === 'user' ? 'justify-end' : 'justify-start'
            }`}
          >
            <div
              className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                message.type === 'user'
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 text-gray-900'
              }`}
            >
              <div className="flex items-start space-x-2">
                {message.type === 'assistant' && (
                  <Bot className="w-4 h-4 mt-0.5 flex-shrink-0" />
                )}
                {message.type === 'user' && (
                  <User className="w-4 h-4 mt-0.5 flex-shrink-0" />
                )}
                <div className="flex-1">
                  <p className="text-sm">{message.content}</p>
                  <p
                    className={`text-xs mt-1 ${
                      message.type === 'user' ? 'text-blue-100' : 'text-gray-500'
                    }`}
                  >
                    {formatTimestamp(message.timestamp)}
                  </p>
                </div>
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-200 text-gray-900 max-w-xs lg:max-w-md px-4 py-2 rounded-lg">
              <div className="flex items-center space-x-2">
                <Bot className="w-4 h-4" />
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="text-sm">Thinking...</span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-200 p-4">
        <form onSubmit={handleSubmit} className="flex space-x-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type your template instruction..."
            className="input flex-1"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="btn btn-primary px-3"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </form>
      </div>
    </div>
  )
}

import './globals.css'
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'AI Template Engine',
  description: 'AI-powered document generation with citations',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="bg-gray-50 min-h-screen">
        <div className="min-h-screen flex flex-col">
          <header className="bg-white shadow-sm border-b border-gray-200">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex justify-between items-center h-16">
                <div className="flex items-center">
                  <h1 className="text-xl font-bold text-gray-900">
                    AI Template Engine
                  </h1>
                </div>
                <nav className="flex space-x-8">
                  <a href="/" className="text-gray-600 hover:text-gray-900">
                    Home
                  </a>
                  <a href="/upload" className="text-gray-600 hover:text-gray-900">
                    Upload
                  </a>
                  <a href="/chat" className="text-gray-600 hover:text-gray-900">
                    Chat
                  </a>
                  <a href="/preview" className="text-gray-600 hover:text-gray-900">
                    Preview
                  </a>
                </nav>
              </div>
            </div>
          </header>
          
          <main className="flex-1">
            {children}
          </main>
          
          <footer className="bg-white border-t border-gray-200">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="py-4 text-center text-sm text-gray-500">
                AI Template Engine - Powered by FastAPI & Next.js
              </div>
            </div>
          </footer>
        </div>
      </body>
    </html>
  )
}

# AI Template Engine

A comprehensive AI-powered document generation system with automatic citations, built with FastAPI backend and Next.js frontend.

## 🚀 Features

- **Multi-format Document Ingestion**: PDF, PPTX, Excel, Images, Audio, Video
- **AI-Powered Template Editing**: Natural language template modification
- **Intelligent Content Generation**: Citation-first content creation with Mistral LLM
- **Automatic Citations**: Every claim backed by source references
- **Professional Export**: DOCX and PPTX output with references section
- **Real-time Preview**: Live content preview with clickable citations

## 🏗️ Architecture

### Backend (FastAPI)

- **Ingestion Service**: Multi-format document processing
- **Retrieval Service**: FAISS-based semantic search with embeddings
- **Writer Service**: Mistral LLM integration for content generation
- **Template Editor**: AI-powered template modification
- **Export System**: Professional DOCX/PPTX generation

### Frontend (Next.js)

- **Upload Interface**: Drag-and-drop file upload
- **Chat Interface**: Natural language template editing
- **Preview System**: Real-time content preview
- **Export Controls**: One-click document generation

## 📋 Prerequisites

### System Requirements

- Python 3.8+
- Node.js 16+
- Ollama with Mistral model

### Install Ollama and Mistral

```bash
# Install Ollama (visit https://ollama.ai for platform-specific instructions)
# Then pull Mistral model
ollama pull mistral
```

## 🛠️ Installation

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the backend server
# Windows:
run.bat
# macOS/Linux:
./run.sh
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## 🎯 Quick Start

1. **Start Services**:

   - Ensure Ollama is running: `ollama serve`
   - Start backend: `cd backend && run.bat` (Windows) or `./run.sh` (Unix)
   - Start frontend: `cd frontend && npm run dev`

2. **Upload Documents**:

   - Visit http://localhost:3000/upload
   - Drag and drop your files (PDF, PPTX, Excel, etc.)
   - Wait for processing and indexing

3. **Create Template**:

   - Go to http://localhost:3000/chat
   - Use natural language: "Create a business report with Executive Summary and Market Analysis"
   - Refine with: "Make Market Analysis longer and more analytical"

4. **Generate Content**:

   - Visit http://localhost:3000/preview
   - Click "Generate All" to create content for all sections
   - Review generated content with automatic citations

5. **Export Documents**:
   - Use "Export DOCX" or "Export PPTX" buttons
   - Download professional documents with references section

## 🎭 Demo Flow

The perfect hackathon demo:

1. **Upload**: PDF + PPTX + Excel files → "Uploaded 3 files, 45 chunks indexed"
2. **Chat**: "Add Executive Summary. Tone formal. Output DOCX + PPTX." → Template updated
3. **Preview**: Shows executive summary with footnotes [^1], [^2], [^3]
4. **Iterate**: "Change Market Overview → Customer Segments, 150 words" → Only that section regenerates
5. **Export**: Download structured DOCX report + PPTX slides with references

## 📁 Project Structure

```
ai-template-engine/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── main.py          # FastAPI entrypoint
│   │   ├── routers/         # API endpoints
│   │   │   ├── upload.py    # File upload & indexing
│   │   │   ├── template.py  # Template editing
│   │   │   ├── generate.py  # Content generation
│   │   │   └── export.py    # Document export
│   │   ├── services/        # Core business logic
│   │   │   ├── ingestion.py # Document processing
│   │   │   ├── retrieval.py # FAISS semantic search
│   │   │   ├── writer.py    # LLM content generation
│   │   │   └── template_editor.py # Template modification
│   │   └── utils/           # Utility functions
│   │       ├── citations.py # Citation management
│   │       ├── docx_exporter.py # Word export
│   │       └── pptx_exporter.py # PowerPoint export
│   └── requirements.txt
│
├── frontend/                # Next.js application
│   ├── app/                 # App router pages
│   │   ├── page.tsx         # Home page
│   │   ├── upload/          # Upload interface
│   │   ├── chat/            # Template editor
│   │   └── preview/         # Content preview
│   ├── components/          # React components
│   │   ├── FileUploader.tsx
│   │   ├── ChatBox.tsx
│   │   └── Preview.tsx
│   └── package.json
│
└── README.md
```

## 🔧 API Endpoints

### Upload

- `POST /api/upload` - Upload and process files
- `GET /api/upload/stats` - Get index statistics
- `DELETE /api/upload/{file_id}` - Remove document

### Template

- `POST /api/chat/template` - Edit template with natural language
- `POST /api/template/create` - Create default template
- `GET /api/template/example` - Get example template

### Generation

- `POST /api/generate/section/{id}` - Generate section content
- `POST /api/generate/batch` - Generate multiple sections
- `GET /api/generate/references` - Get references section

### Export

- `POST /api/export/docx` - Export to Word document
- `POST /api/export/pptx` - Export to PowerPoint
- `POST /api/export/both` - Export to both formats

## 🎨 Frontend Features

- **Responsive Design**: Works on desktop and mobile
- **Real-time Updates**: Live template preview
- **File Upload**: Drag-and-drop with progress tracking
- **Chat Interface**: Natural language template editing
- **Citation Preview**: Clickable footnotes
- **Export Controls**: One-click document generation

## ⚠️ Troubleshooting

### Common Issues

1. **Ollama Connection Error**:

   - Ensure Ollama is running: `ollama serve`
   - Check if Mistral is installed: `ollama list`
   - Install if missing: `ollama pull mistral`

2. **Import Errors in Backend**:

   - Activate virtual environment
   - Reinstall dependencies: `pip install -r requirements.txt`

3. **Frontend Build Errors**:

   - Clear node modules: `rm -rf node_modules && npm install`
   - Check Node.js version: `node --version` (should be 16+)

4. **File Processing Issues**:
   - Check file formats are supported
   - Verify storage directory permissions
   - Review backend logs for specific errors

### Performance Tips

- **Large Files**: Split large documents for better processing
- **Memory Usage**: Adjust FAISS index parameters for large datasets
- **Generation Speed**: Use shorter prompts and smaller chunk counts for faster generation

## 🔮 Future Enhancements

- [ ] Support for more file formats (Word, CSV, JSON)
- [ ] Advanced citation styles (APA, MLA, Chicago)
- [ ] Collaborative editing with real-time sync
- [ ] Custom LLM model integration
- [ ] Advanced template templates library
- [ ] Data visualization generation
- [ ] Multi-language support

## 📄 License

MIT License - see LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Submit pull request

## 📞 Support

For issues and questions:

- Check the troubleshooting section
- Review API documentation
- Open an issue on GitHub

---

**Built for hackathons, designed for production. 🚀**

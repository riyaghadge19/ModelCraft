# ModelCraft

### AI-Powered Intelligent Chatbot and Multimodal Workspace

ModelCraft is an AI-powered conversational application that enables users to interact with an intelligent chatbot through text and multiple file formats. It combines conversational AI, multimodal content understanding, document extraction and persistent conversation management in one workspace.

## Features

- AI-powered conversational interface
- Context-aware conversations
- Image understanding
- Video understanding using extracted video frames
- DOCX document content extraction
- Text-based PDF extraction and analysis
- Persistent conversation management
- Token-aware context management
- PostgreSQL database integration

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI Integration | Groq API |
| Language Model | GPT-OSS-20B |
| Vision Model | Qwen |
| Image Processing | Pillow |
| Video Processing | FFmpeg |
| PDF Processing | PyPDF |
| Document Processing | python-docx |

## Multimodal File Support

| File Type | Supported Formats | Processing |
|---|---|---|
| Images | JPG, JPEG, PNG, WEBP | Visual understanding |
| Videos | MP4, MOV | Frame extraction and visual analysis |
| Documents | DOCX | Text extraction |
| Documents | Text-based PDF | Text extraction and analysis |

**Current limitations:** Scanned image-only PDFs and video audio transcription are not supported.

## System Architecture

```text
                 USER
                   |
                   v
           FRONTEND INTERFACE
             HTML / CSS / JS
                   |
                   v
             FASTAPI BACKEND
                   |
          +--------+--------+
          |        |        |
          v        v        v
       CHAT     UPLOAD   CONVERSATION
      ROUTER    ROUTER     ROUTER
          |        |
          v        v
       AI SERVICES
          |
     +----+------+
     |           |
     v           v
  GROQ LLM    VISION MODEL
     |           |
     +-----+-----+
           |
           v
       RESPONSE
           |
           v
        FRONTEND

    POSTGRESQL DATABASE
    Persistent Application Data
```

## Project Structure

```text
ModelCraft/
|
|-- backend/
|   |-- app/
|   |   |-- routers/
|   |   |-- services/
|   |   |-- config.py
|   |   |-- database.py
|   |   |-- models.py
|   |   |-- schemas.py
|   |
|   |-- database/
|   |-- main.py
|   |-- requirements.txt
|
|-- frontend/
|   |-- index.html
|   |-- script.js
|   |-- style.css
|
|-- .gitignore
|-- README.md
```

## Local Installation

### 1. Clone the repository

```bash
git clone https://github.com/riyaghadge19/ModelCraft.git
cd ModelCraft
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r backend/requirements.txt
```

### 4. Configure environment variables

Create `backend/.env` and configure:

```env
DATABASE_URL=your_postgresql_connection_string
GROQ_API_KEY=your_groq_api_key
```

Never publish actual credentials or API keys.

### 5. Start the backend

```powershell
cd backend
uvicorn main:app --reload --port 8001
```

### 6. Start the frontend

Open another terminal:

```powershell
cd frontend
py -m http.server 5500
```

Open the application at:

`http://127.0.0.1:5500`

## Project Status

Active Development

## Author

**Riya Ghadge**

B.Tech Artificial Intelligence and Data Science
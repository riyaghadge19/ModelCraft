\# ModelCraft



\### AI-Powered Intelligent Chatbot and Multimodal Workspace



ModelCraft is an AI-powered chatbot application designed to interact with users through text and uploaded files, combining conversational AI with multimodal content understanding.



\## Features



\- AI-powered conversational interface

\- Context-aware conversations

\- Image understanding

\- Video understanding through extracted video frames

\- Word document content extraction

\- Text-based PDF extraction and analysis

\- Conversation management

\- Token-aware conversation context

\- Persistent conversation data using PostgreSQL



\## Technology Stack



| Component | Technology |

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

| DOCX Processing | python-docx |



\## Supported File Formats



\*\*Images\*\*

\- JPG

\- JPEG

\- PNG

\- WEBP



\*\*Videos\*\*

\- MP4

\- MOV



\*\*Documents\*\*

\- DOCX

\- Text-based PDF



Video understanding uses extracted video frames. Audio transcription and scanned image-only PDF processing are not currently supported.



\## How ModelCraft Works



1\. Users interact with the chatbot through the web interface.

2\. The FastAPI backend processes incoming messages and uploaded files.

3\. The application identifies the content type and extracts relevant information.

4\. Appropriate AI models process the input.

5\. The generated response is returned to the frontend.

6\. PostgreSQL stores persistent application data.



\## Project Structure



```text

ModelCraft/

│

├── backend/

│   ├── app/

│   │   ├── routers/

│   │   ├── services/

│   │   ├── config.py

│   │   ├── database.py

│   │   ├── models.py

│   │   └── schemas.py

│   │

│   ├── database/

│   ├── main.py

│   └── requirements.txt

│

├── frontend/

│   ├── index.html

│   ├── script.js

│   └── style.css

│

├── .gitignore

└── README.md

```



\## Local Setup



\### 1. Clone the Repository



```bash

git clone https://github.com/riyaghadge19/ModelCraft.git

cd ModelCraft

```



\### 2. Create a Virtual Environment



```bash

python -m venv .venv

```



\### 3. Activate the Environment



Windows PowerShell:



```powershell

.venv\\Scripts\\Activate.ps1

```



\### 4. Install Dependencies



```powershell

pip install -r backend/requirements.txt

```



\### 5. Configure Environment Variables



Create `backend/.env` and configure:



```env

DATABASE\_URL=your\_postgresql\_connection\_string

GROQ\_API\_KEY=your\_groq\_api\_key

```



Never publish actual API keys or database credentials.



\### 6. Start the Backend



```powershell

cd backend

uvicorn main:app --reload --port 8001

```



\### 7. Start the Frontend



Open another terminal:



```powershell

cd frontend

py -m http.server 5500

```



Open the application:



```text

http://127.0.0.1:5500

```



\## Security



\- API keys and database credentials must remain private.

\- Environment files are excluded from version control.

\- Local virtual environments and backup files are excluded from the repository.



\## Project Status



Active Development.



\## Author



\*\*Riya Ghadge\*\*



B.Tech Artificial Intelligence and Data Science


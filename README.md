\# BrandCraft AI – AI-Powered Branding Automation Platform



\## About the Project



BrandCraft AI is a generative AI-powered branding automation platform designed to help businesses create, manage, and improve their brand identity using artificial intelligence.



The platform provides AI-powered tools for brand identity creation, content generation, visual asset generation, marketing campaigns, competitor analysis, customer sentiment analysis, and brand growth recommendations.



\## Features



\- \*\*AI Brand Identity Generator:\*\* Generate brand names, slogans, taglines, mission, and vision statements.

\- \*\*AI Content Studio:\*\* Create social media captions, hashtags, product descriptions, and advertising copy.

\- \*\*Visual Asset Generator:\*\* Generate logos, promotional posters, and social media designs.

\- \*\*Campaign Generator:\*\* Create marketing campaign content.

\- \*\*Moodboard Generator:\*\* Organize brand inspiration and visual concepts.

\- \*\*Packaging Designer:\*\* Generate packaging design concepts.

\- \*\*Website Content Generator:\*\* Create brand website content.

\- \*\*Competitor Analysis:\*\* Analyze competitors and evaluate brand positioning.

\- \*\*Sentiment Analysis:\*\* Analyze customer feedback and identify positive, negative, and neutral opinions.

\- \*\*Growth Advisor:\*\* Generate AI-powered brand improvement recommendations.

\- \*\*RAG Knowledge Base:\*\* Upload brand documents and ask questions based on their content.



\## Technology Stack



\### Frontend

\- React.js

\- Vite

\- HTML

\- CSS

\- JavaScript



\### Backend

\- Python

\- FastAPI



\### Database

\- SQLite



\### AI and Machine Learning

\- Groq API

\- Qwen language model

\- Stability AI

\- Hugging Face Embeddings

\- ChromaDB

\- Retrieval-Augmented Generation (RAG)



\## Project Structure



```text

BrandCraft AI/

│

├── frontend/

│   ├── src/

│   ├── public/

│   └── package.json

│

├── backend/

│   ├── app/

│   ├── requirements.txt

│   └── ...

│

└── README.md

```



\## Installation and Setup



\### 1. Clone the Repository



```bash

git clone https://github.com/bondhalaanitha/BrandCraft-AI.git

cd BrandCraft-AI

```



\### 2. Backend Setup



```bash

cd backend

python -m venv venv

```



Activate the virtual environment on Windows:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



Install dependencies:



```bash

pip install -r requirements.txt

```



Create a `.env` file in the backend folder and configure the required API keys and environment variables.



Do not upload your API keys or `.env` file to GitHub.



Start the backend:



```bash

uvicorn app.main:app --reload --port 8000

```



Backend API documentation:



http://localhost:8000/docs



\### 3. Frontend Setup



Open another terminal:



```bash

cd frontend

npm install

npm run dev

```



Open the local frontend URL displayed in the terminal.



\## Environment Variables



Configure the environment variables required by your project, such as:



\- GROQ\_API\_KEY

\- STABILITY\_API\_KEY

\- JWT\_SECRET\_KEY

\- DATABASE\_URL

\- FRONTEND\_URL



Use the actual variable names expected by your application. Keep secret values private.



\## Project Status



BrandCraft AI is under development. Features and integrations are being improved and tested.



\## Future Enhancements



\- Social media platform integrations

\- Advanced AI-generated brand visuals

\- Improved competitor research

\- Cloud deployment

\- Enhanced brand analytics



\## Author



Developed as an AI-powered branding automation project.



\## Repository



https://github.com/bondhalaanitha/BrandCraft-AI




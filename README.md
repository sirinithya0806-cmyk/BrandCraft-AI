# 🚀 BrandCraft AI
### ✨ AI-Powered Branding Automation Platform

**Build your brand. Create your identity. Grow with AI.**

BrandCraft AI is a Generative AI-powered branding automation platform that helps businesses create, manage, and strengthen their brand identity using artificial intelligence.

From generating brand names and marketing content to designing visual assets and analyzing customer sentiment, BrandCraft AI brings essential branding tools together in one platform.

---

## 🌟 Key Features

### 🎨 1. AI Brand Identity Generator
- Generate creative brand names.
- Create slogans and taglines.
- Generate brand mission and vision statements.
- Develop brand identity concepts.

### ✍️ 2. AI Content Studio
- Generate Instagram captions and social media content.
- Create product descriptions.
- Suggest relevant hashtags.
- Generate promotional and advertising copy.

### 🖼️ 3. AI Visual Asset Generator
- Generate logo concepts.
- Create promotional posters.
- Design social media creatives.
- Generate brand-focused visual assets.

### 📢 4. Campaign Generator
- Create marketing campaign ideas.
- Generate promotional content.
- Develop campaign strategies.

### 🧩 5. Moodboard Generator
- Organize visual inspiration.
- Create brand moodboards.
- Explore brand colors and creative directions.

### 📦 6. Packaging Designer
- Generate packaging concepts.
- Explore creative packaging styles.
- Maintain brand consistency in packaging.

### 🌐 7. Website Content Generator
- Generate website content.
- Create brand-focused website sections.
- Develop professional website copy.

### 🔍 8. Competitor Analysis
- Analyze competing brands.
- Identify competitor strengths and weaknesses.
- Explore brand positioning and opportunities.

### 💬 9. Customer Sentiment Analyzer
- Analyze customer feedback.
- Classify feedback as positive, negative, or neutral.
- Identify customer opinions and common themes.

### 📈 10. AI Growth Advisor
- Generate brand improvement recommendations.
- Identify growth opportunities.
- Suggest marketing and branding strategies.

### 📚 11. RAG Knowledge Base
- Upload brand guidelines and documents.
- Extract and index document content.
- Ask questions about uploaded brand information.
- Generate context-aware answers using Retrieval-Augmented Generation (RAG).

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| 🎨 Frontend | React.js, Vite, HTML, CSS, JavaScript |
| ⚙️ Backend | Python, FastAPI |
| 🗄️ Database | SQLite |
| 🤖 Language Model | Groq API, Qwen |
| 🖼️ Image Generation | Stability AI |
| 🧠 Embeddings | Hugging Face |
| 📚 Vector Database | ChromaDB |
| 🔎 AI Architecture | Retrieval-Augmented Generation (RAG) |
| 🔧 Development Tools | VS Code / Antigravity, Git, GitHub |

---

## 🏗️ Project Architecture

```text
BrandCraft-AI/
│
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
│
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── ...
│
└── README.md
```

---

## ⚙️ Installation and Setup

Follow these steps to run BrandCraft AI locally.

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/bondhalaanitha/BrandCraft-AI.git
cd BrandCraft-AI
```

### 2️⃣ Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the backend directory and add the environment variables required by your application.

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend API documentation:

🔗 http://localhost:8000/docs

### 3️⃣ Frontend Setup

Open a new terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install the frontend dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local URL displayed in your terminal to access the application.

---

## 🔐 Environment Configuration

BrandCraft AI uses API credentials and configuration values for its AI services and backend.

Examples of required configuration categories:

- `GROQ_API_KEY` – Language model API access.
- `STABILITY_API_KEY` – AI image generation.
- `JWT_SECRET_KEY` – Authentication security.
- `DATABASE_URL` – Database connection.
- `FRONTEND_URL` – Frontend origin for backend configuration.

⚠️ **Security Note:** Add your actual credentials to your local `.env` file. Never publish API keys, passwords, or secret tokens on GitHub.

---

## 🔄 How BrandCraft AI Works

1. 👤 The user accesses the BrandCraft AI platform.
2. 🏷️ The user creates or selects a brand project.
3. ✨ The user chooses an AI-powered branding tool.
4. 🤖 The backend processes the request using the relevant AI services.
5. 📊 Generated content and branding results are presented to the user.
6. 💾 Brand information and supported generated results are saved in the database.
7. 📚 The RAG Knowledge Base retrieves relevant document information to provide context-aware responses.

---

## 🎯 Project Objectives

- Simplify the branding process for businesses and startups.
- Reduce the time required for creating brand identities.
- Generate creative marketing content using AI.
- Improve brand consistency across marketing materials.
- Help businesses understand customer feedback.
- Support data-driven branding and growth decisions.

---

## 🚧 Project Status

**Status:** Under Development

BrandCraft AI is actively being developed. Features, integrations, and deployment configurations are being tested and improved.

---

## 🔮 Future Enhancements

- 📱 Advanced social media integrations.
- ☁️ Cloud-based deployment.
- 📊 Enhanced brand performance analytics.
- 🎯 More advanced competitor intelligence.
- 🤝 Additional AI-powered marketing automation.

---

## 👩‍💻 Author

**Developed as a Generative AI Project**

### 🔗 GitHub Repository

[BrandCraft AI – GitHub](https://github.com/bondhalaanitha/BrandCraft-AI)

---

<p align="center">
  💡 <b>BrandCraft AI — Turning Ideas into Powerful Brands with AI.</b>
</p>

# DocStrange Extractor 🚀

![Status](https://img.shields.io/badge/Status-Em_Desenvolvimento-yellow)
![License](https://img.shields.io/badge/License-MIT-blue)
![Stack](https://img.shields.io/badge/Stack-FastAPI%20%7C%20Next.js%20%7C%20Docker-green)

> **DocStrange** é uma plataforma inteligente e moderna para extração de dados complexos de documentos (PDFs, Imagens, Tabelas). Focada em privacidade, performance (GPU ready) e experiência de usuário premium com design Glassmorphism.

---

## ✨ Funcionalidades

- 📄 **Extração Universal**: Processa PDFs, Imagens e Arquivos Office.
- 🧊 **Tabelas Complexas**: Identifica e converte tabelas para CSV/JSON mantendo a estrutura.
- 🧠 **RAG (Chat com Documento)**: Converse com seus documentos usando IA.
- 🎨 **Interface Glassmorphism**: UI moderna, fluida e responsiva (Dark Mode nativo).
- 🔒 **Modo Local (GPU)**: Opção para rodar modelos de extração 100% offline.
- 🐳 **Docker Ready**: Deploy simplificado com containers otimizados.

---

## 🛠️ Tecnologias

- **Backend**: Python 3.10+, FastAPI, PyTesseract, PDFPlumber, LangChain.
- **Frontend**: Next.js 14, TailwindCSS v4, Framer Motion, Lucide React.
- **IA/Dados**: ChromaDB (Vector Store), Ollama (Opcional), OpenAI (Opcional).
- **Infra**: Docker, Docker Compose, NVIDIA Container Toolkit.

---

## 🚀 Como Executar

### Pré-requisitos
- [Python 3.10+](https://www.python.org/)
- [Node.js 18+](https://nodejs.org/)
- [Docker Desktop](https://www.docker.com/) (Opcional, recomendado)

### 1️⃣ Clone o Repositório
```bash
git clone https://github.com/wellingtonevesilva/docstrange.git
cd docstrange
```

### 2️⃣ Rodando com Docker (Recomendado)
A maneira mais fácil de subir toda a stack (Backend + Frontend + Banco Vetorial):

```bash
docker-compose up -d --build
```
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs

---

### 3️⃣ Rodando Manualmente (Desenvolvimento)

#### Backend
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt

# Iniciar Servidor (Habilitar reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
*Dependência Externa: É necessário ter o Tesseract OCR e Poppler instalados no sistema para processamento local.*

#### Frontend
```bash
cd frontend
npm install

# Iniciar Servidor de Desenvolvimento
npm run dev
```
Acesse http://localhost:3000.

---

## 📂 Estrutura do Projeto

```
docstrange/
├── backend/            # API Python (FastAPI)
│   ├── main.py         # Entrypoint
│   ├── services/       # Lógica de Extração e RAG
│   └── tests/          # Testes Unitários
├── frontend/           # Aplicação Next.js
│   ├── app/            # Páginas e Layouts
│   ├── components/     # UI Components (Glassmorphism)
│   └── services/       # Integração com API
├── infra/              # Configurações de Deploy (se houver)
└── docker-compose.yml  # Orquestração de Containers
```

## 🤝 Contribuindo

Projeto em desenvolvimento ativo! Sinta-se à vontade para abrir Issues ou Pull Requests.

1. Fork o projeto
2. Crie sua Feature Branch (`git checkout -b feature/MinhaFeature`)
3. Commit suas mudanças (`git commit -m 'Add some feature'`)
4. Push para a Branch (`git push origin feature/MinhaFeature`)
5. Abra um Pull Request

---

**Desenvolvido com 💜 por Wellington Neves**

# 📋 Live Policy & Compliance Change Impact Agent

> **Real-time monitoring and intelligent analysis of policy document changes with automated compliance impact assessment**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)](https://www.docker.com/)

## 🎯 Problem Statement

Policy and regulatory documents change frequently, but organizations struggle to understand the impact immediately. Manual review is slow, error-prone, and often misses critical connections between related policies.

## 💡 Solution

An intelligent **real-time RAG system** that:
- 🔄 Monitors Google Drive for policy document changes
- 🤖 Uses **LangGraph** for multi-step agentic reasoning
- 📊 Leverages **Pathway** for real-time data streaming
- 🧠 Performs semantic analysis with **RAG** (Retrieval-Augmented Generation)
- ⚠️ Automatically identifies compliance impacts and risks
- 📧 Notifies relevant stakeholders via email/Slack
- 📈 Provides interactive dashboard for monitoring

## 🏗️ Architecture

```
Google Drive → Pathway Pipeline → LangGraph Agent → RAG Engine
                     ↓                    ↓              ↓
                  MySQL DB ← Compliance Analysis → Vector Store (ChromaDB)
                     ↓                    ↓              ↓
              Streamlit UI ← Notifications ← Impact Assessment
```

## ✨ Key Features

### 1. **Real-Time Document Monitoring**
- Continuous polling of Google Drive folder
- Automatic detection of new, modified, and deleted documents
- Content hashing for change detection
- Version control and history tracking

### 2. **Intelligent Change Analysis**
- Character-level and line-level diff computation
- Critical keyword detection
- Change summarization and categorization
- Historical version comparison

### 3. **Agentic Compliance Reasoning** (LangGraph)
Multi-step reasoning workflow:
- **Step 1:** Change classification (type and scope)
- **Step 2:** Regulatory impact assessment
- **Step 3:** Risk evaluation
- **Step 4:** Stakeholder identification
- **Step 5:** Synthesis into actionable insights

### 4. **Contextual RAG**
- Semantic similarity search across all documents
- Document chunking with overlap
- OpenAI embeddings (text-embedding-3-small)
- ChromaDB for vector storage
- Context-aware analysis using related documents

### 5. **Automated Notifications**
- Email notifications with rich HTML formatting
- Slack webhook integration
- Severity-based recipient filtering
- Notification tracking and audit trail

### 6. **Interactive Dashboard**
- Real-time metrics and statistics
- Document management interface
- Change history visualization
- Compliance impact tracking
- Semantic search functionality

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Google Cloud service account with Drive API access
- OpenAI API key
- SMTP credentials (Gmail recommended)

### Installation

1. **Clone the repository**
```bash
git clone 
cd compliance-impact-agent
```

2. **Set up Google Drive API**
   - Create a Google Cloud project
   - Enable Google Drive API
   - Create service account and download JSON key
   - Save as `google_credentials.json` in project root
   - Share your Google Drive folder with the service account email

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your credentials
```

Required variables:
```env
OPENAI_API_KEY=sk-proj-your-key-here
GOOGLE_DRIVE_FOLDER_ID=your-folder-id
MYSQL_ROOT_PASSWORD=secure_password
MYSQL_DATABASE=compliance_db
MYSQL_USER=compliance_user
MYSQL_PASSWORD=secure_password
NOTIFICATION_EMAIL=your-email@company.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

4. **Launch with Docker Compose**
```bash
docker-compose up -d
```

5. **Access the dashboard**
```
http://localhost:8501
```

## 📁 Project Structure

```
compliance-impact-agent/
├── docker-compose.yml          # Container orchestration
├── .env                        # Environment configuration
├── requirements.txt            # Python dependencies
│
├── src/
│   ├── pipeline.py            # Main Pathway pipeline
│   ├── agent.py               # LangGraph agent logic
│   ├── rag_engine.py          # RAG & vector search
│   ├── change_detector.py     # Document diff analysis
│   ├── notification_service.py # Email/Slack notifications
│   └── database.py            # MySQL operations
│
├── ui/
│   └── streamlit_app.py       # Interactive dashboard
│
├── config/
│   ├── settings.py            # Configuration management
│   └── prompts.py             # LLM prompts
│
├── scripts/
│   └── init_db.sql            # Database schema
│
└── data/
    ├── gdrive_cache/          # Local file cache
    └── vector_store/          # ChromaDB persistence
```

## 🔧 Configuration

### Customizing Prompts
Edit `config/prompts.py` to customize the LLM prompts for your organization's specific compliance needs.

### Adding Compliance Rules
Insert custom rules into MySQL:
```sql
INSERT INTO compliance_rules (rule_name, rule_description, rule_pattern, severity)
VALUES ('Custom Rule', 'Description', 'keyword1|keyword2', 'high');
```

### Email Templates
Modify `src/notification_service.py` to customize email templates and formatting.

## 📊 Usage

### Monitoring Documents
1. Add policy documents to your configured Google Drive folder
2. Pipeline automatically detects and processes new files
3. View documents in the "Documents" tab

### Viewing Changes
1. Navigate to "Changes" tab
2. Filter by date range and change type
3. View detailed diffs and summaries

### Analyzing Impacts
1. Check "Impacts" tab for compliance analysis
2. Filter by impact level (critical, high, medium, low)
3. Review recommended actions
4. Track notification status

### Semantic Search
1. Use "Search" tab for semantic queries
2. Find related content across all documents
3. Leverage RAG for context-aware results

## 🔍 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `http://localhost:8501` | Streamlit UI |
| `http://localhost:3306` | MySQL Database |
| `http://localhost:8000` | Pipeline API (if exposed) |

## 🛠️ Development

### Running Locally (Without Docker)
```bash
# Install dependencies
pip install -r requirements.txt

# Run pipeline
python -m src.pipeline

# Run Streamlit (separate terminal)
streamlit run ui/streamlit_app.py
```

### Running Tests
```bash
pytest tests/
```

## 📈 Monitoring & Logs

View service logs:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f pipeline
docker-compose logs -f streamlit
```

Check MySQL:
```bash
docker-compose exec mysql mysql -u root -p
USE compliance_db;
SELECT COUNT(*) FROM documents;
```

## 🎓 Hackathon Enhancement Ideas

1. **Advanced Features**
   - Multi-language support
   - OCR for scanned documents
   - PDF form field extraction
   - Automated compliance report generation

2. **Integration Extensions**
   - Microsoft Teams notifications
   - Jira ticket creation
   - Confluence wiki updates
   - ServiceNow integration

3. **AI Enhancements**
   - Fine-tuned domain-specific models
   - Custom entity extraction
   - Predictive compliance risk scoring
   - Automated policy drafting suggestions

4. **UI Improvements**
   - Real-time WebSocket updates
   - Advanced data visualizations
   - Document preview with highlighting
   - Collaborative review workflows

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 🆘 Troubleshooting

### Pipeline not detecting files
- Verify Google Drive permissions
- Check service account email has access to folder
- Confirm folder ID is correct in `.env`

### Database connection errors
- Verify MySQL credentials
- Ensure MySQL container is healthy: `docker-compose ps`
- Check network connectivity between containers

### OpenAI API errors
- Verify API key is valid
- Check account quota and billing
- Review rate limits

### Streamlit UI not loading
- Ensure port 8501 is available
- Check logs: `docker-compose logs streamlit`
- Verify all environment variables are set

## 📞 Support

For questions or issues:
- Open an issue on GitHub
- Check documentation in `docs/` folder
- Review logs for error messages

## 🎉 Acknowledgments

Built with:
- [Pathway](https://pathway.com/) - Real-time data processing
- [LangGraph](https://github.com/langchain-ai/langgraph) - Agentic workflows
- [LangChain](https://www.langchain.com/) - LLM framework
- [ChromaDB](https://www.trychroma.com/) - Vector database
- [Streamlit](https://streamlit.io/) - Dashboard framework
- [OpenAI](https://openai.com/) - LLM & embeddings

---

**Built for hackathon excellence** 🏆 | **Production-ready architecture** 🚀 | **Fully documented** 📚
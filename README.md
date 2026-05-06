# AI Invoice Auditor

Agentic invoice auditing system for multilingual invoice extraction, translation, ERP validation, reporting, and RAG-based invoice search.

**Capstone Group 11**

## Overview

AI Invoice Auditor processes vendor invoices from PDFs, DOCX files, and scanned images. The workflow extracts invoice content, translates non-English text, validates the result against mock ERP records, generates audit reports, indexes the invoice/report data, and exposes a Streamlit dashboard for human review.

The system uses a dual-agent setup:

- LangGraph/core agents handle orchestration, monitoring, validation, and RAG.
- Google ADK agents handle extraction, translation, and reporting through A2A/MCP registration.

## Features

- PDF, DOCX, and image invoice ingestion
- OCR support through Tesseract
- Multilingual translation
- Data completeness and business validation
- Mock ERP validation for vendors, purchase orders, and SKUs
- JSON/HTML report generation
- FAISS-backed RAG query interface
- Streamlit dashboard for processing, review, feedback, and analytics
- Audit logging and human feedback persistence

## Project Structure

```text
AI Invoice Auditor (FA4)/
├── agents/
│   ├── adk_agents/
│   │   ├── base_agent.py
│   │   ├── extractor_agent.py
│   │   ├── translation_agent.py
│   │   └── reporting_agent.py
│   ├── langgraph_agents/
│   │   ├── monitor_agent.py
│   │   └── validation_agent.py
│   └── rag_agents/
│       ├── indexing_agent.py
│       ├── retrieval_agent.py
│       ├── augmentation_agent.py
│       ├── generation_agent.py
│       └── reflection_agent.py
├── workflows/
│   ├── invoice_auditor_workflow.py
│   └── rag_interface.py
├── protocols/
│   ├── a2a_protocol.py
│   ├── mcp_protocol.py
│   └── tool_registration.py
├── mock_erp/
│   └── app.py
├── ui/
│   └── streamlit_app.py
├── config/
│   ├── rules.yaml
│   ├── persona_invoice_agent.yaml
│   ├── persona_loader.py
│   ├── logging_config.py
│   └── feedback_manager.py
├── data/
│   ├── ERP_mockdata/
│   ├── incoming/
│   ├── sample_data/
│   └── vector_db/
├── outputs/
│   ├── reports/
│   └── feedback/
├── start_services.sh
└── requirements.txt
```

## Setup

Prerequisites:

- Python 3.10+
- Tesseract OCR installed
- AWS credentials configured for Bedrock access

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Install Tesseract on Ubuntu/Debian:

```bash
sudo apt install tesseract-ocr
```

Set AWS credentials:

```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
```

## Running

Start both the Mock ERP API and Streamlit UI:

```bash
./start_services.sh start
```

Default service URLs:

- Streamlit UI: `http://localhost:8501`
- Mock ERP API docs: `http://localhost:8000/docs`

Manual startup:

```bash
python -m uvicorn mock_erp.app:app --host 0.0.0.0 --port 8000
streamlit run ui/streamlit_app.py
```

Run the folder monitor:

```bash
python agents/langgraph_agents/monitor_agent.py
```

Drop supported invoice files into `data/incoming/`.

Run a single invoice workflow:

```python
from workflows.invoice_auditor_workflow import run_workflow

result = run_workflow("./data/sample_data/INV_EN_001.pdf")
```

Run the RAG CLI:

```bash
python workflows/rag_interface.py --interactive
```

## Workflow

```text
Invoice file
  -> Monitor
  -> ADK Extractor
  -> ADK Translation
  -> LangGraph Validation
  -> ADK Reporting
  -> RAG Indexing
  -> Query / Review
```

## Agents

| Area | Location | Purpose |
|------|----------|---------|
| ADK agents | `agents/adk_agents/` | Extraction, translation, reporting |
| LangGraph agents | `agents/langgraph_agents/` | Monitoring and validation |
| RAG agents | `agents/rag_agents/` | Indexing, retrieval, reranking, generation, evaluation |
| Workflows | `workflows/` | End-to-end workflow and RAG interface |

## Mock ERP API

The Mock ERP service uses JSON data from `data/ERP_mockdata/`.

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Service and data-load check |
| `/vendor/{vendor_id}` | GET | Vendor lookup |
| `/po/{po_number}` | GET | Purchase order lookup |
| `/sku/{item_code}` | GET | SKU lookup |
| `/docs` | GET | Swagger documentation |

## Configuration

- `config/rules.yaml`: validation rules, tolerances, logging settings
- `config/persona_invoice_agent.yaml`: agent personas and prompt templates
- `data/ERP_mockdata/`: mock vendors, purchase orders, and SKU data

## Outputs

- Reports: `outputs/reports/`
- Human feedback: `outputs/feedback/`
- Logs: `logs/`
- FAISS index: `data/vector_db/`

## Notes

- The Streamlit app is the main user interface.
- `workflows/invoice_auditor_workflow.py` is the main orchestration entry point.
- `workflows/rag_interface.py` provides programmatic and interactive RAG querying.
- Generated logs, reports, feedback files, and vector indexes are runtime artifacts.

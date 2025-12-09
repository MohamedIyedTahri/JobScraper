# Intelligent CV-to-Job Recommendation System - Architecture Design

## Executive Overview

This document outlines a modular, scalable architecture for an intelligent job recommendation engine that:
- Scrapes public job boards and training data
- Processes and embeds CVs using NLP/LLMs
- Matches candidates with suitable opportunities
- Provides an intuitive interface for results

**Key Design Principles:**
- Modularity: Each component is independent and replaceable
- Scalability: Easy to add new data sources, models, or features
- GPU-Optimized: Leverages local NVIDIA GPUs (RTX 4060/1660Ti/1650Ti)
- Privacy-First: Works locally; no external API dependencies
- Legal-Compliant: Uses only public, authorized data sources

---

## 1. HIGH-LEVEL ARCHITECTURE DIAGRAM

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          USER INTERFACE LAYER                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐    │
│  │  Web Dashboard   │  │  API Gateway     │  │  CV Upload      │    │
│  │  (React/Vue)     │  │  (FastAPI)       │  │  Module         │    │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘    │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
┌───────▼────────┐ ┌──────▼───────┐ ┌──────▼────────┐
│  ORCHESTRATION │ │ JOB UPLOAD   │ │ CV ANALYSIS   │
│   LAYER        │ │ & SCRAPING   │ │ ENGINE        │
└────────┬───────┘ └──────┬───────┘ └──────┬────────┘
         │                │                 │
┌────────▼────────────────▼─────────────────▼────────────────┐
│                   PROCESSING LAYER                         │
│                                                             │
│  ┌──────────────┐  ┌────────────┐  ┌─────────────────┐   │
│  │ Data Parser  │  │ Embedder   │  │ Text Cleaner    │   │
│  │ & Validator  │  │ (Sentence- │  │ & Tokenizer     │   │
│  │              │  │ Transformers)  │                │   │
│  └──────────────┘  └────────────┘  └─────────────────┘   │
│                                                             │
│  ┌──────────────┐  ┌────────────┐  ┌─────────────────┐   │
│  │ CV Extractor │  │ Skill      │  │ Experience      │   │
│  │ (PyPDF/      │  │ Taxonomy   │  │ Mapper          │   │
│  │ Pydantic)    │  │ Builder    │  │                 │   │
│  └──────────────┘  └────────────┘  └─────────────────┘   │
└──────────────────┬───────────────────────────────────────┘
                   │
         ┌─────────▼──────────┐
         │  MATCHING ENGINE   │
         │  (Similarity       │
         │   Computation)     │
         └─────────┬──────────┘
                   │
┌──────────────────▼───────────────────────────────────────┐
│              DATA & STORAGE LAYER                        │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Vector DB    │  │ Relational   │  │ File Storage │ │
│  │ (Milvus/     │  │ DB (PostgreSQL)  │ (MinIO/     │ │
│  │ Weaviate)    │  │              │  │ S3)         │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└──────────────────────────────────────────────────────────┘
         │                    │                │
┌────────▼────────┐  ┌────────▼────────┐  ┌──▼──────────┐
│ Embeddings      │  │ Job Postings    │  │ CVs         │
│ Cache           │  │ Training Progs  │  │ Metadata    │
│ (Indexed)       │  │ Candidates      │  │             │
└─────────────────┘  └─────────────────┘  └─────────────┘
```

---

## 2. DETAILED COMPONENT BREAKDOWN

### **A. DATA INGESTION LAYER**

#### 2.1 Web Scraper Module
**Role:** Extracts job postings and training programs from public sources

**Components:**
- **Job Board Scrapers** (LinkedIn, Indeed, Glassdoor public APIs, GitHub Jobs, Stack Overflow)
- **Training Data Scrapers** (Coursera, Udemy, edX public catalogs)
- **Market Data Aggregator** (Salary trends, skill demand from public sources)

**Key Responsibilities:**
- Respectful crawling (robots.txt compliance, rate limiting)
- HTML/JSON parsing
- Data deduplication
- Incremental updates

**Legal Compliance:**
- Use official APIs where available (LinkedIn, Indeed offer free tiers)
- Public data sources only
- Terms of Service compliance checking

---

### **B. DATA PROCESSING & NORMALIZATION LAYER**

#### 2.2 Text Processing Pipeline
**Role:** Cleans and standardizes raw data

**Sub-components:**
- **Text Cleaner:** Removes HTML, special chars, normalizes encoding
- **Tokenizer:** Word/sentence segmentation
- **Language Detector:** Handles multilingual CVs and job posts

**Technologies:** NLTK, spaCy, TextBlob

#### 2.3 Skill Extraction & Taxonomy Builder
**Role:** Identifies and normalizes skills across sources

**Sub-components:**
- **NER (Named Entity Recognition):** Extracts skills from text
- **Skill Normalizer:** Maps variations (e.g., "Python 3.8" → "Python")
- **Skill Taxonomy Manager:** Maintains hierarchical skill database
- **Framework Mapper:** Links related skills (e.g., Django → Python)

**Technologies:** spaCy, Hugging Face Transformers, custom rule engines

#### 2.4 CV Parser
**Role:** Extracts structured data from CV documents

**Sub-components:**
- **Format Detector:** Identifies PDF, DOCX, TXT, HTML
- **Section Extractor:** Identifies education, experience, skills sections
- **Entity Mapper:** Links to skill taxonomy

**Technologies:** PyPDF2, python-docx, pydantic (validation)

---

### **C. EMBEDDING & VECTORIZATION LAYER**

#### 2.5 Embedder Module
**Role:** Converts text to dense vector representations for semantic matching

**Sub-components:**
- **Sentence Embedder:** Uses pre-trained sentence transformers
- **Batch Processor:** GPU-accelerated batch embedding
- **Cache Manager:** Prevents re-embedding identical texts

**Model Selection:**
- **Primary:** `all-MiniLM-L6-v2` (fast, GPU-friendly)
- **Secondary:** `all-mpnet-base-v2` (higher quality, slower)
- **Domain-Specific:** Fine-tune on job + CV pairs for better matching

**Technologies:** Sentence-Transformers, PyTorch

**GPU Optimization for RTX 4060/1660Ti/1650Ti:**
- Batch size: 64-128 (adjust per VRAM)
- Mixed precision (FP16) for 2x speedup
- Model quantization (ONNX) for inference optimization

---

### **D. MATCHING & RECOMMENDATION ENGINE**

#### 2.6 Similarity Computation
**Role:** Ranks job matches for each CV

**Algorithms:**
- **Cosine Similarity:** Primary matching metric between embeddings
- **Hybrid Matching:** Combines:
  - Semantic similarity (embedding-based)
  - Exact skill matching (taxonomy-based)
  - Experience level alignment
  - Location/salary preferences

**Components:**
- **Ranker:** Computes scores and ranks matches
- **Explainability Module:** Provides reasoning for recommendations
- **Filter Engine:** Applies constraints (experience level, salary, location)

**Technologies:** PyTorch, scikit-learn, pandas

#### 2.7 LLM Integration (Optional Enhanced Layer)
**Role:** Provides interpretable explanations and feedback

**Use Cases:**
- Generate match explanations ("Your Python + ML skills match this role's requirements")
- Resume optimization suggestions
- Skill gap analysis

**Technologies:** Ollama (local LLM), Mistral 7B or Llama 2 (running locally on GPU)

**GPU Strategy:**
- Use quantized models (4-8 bit) for RTX 1650Ti compatibility
- Only invoke for top-N matches (not all matches)

---

### **E. DATA STORAGE & RETRIEVAL LAYER**

#### 2.8 Vector Database
**Role:** Stores and retrieves embeddings with semantic search

**Primary Options:**
1. **Milvus** (open-source, optimized for large-scale searches)
2. **Weaviate** (GraphQL interface, good for recommendations)
3. **Chroma** (lightweight, good for prototyping)

**Data Stored:**
- Job embedding + metadata
- Training program embedding + metadata
- Indexed by skill categories for fast filtering

#### 2.9 Relational Database (PostgreSQL + pgvector extension)
**Role:** Stores structured data and relationships

**Schema Design:**
```
Tables:
├── jobs
│   ├── id (UUID)
│   ├── title, company, description
│   ├── skills (array), experience_level
│   ├── salary_range, location
│   ├── source_url, scraped_date
│   └── embedding_id (fk to vector db)
│
├── training_programs
│   ├── id, title, platform
│   ├── description, skills_covered
│   ├── duration, difficulty_level
│   └── embedding_id
│
├── cv_candidates
│   ├── id (UUID)
│   ├── user_id, uploaded_date
│   ├── raw_cv_path (fk to file storage)
│   ├── extracted_data (JSON)
│   ├── overall_embedding_id
│   └── skill_profile (JSON)
│
├── recommendations
│   ├── id, candidate_id, job_id
│   ├── match_score, match_explanation
│   ├── skill_gaps, generated_at
│   └── user_feedback (liked/not_liked)
│
├── skill_taxonomy
│   ├── skill_id, name, category
│   ├── parent_skill_id (hierarchical)
│   ├── aliases (variations)
│   └── frequency (market demand)
│
└── audit_logs
    ├── action_type, entity_type, entity_id
    ├── timestamp, user_id
    └── status
```

#### 2.10 File Storage (S3-Compatible or MinIO)
**Role:** Stores raw CVs and documents

**Structure:**
```
s3://
├── cv-uploads/
│   ├── {user_id}/{timestamp}/{filename}
│   └── metadata.json
│
└── job-scrapes/
    ├── {source}/{date}/
    └── raw_data.json
```

---

### **F. API & ORCHESTRATION LAYER**

#### 2.11 API Gateway (FastAPI)
**Role:** Exposes endpoints for CV upload, job search, recommendations

**Key Endpoints:**
```
POST   /api/v1/cv/upload
GET    /api/v1/recommendations/{cv_id}
GET    /api/v1/jobs
POST   /api/v1/feedback/{rec_id}
GET    /api/v1/skills/taxonomy
GET    /api/v1/market-insights
POST   /api/v1/training/suggest
```

**Features:**
- Authentication & rate limiting
- Request validation (Pydantic models)
- Async processing for long-running tasks
- Error handling & logging

#### 2.12 Job Scheduler
**Role:** Manages periodic tasks (scraping, embedding updates)

**Scheduled Jobs:**
- Daily job scraping (LinkedIn, Indeed)
- Weekly skill taxonomy updates
- Monthly embedding re-computation
- Analytics aggregation

**Technologies:** Celery + Redis (for distributed task queue)

---

### **G. USER INTERFACE LAYER**

#### 2.13 Web Dashboard (React/Vue + Tailwind)
**Role:** Primary user interface

**Features:**
- CV upload with drag-and-drop
- Job recommendations with filters
- Match explanations and skill gaps
- Saved searches and alerts
- User profile management
- Analytics dashboard

**Tech Stack:** React 18, TypeScript, Axios, Chart.js

#### 2.14 Backend-For-Frontend (BFF)
**Role:** Aggregates data for UI with optimizations

**Responsibilities:**
- Pagination & caching
- User preference management
- Analytics event tracking

---

## 3. FOLDER & MODULE STRUCTURE

```
cv-job-recommendation-system/
│
├── 📁 data-ingestion/              # Scraping & data collection
│   ├── scrapers/
│   │   ├── linkedin_scraper.py
│   │   ├── indeed_scraper.py
│   │   ├── glassdoor_scraper.py
│   │   └── training_scraper.py
│   ├── validators/
│   │   ├── job_validator.py
│   │   └── training_validator.py
│   └── __init__.py
│
├── 📁 data-processing/             # Text & data normalization
│   ├── text_cleaning.py
│   ├── tokenizer.py
│   ├── cv_parser.py
│   ├── skill_extractor.py
│   └── taxonomy_builder.py
│
├── 📁 embedding-service/           # Vectorization
│   ├── embedder.py                 # Sentence-Transformers wrapper
│   ├── batch_processor.py
│   ├── cache_manager.py
│   ├── gpu_manager.py              # GPU allocation & monitoring
│   └── model_loader.py             # Handles model downloads
│
├── 📁 matching-engine/             # Core recommendation logic
│   ├── similarity_engine.py
│   ├── hybrid_ranker.py
│   ├── filter_engine.py
│   ├── explainability.py           # Why-behind recommendations
│   └── metrics.py                  # Evaluation metrics
│
├── 📁 database/                    # Data persistence
│   ├── postgres_client.py          # PostgreSQL ORM (SQLAlchemy)
│   ├── vector_db_client.py         # Milvus/Weaviate connector
│   ├── file_storage_client.py      # S3/MinIO client
│   ├── models/
│   │   ├── job_model.py
│   │   ├── cv_model.py
│   │   ├── recommendation_model.py
│   │   └── skill_model.py
│   └── migrations/                 # Database schema versioning
│
├── 📁 api/                         # FastAPI backend
│   ├── main.py
│   ├── routes/
│   │   ├── cv_routes.py
│   │   ├── job_routes.py
│   │   ├── recommendation_routes.py
│   │   └── admin_routes.py
│   ├── middleware/
│   │   ├── auth.py
│   │   ├── logging.py
│   │   └── rate_limiter.py
│   └── dependencies.py             # Dependency injection
│
├── 📁 scheduler/                   # Background tasks
│   ├── scrape_scheduler.py
│   ├── embedding_scheduler.py
│   ├── cleanup_scheduler.py
│   └── config.py
│
├── 📁 llm-service/                 # Optional: LLM integration
│   ├── ollama_client.py
│   ├── prompt_templates.py
│   ├── explanation_generator.py
│   └── skill_gap_analyzer.py
│
├── 📁 frontend/                    # React UI
│   ├── src/
│   │   ├── components/
│   │   │   ├── CVUploader.tsx
│   │   │   ├── RecommendationCard.tsx
│   │   │   ├── SkillMatcher.tsx
│   │   │   └── Dashboard.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   └── App.tsx
│   ├── public/
│   └── package.json
│
├── 📁 tests/                       # Unit & integration tests
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── 📁 config/                      # Configuration files
│   ├── settings.py                 # Environment vars
│   ├── logging_config.py
│   ├── gpu_config.py
│   └── model_registry.py
│
├── 📁 utils/                       # Shared utilities
│   ├── logger.py
│   ├── decorators.py
│   ├── validators.py
│   └── constants.py
│
├── 📁 docs/                        # Documentation
│   ├── ARCHITECTURE.md
│   ├── API_SPECIFICATION.md
│   ├── DEPLOYMENT.md
│   └── DEVELOPMENT.md
│
├── docker-compose.yml              # Multi-container orchestration
├── Dockerfile                      # Application container
├── requirements.txt                # Python dependencies
├── pyproject.toml                  # Project metadata
├── .env.example                    # Environment template
└── README.md                       # Quick start guide
```

---

## 4. DATA FLOW & PIPELINE

### **Scenario 1: Job Data Ingestion Pipeline**

```
1. Web Scraper (Daily 2 AM)
   ↓
2. Data Validation
   ├─ Check for duplicates (PostgreSQL)
   ├─ Validate schema
   └─ Normalize data
   ↓
3. Text Processing
   ├─ Clean HTML/special chars
   ├─ Extract skills (NER)
   └─ Link to taxonomy
   ↓
4. Embedding Generation
   ├─ Batch by GPU capacity
   ├─ Generate embeddings (Sentence-Transformers)
   └─ Cache results
   ↓
5. Storage
   ├─ Save structured data → PostgreSQL
   ├─ Save embeddings → Milvus/Weaviate
   └─ Index for fast retrieval
   ↓
6. Cache Invalidation
   └─ Clear old recommendations for new jobs
```

### **Scenario 2: CV Upload & Matching Pipeline**

```
1. User Uploads CV
   ↓
2. File Validation
   ├─ Check file type (PDF, DOCX, TXT)
   ├─ Scan for malware
   └─ Store in S3
   ↓
3. CV Parsing
   ├─ Extract text from document
   ├─ Identify sections (experience, education, skills)
   └─ Validate extracted data
   ↓
4. Skill & Experience Extraction
   ├─ NER for skill identification
   ├─ Taxonomy normalization
   ├─ Experience level classification
   └─ Create skill profile (JSON)
   ↓
5. Embedding Generation
   ├─ Generate full-text embedding
   ├─ Generate per-skill embeddings
   └─ Cache for reuse
   ↓
6. Hybrid Matching
   ├─ Semantic similarity search (vector DB)
   ├─ Exact skill matching (PostgreSQL query)
   ├─ Experience level filtering
   └─ Rank by combined score
   ↓
7. Recommendation Generation
   ├─ Top-N jobs selected
   ├─ Generate explanations (optional LLM)
   ├─ Identify skill gaps
   └─ Suggest training programs
   ↓
8. Return Results to UI
   └─ Cache for quick reloads
```

---

## 5. TECHNOLOGY STACK RECOMMENDATIONS

### **Data Ingestion & Processing**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Web Scraping | Scrapy, Selenium | Scalable, async crawling; Selenium for JS-heavy sites |
| Text Processing | spaCy, NLTK | Industry-standard; GPU acceleration available |
| PDF Parsing | PyPDF2, pdfplumber | Lightweight, reliable |
| Data Validation | Pydantic | Type hints, automatic validation |

### **Embedding & NLP**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Sentence Embeddings | Sentence-Transformers | Fast, lightweight, pre-trained on domain data |
| NER (Skill Extraction) | spaCy + custom rules | Accurate skill identification |
| LLM (Optional) | Ollama + Mistral/Llama | Local execution, no API calls |
| Vector Search | Milvus or Weaviate | Scalable, indexed vector search |

### **Database & Storage**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Structured Data | PostgreSQL + pgvector | ACID compliance, JSON support, vector extensions |
| Vector DB | Milvus or Weaviate | Distributed, scalable semantic search |
| File Storage | MinIO (S3-compatible) | Self-hosted, no cloud vendor lock-in |
| Cache/Queue | Redis | Fast in-memory store for caching & Celery tasks |

### **Backend API**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Framework | FastAPI | Async, automatic docs, high performance |
| Task Queue | Celery + Redis | Distributed task execution, scheduling |
| Authentication | JWT + OAuth2 | Stateless, scalable security |
| Logging | Python logging + ELK Stack | Centralized logs, searchable |

### **Frontend**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Framework | React 18 + TypeScript | Type-safe, component-based, large ecosystem |
| Styling | Tailwind CSS | Utility-first, responsive design |
| State Mgmt | TanStack Query | Server state management, caching |
| Charting | Chart.js or Recharts | Data visualization for insights |

### **DevOps & Deployment**
| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Containerization | Docker | Consistent environments |
| Orchestration | Docker Compose (dev), Kubernetes (prod) | Easy multi-container management |
| CI/CD | GitHub Actions or GitLab CI | Automated testing & deployment |
| Monitoring | Prometheus + Grafana | System metrics, alerts |

### **GPU Optimization (RTX 4060/1660Ti/1650Ti)**
| Aspect | Approach | Rationale |
|--------|---------|-----------|
| Framework | PyTorch with CUDA | Native GPU support, mature ecosystem |
| Precision | Mixed FP16 (Automatic Mixed Precision) | 2x speedup with minimal accuracy loss |
| Quantization | ONNX or TensorRT | 4-8 bit quantization for smaller models |
| Batch Size | 64-128 | Maximize GPU utilization without OOM |
| Memory Management | Gradient checkpointing | Reduce peak memory usage |

---

## 6. MODULARITY & EXTENSIBILITY DESIGN

### **Adding a New Data Source (e.g., GitHub Jobs)**

```python
# Create new_scraper.py in data-ingestion/scrapers/

from scrapers.base_scraper import BaseScraper

class GitHubJobsScraper(BaseScraper):
    def __init__(self, config):
        super().__init__(config)
        self.api_endpoint = "https://jobs.github.com/api/jobs"
    
    def fetch_jobs(self):
        # Implementation specific to GitHub Jobs API
        pass
    
    def parse_job(self, raw_job):
        # Map GitHub format to standard Job model
        pass
```

**Then register in config:**
```python
# config/settings.py
SCRAPER_REGISTRY = {
    'linkedin': LinkedInScraper,
    'indeed': IndeedScraper,
    'github': GitHubJobsScraper,  # NEW
}
```

### **Adding a New Embedding Model**

```python
# In embedding-service/model_loader.py

MODEL_REGISTRY = {
    'sentence-transformers/all-MiniLM-L6-v2': SentenceTransformer,
    'sentence-transformers/all-mpnet-base-v2': SentenceTransformer,
    'mistral-7b-instruct': LlamaEmbeddings,  # NEW
}

def load_model(model_name, device='cuda'):
    model_class = MODEL_REGISTRY[model_name]
    return model_class(model_name, device=device)
```

### **Adding a New Matching Algorithm**

```python
# In matching-engine/hybrid_ranker.py

class MatchingStrategy(ABC):
    @abstractmethod
    def compute_score(self, cv_embedding, job_embedding):
        pass

class CosineSimilarityStrategy(MatchingStrategy):
    def compute_score(self, cv_embedding, job_embedding):
        return cosine_similarity(cv_embedding, job_embedding)

class BERTScoreStrategy(MatchingStrategy):  # NEW
    def compute_score(self, cv_text, job_text):
        return bertscore.score([cv_text], [job_text])

# Use strategy pattern for flexibility
class HybridRanker:
    def __init__(self, strategies: List[MatchingStrategy]):
        self.strategies = strategies
    
    def rank_matches(self, cv, jobs):
        scores = [sum(s.compute_score(cv, job) for s in self.strategies) 
                  for job in jobs]
        return sorted(jobs, key=lambda j: scores[jobs.index(j)])
```

---

## 7. PERFORMANCE & SCALABILITY CONSIDERATIONS

### **Bottleneck Analysis & Solutions**

| Bottleneck | Impact | Solution |
|-----------|--------|----------|
| **Embedding Generation** | 1000s CVs/jobs → hours | Batch processing, GPU acceleration, model quantization |
| **Vector Search** | Millions of embeddings → slow retrieval | Indexed vector DB (Milvus), approximate search |
| **CV Parsing** | Varied formats → errors | ML-based parser (layoutLM) instead of regex |
| **LLM Inference** | Generating explanations for all matches → slow | Only invoke for top-10 matches, caching |
| **Database Queries** | Complex joins on millions of rows | Materialized views, denormalization, caching |

### **Caching Strategy**

```
Level 1: In-Memory (Redis)
├─ CV embeddings (user-specific, 1 hour TTL)
├─ Job embeddings (global, weekly TTL)
├─ Top-100 matches per job type (daily)
└─ Skill taxonomy (weekly)

Level 2: Database Indexes
├─ Vector index on embeddings (Milvus)
├─ B-tree index on skill_id (PostgreSQL)
├─ Hash index on user_id (PostgreSQL)
└─ Full-text search index on job_description

Level 3: Application Cache
├─ Parsed CV objects (session-level)
├─ Model weights in GPU memory
└─ Pre-computed similarity matrices
```

### **Concurrent Request Handling**

- **API Concurrency:** FastAPI with uvicorn (async workers)
- **Embedding Concurrency:** Celery tasks with GPU queue
- **Database Connections:** Connection pooling (SQLAlchemy)
- **Vector DB:** Milvus built-in sharding & replication

---

## 8. SECURITY & COMPLIANCE

### **Data Protection**
- ✅ Encrypted storage for CVs (AES-256)
- ✅ Secure file upload validation (MIME type, size, virus scanning)
- ✅ SQL injection prevention (Prepared statements, Pydantic)
- ✅ XSS protection (HTML escaping, CSP headers)

### **Privacy**
- ✅ User consent for CV processing
- ✅ Data retention policy (auto-delete old CVs)
- ✅ Audit logs for data access
- ✅ GDPR compliance (right to delete, data export)

### **Legal Compliance for Scraping**
- ✅ Respect robots.txt
- ✅ Use official APIs (LinkedIn, Indeed offer free tiers)
- ✅ Rate limiting (1 request/2 seconds)
- ✅ User-Agent header identification
- ✅ Terms of Service review before scraping

---

## 9. DEPLOYMENT ARCHITECTURE

### **Development Environment**
```bash
docker-compose -f docker-compose.dev.yml up
# Starts: API, PostgreSQL, Milvus, MinIO, Redis, Ollama
```

### **Production Environment (Cloud-Agnostic)**
```
Kubernetes Cluster
├── API Pods (3 replicas, auto-scale)
├── Scheduler Pods (1 replica)
├── PostgreSQL (Primary + Replicas)
├── Milvus (Distributed)
├── MinIO (Replicated)
├── Redis (Sentinel)
└── Monitoring (Prometheus + Grafana)
```

### **GPU Node Configuration**
```yaml
# Kubernetes GPU node requirements
gpu_node:
  resources:
    nvidia.com/gpu: 1  # RTX 4060 preferred, fallback to 1660Ti/1650Ti
  memory: 16Gi
  cpu: 8
  storage: 100Gi
  
# Pod GPU allocation
cpu-job-embedding:
  resources:
    nvidia.com/gpu: 1
    memory: 12Gi
```

---

## 10. MONITORING & OBSERVABILITY

### **Key Metrics to Track**

| Metric | Tool | Alert Threshold |
|--------|------|-----------------|
| Embedding latency | Prometheus | > 2 seconds (p95) |
| Vector search latency | Prometheus | > 500ms (p95) |
| Database connection pool | Prometheus | > 80% utilized |
| API response time | New Relic | > 1 second (p95) |
| GPU memory usage | Custom exporter | > 90% |
| Failed job scrapes | Prometheus | > 3 in 1 hour |
| Recommendation accuracy | Custom dashboard | < 0.6 (precision) |

### **Logging Strategy**
```python
# Structured logging in JSON format
logger.info(
    "cv_matched_with_jobs",
    extra={
        "cv_id": "uuid",
        "matches_count": 42,
        "matching_time_ms": 1250,
        "top_score": 0.89,
        "user_id": "uuid"
    }
)
```

---

## 11. DEVELOPMENT ROADMAP

### **Phase 1: MVP (Weeks 1-4)**
- ✅ Job scraper (single source: Indeed)
- ✅ CV parser (basic text extraction)
- ✅ Simple embedding + cosine similarity matching
- ✅ API endpoint for CV upload + recommendations
- ✅ Basic React dashboard

### **Phase 2: Enhancement (Weeks 5-8)**
- ✅ Multi-source scrapers (LinkedIn, Glassdoor)
- ✅ Skill taxonomy & NER-based extraction
- ✅ Hybrid ranking (semantic + skill matching)
- ✅ Training program recommendations
- ✅ Explanations (why this job matched?)

### **Phase 3: Intelligence (Weeks 9-12)**
- ✅ LLM integration (Ollama + Mistral) for advanced explanations
- ✅ Skill gap analysis & training recommendations
- ✅ User feedback loop for model refinement
- ✅ Market insights dashboard (trending skills)
- ✅ Performance optimizations (quantization, caching)

### **Phase 4: Production (Weeks 13+)**
- ✅ Kubernetes deployment
- ✅ CI/CD pipeline
- ✅ Monitoring & alerting
- ✅ Security hardening
- ✅ Compliance audit (GDPR, data privacy)

---

## 12. CONCLUSION

This architecture provides:

🎯 **Modularity:** Each component is independent and testable
🚀 **Scalability:** Handles growth in CVs, jobs, and users
💾 **Efficiency:** GPU-optimized for local hardware (RTX 4060/1660Ti/1650Ti)
🔐 **Security:** Encrypted storage, access controls, audit logs
⚖️ **Legality:** Public data sources only, respectful scraping
🎨 **Extensibility:** Easy to add new data sources, models, algorithms

The system is designed for **iterative development** — start with MVP, validate, then enhance with advanced features (LLM, market analytics, etc.).


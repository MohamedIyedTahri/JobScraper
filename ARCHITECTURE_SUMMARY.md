# System Architecture Summary - Visual & Quick Reference

## 📊 ONE-PAGE ARCHITECTURE OVERVIEW

```
┌───────────────────────────────────────────────────────────────────────────────┐
│                    CV-TO-JOB RECOMMENDATION SYSTEM ARCHITECTURE                │
│                                                                                 │
│  ┌──────────────────────────────────────────────────────────────────────────┐ │
│  │ TIER 1: USER INTERFACE & API GATEWAY                                     │ │
│  │ ┌─────────────────────────┐  ┌───────────────────┐                      │ │
│  │ │ React Dashboard         │  │ FastAPI Routes    │                      │ │
│  │ │ • Upload CV             │  │ • /cv/upload      │                      │ │
│  │ │ • View Recommendations  │  │ • /recommendations│                      │ │
│  │ │ • Filter & Sort         │  │ • /market-insights│                      │ │
│  │ │ • Analytics             │  │ • /feedback       │                      │ │
│  │ └─────────────────────────┘  └───────────────────┘                      │ │
│  └──────────┬───────────────────────────┬──────────────────────────────────┘ │
│             │                           │                                    │
│  ┌──────────▼────────────────────────────▼──────────────────────────────────┐ │
│  │ TIER 2: ORCHESTRATION & JOB SCHEDULING                                  │ │
│  │ ┌────────────────────────────────────────────────────────────────────┐  │ │
│  │ │ Celery + Redis Task Queue                                         │  │ │
│  │ │ • Scraping jobs (daily 2 AM)                                      │  │ │
│  │ │ • Embedding generation (batch processing)                         │  │ │
│  │ │ • Cache invalidation                                              │  │ │
│  │ │ • Data cleanup                                                    │  │ │
│  │ └────────────────────────────────────────────────────────────────────┘  │ │
│  └──────────┬────────────────────────────────────────────────────────────┘ │
│             │                                                               │
│  ┌──────────▼────────────────────────────────────────────────────────────┐ │
│  │ TIER 3: DATA PROCESSING PIPELINE                                     │ │
│  │ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌─────────────┐ │ │
│  │ │ Text Cleaner │ │ CV Parser    │ │ Skill        │ │ Embedder    │ │ │
│  │ │ • HTML strip │ │ • PyPDF2     │ │ Extraction   │ │ • S-Trans   │ │ │
│  │ │ • Normalize  │ │ • python-    │ │ • spaCy NER  │ │ • GPU accel │ │ │
│  │ │               │ │   docx       │ │ • Taxonomy   │ │ • Caching   │ │ │
│  │ └──────────────┘ └──────────────┘ └──────────────┘ └─────────────┘ │ │
│  └──────────┬────────────────────────────────────────────────────────────┘ │
│             │                                                               │
│  ┌──────────▼────────────────────────────────────────────────────────────┐ │
│  │ TIER 4: MATCHING & RANKING ENGINE                                    │ │
│  │ ┌──────────────────────────────────────────────────────────────────┐ │ │
│  │ │ Hybrid Matching                                                │ │ │
│  │ │ • Semantic Similarity (Cosine) ──┐                             │ │ │
│  │ │ • Skill Exact Match          ────┼→ Weighted Score            │ │ │
│  │ │ • Experience Level Align     ────┤→ Ranked Results             │ │ │
│  │ │ • Location Filtering         ────┘                             │ │ │
│  │ └──────────────────────────────────────────────────────────────────┘ │ │
│  │ ┌──────────────────────────────────────────────────────────────────┐ │ │
│  │ │ Optional: LLM Explanations (Ollama + Mistral 7B)               │ │ │
│  │ │ • Match explanations                                            │ │ │
│  │ │ • Skill gap analysis                                            │ │ │
│  │ │ • Career recommendations                                        │ │ │
│  │ └──────────────────────────────────────────────────────────────────┘ │ │
│  └──────────┬────────────────────────────────────────────────────────────┘ │
│             │                                                               │
│  ┌──────────▼────────────────────────────────────────────────────────────┐ │
│  │ TIER 5: DATA STORAGE & RETRIEVAL                                    │ │
│  │ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌─────────────┐ │ │
│  │ │ PostgreSQL   │ │ Milvus       │ │ MinIO        │ │ Redis       │ │ │
│  │ │ Structured   │ │ Vector DB    │ │ (S3-like)    │ │ Cache       │ │ │
│  │ │ • Jobs       │ │ • Job embeds │ │ • CVs        │ │ • Top jobs  │ │ │
│  │ │ • CVs        │ │ • CV embeds  │ │ • Scrapes    │ │ • Embeddings│ │ │
│  │ │ • Recs       │ │ • Semantic   │ │ • Metadata   │ │ • User data │ │ │
│  │ │ • Users      │ │   search     │ │              │ │ • TTL: 1-30d│ │ │
│  │ └──────────────┘ └──────────────┘ └──────────────┘ └─────────────┘ │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │ TIER 6: INFRASTRUCTURE & GPU OPTIMIZATION                          │ │
│  │ • Docker containerization          • GPU memory management         │ │
│  │ • Kubernetes orchestration         • Mixed precision (FP16)        │ │
│  │ • Horizontal scaling               • Batch processing             │ │
│  │ • Load balancing                   • Model quantization (INT8)    │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 DATA FLOW DIAGRAMS

### **Flow A: Daily Job Scraping (Batch Process)**

```
┌─────────────────────────────────────────────────────────────────┐
│ 2:00 AM - Celery Beat triggers scheduled task                  │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ Scraper Worker (indeed_scraper.py, linkedin_scraper.py)       │
│ • Fetch new jobs from APIs                                     │
│ • Handle pagination, rate limiting                             │
│ Output: 10,000 raw job objects                                │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ Validator (data-processing/validators.py)                      │
│ • Check MD5 hash for duplicates (vs PostgreSQL)               │
│ • Validate JSON schema                                         │
│ Pass rate: 95%, fail rate: 5% (duplicates/malformed)          │
│ Output: 9,500 validated jobs                                  │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ Text Processor (data-processing/text_cleaning.py)              │
│ • Remove HTML tags, normalize whitespace                       │
│ • Tokenize description                                         │
│ • Extract job requirements                                     │
│ Output: Cleaned job text                                       │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ Skill Extractor (data-processing/skill_extractor.py)           │
│ • Run spaCy NER model                                          │
│ • Extract skill entities (Python, SQL, Django, etc)            │
│ • Map to skill taxonomy (normalize variations)                 │
│ Output: [skills] array with normalized names                  │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│ Batch Embedder (embedding-service/batch_processor.py)          │
│ • Batch 1,000 jobs                                             │
│ • Load Sentence-Transformer to GPU                             │
│ • Generate embeddings (all-MiniLM-L6-v2)                       │
│ • Cache in Redis                                               │
│ Latency: ~5 minutes for 10K jobs with RTX 4060               │
│ Output: [embedding_vector] per job                            │
└────────────────┬────────────────────────────────────────────────┘
                 ▼
    ┌────────────┴─────────────┐
    ▼                          ▼
┌─────────────┐          ┌──────────────┐
│ PostgreSQL  │          │ Milvus       │
│ INSERT jobs │          │ INSERT       │
│ {           │          │ embeddings   │
│  id, title, │          │ {id, vector} │
│  skills,    │          │              │
│  source_url │          │ 9500 vectors │
│ }           │          │ indexed by   │
│             │          │ skill_id     │
│ 9500 rows   │          └──────────────┘
└─────────────┘                │
    │                          │
    └──────────────┬───────────┘
                   ▼
         ┌──────────────────┐
         │ Redis Cache      │
         │ • Invalidate     │
         │   old caches     │
         │ • Add new jobs   │
         │   to top-jobs    │
         │   by skill       │
         └──────────────────┘
                   ▼
         ┌──────────────────┐
         │ Log in audit_logs│
         │ • Scrape start   │
         │ • Jobs fetched   │
         │ • Duplicates     │
         │ • Status: SUCCESS│
         └──────────────────┘
```

### **Flow B: CV Upload & Recommendations (Real-time)**

```
User (Frontend) 
    ▼ POST /cv/upload [form-data: file.pdf]
┌──────────────────────────────────────────┐
│ API Route Validator                      │
│ • Check auth token                       │
│ • Validate file type (PDF/DOCX)          │
│ • Check file size < 10MB                 │
│ • Virus scan (ClamAV)                    │
│ Duration: 100-500ms                      │
└────────────┬─────────────────────────────┘
             ▼
    ┌────────────────────────────────────────┐
    │ Store in MinIO (S3)                    │
    │ Path: s3://cv-uploads/{user_id}/...    │
    │ Encrypted with AES-256                 │
    │ Return: file_id, URL                   │
    │ Duration: 50-200ms                     │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ CV Parser (PyPDF2)                     │
    │ • Extract text from PDF                │
    │ • Split by sections (exp, edu, skills) │
    │ • Parse company names, dates           │
    │ Duration: 1-3 seconds                  │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Skill Extractor (spaCy NER)            │
    │ • Extract skills from CV               │
    │ • Link to taxonomy                     │
    │ • Calculate experience level (years)   │
    │ Duration: 500ms-2s                     │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ PostgreSQL INSERT                      │
    │ INSERT INTO cv_candidates {            │
    │   user_id, file_path, extracted_data,  │
    │   skill_profile, created_at            │
    │ }                                      │
    │ RETURNING cv_id                        │
    │ Duration: 100ms                        │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Embedding Generation                   │
    │ • Concatenate CV text                  │
    │ • Check Redis cache                    │
    │ • Load model to GPU                    │
    │ • Generate full CV embedding           │
    │ • Generate skill embeddings            │
    │ Duration: 50-200ms                     │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Milvus Vector Search                   │
    │ • Query by CV embedding                │
    │ • HNSW index search                    │
    │ • TOP-500 candidates returned          │
    │ Result: [job_id, distance, metadata]   │
    │ Duration: 50-200ms                     │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Hybrid Ranking (matching-engine/)      │
    │ For each of TOP-500:                   │
    │ • Semantic score = 1 - distance        │
    │ • Skill match = overlap / union        │
    │ • Exp level = e^(-|gap|)               │
    │ • Final score = weighted sum           │
    │ Result: TOP-50 ranked                  │
    │ Duration: 100-500ms                    │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Filtering (filter_engine.py)           │
    │ • Score > 0.6                          │
    │ • Experience range OK                  │
    │ • Location match (if specified)        │
    │ Result: TOP-25 jobs                    │
    │ Duration: 50ms                         │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ LLM Explanations (Optional/Async)      │
    │ For TOP-5 jobs:                        │
    │ • Call Ollama + Mistral 7B             │
    │ • Generate match explanation           │
    │ • Identify skill gaps                  │
    │ • Suggest training programs            │
    │ Duration: 2-5s per job                 │
    │ (Can run in background)                │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Store in PostgreSQL                    │
    │ INSERT INTO recommendations {          │
    │   candidate_id, job_id, match_score,   │
    │   explanation, skill_gaps              │
    │ }                                      │
    │ Duration: 100ms (25 inserts)           │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Cache in Redis                         │
    │ KEY: cv:{cv_id}:recommendations        │
    │ TTL: 24 hours                          │
    │ Duration: 50ms                         │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ API Response (JSON)                    │
    │ {cv_id, recommendations: [             │
    │   {job_id, title, company,             │
    │    match_score, explanation, ...}      │
    │ ], generated_at}                       │
    │ Duration: 20ms                         │
    └────────────┬────────────────────────────┘
                 ▼
    ┌────────────────────────────────────────┐
    │ Frontend Rendering                     │
    │ • Display cards with scores            │
    │ • Show explanations                    │
    │ • Allow filtering/sorting              │
    │ • Save/share recommendations           │
    └────────────────────────────────────────┘

TOTAL LATENCY: ~5-20 seconds
(3-5s without LLM, +2-5s per job with LLM)
```

---

## 📁 FOLDER STRUCTURE AT A GLANCE

```
project-root/
│
├── 📂 data-ingestion/          [Scraping layer]
│   ├── scrapers/ ────────────→ individual scraper classes
│   └── validators/ ──────────→ data validation logic
│
├── 📂 data-processing/         [NLP layer]
│   ├── text_cleaning.py ──────→ HTML/text normalization
│   ├── cv_parser.py ──────────→ PDF/DOCX parsing
│   └── skill_extractor.py ────→ NER-based extraction
│
├── 📂 embedding-service/       [Vectorization]
│   ├── embedder.py ───────────→ Sentence-Transformers wrapper
│   ├── batch_processor.py ────→ GPU batch processing
│   ├── gpu_manager.py ────────→ GPU resource allocation
│   └── cache_manager.py ──────→ Redis/disk caching
│
├── 📂 matching-engine/         [Core logic]
│   ├── similarity_engine.py ──→ Cosine similarity
│   ├── hybrid_ranker.py ──────→ Multi-factor ranking
│   ├── filter_engine.py ──────→ Apply constraints
│   └── explainability.py ─────→ Why-behind explanations
│
├── 📂 database/                [Data layer]
│   ├── postgres_client.py ────→ PostgreSQL ORM
│   ├── vector_db_client.py ───→ Milvus connector
│   ├── file_storage_client.py→ MinIO client
│   └── models/ ──────────────→ SQLAlchemy models
│
├── 📂 api/                     [API layer]
│   ├── main.py ───────────────→ FastAPI app entry
│   ├── routes/ ───────────────→ endpoint implementations
│   └── middleware/ ───────────→ auth, logging, rate limit
│
├── 📂 scheduler/               [Background jobs]
│   ├── scrape_scheduler.py ───→ Celery scraping task
│   ├── embedding_scheduler.py→ Re-embedding task
│   └── cleanup_scheduler.py ──→ Data cleanup task
│
├── 📂 llm-service/             [Optional intelligence]
│   ├── ollama_client.py ──────→ Ollama API wrapper
│   ├── prompt_templates.py ───→ LLM prompts
│   └── explanation_generator.py→ Generate explanations
│
├── 📂 frontend/                [React UI]
│   ├── src/components/ ───────→ React components
│   ├── src/services/ ─────────→ API client
│   └── package.json ──────────→ dependencies
│
├── 📂 tests/                   [Testing]
│   ├── unit/ ─────────────────→ unit tests
│   ├── integration/ ──────────→ integration tests
│   └── fixtures/ ─────────────→ test data
│
├── docker-compose.yml          [Local orchestration]
├── Dockerfile                  [Container image]
└── requirements.txt            [Python dependencies]
```

---

## 🎯 TECHNOLOGY SELECTION RATIONALE

| Layer | Technology | Why Chosen |
|-------|-----------|-----------|
| **Scraping** | Scrapy + Selenium | Async, robust, handles JS |
| **NLP** | spaCy + HuggingFace | Industry standard, fast NER |
| **Embeddings** | Sentence-Transformers | GPU-friendly, pre-trained |
| **Vector DB** | Milvus | Distributed, scalable, indexed search |
| **Relational DB** | PostgreSQL | ACID, JSON, pgvector extension |
| **Cache** | Redis | Fast, TTL support, Celery integration |
| **File Storage** | MinIO | S3-compatible, self-hosted |
| **API** | FastAPI | Async, auto-docs, high performance |
| **Queue** | Celery + Redis | Distributed tasks, scheduling |
| **Frontend** | React + TypeScript | Type-safe, component-based |
| **Container** | Docker | Consistent environments |
| **Orchestration** | Kubernetes | Auto-scaling, self-healing |
| **GPU Support** | PyTorch + CUDA | Native support for NVIDIA |
| **LLM** | Ollama + Mistral | Local execution, no API calls |

---

## 💡 KEY ARCHITECTURAL DECISIONS

### **1. Batch Processing for Embeddings**
- **Decision:** Generate embeddings in batches (1,000s at a time)
- **Rationale:** 2-3x faster than single-item processing on GPU
- **Trade-off:** Higher latency for initial batch, but better throughput

### **2. Hybrid Matching (Semantic + Skill-based)**
- **Decision:** Combine vector similarity + exact skill matching
- **Rationale:** Semantic alone misses exact matches; exact matching alone misses semantic fits
- **Result:** Better recommendations, more explainable

### **3. Multi-level Caching**
- **Decision:** Cache at Redis, database, GPU memory levels
- **Rationale:** Avoid redundant computation; fast retrieval for repeated queries
- **Result:** 70-80% cache hit rate, 5-10x speedup for recurring searches

### **4. Local GPU Optimization**
- **Decision:** Use quantization (INT8), mixed precision (FP16), batch processing
- **Rationale:** RTX 4060/1660Ti/1650Ti have limited VRAM (4-8GB)
- **Result:** 2-4x speedup without accuracy loss

### **5. Modular Data Source Design**
- **Decision:** Plugin-based scraper architecture
- **Rationale:** Easy to add new job boards (Indeed, LinkedIn, GitHub, etc.)
- **Result:** New scraper ≈ 50 lines of code

### **6. Asynchronous Task Processing**
- **Decision:** Use Celery for background jobs (scraping, embeddings, cleanup)
- **Rationale:** Don't block user requests with long-running tasks
- **Result:** API responds in <1s, processing happens in background

---

## 🚀 SCALABILITY ROADMAP

```
Phase 1 (MVP)           Phase 2 (Growth)         Phase 3 (Scale)
───────────────         ──────────────           ───────────────
• 10K jobs              • 100K jobs              • 1M+ jobs
• 100 CVs/month         • 1K CVs/month           • 10K+ CVs/month
• Single machine        • Small K8s cluster      • Multi-zone K8s
• 1 GPU node            • 3 GPU nodes            • 10+ GPU nodes
• ~$500/mo infra        • ~$2K/mo infra          • ~$10K/mo infra

Bottleneck:             Bottleneck:              Bottleneck:
Embedding latency       Vector search            Data consistency
→ Solution:             → Solution:              → Solution:
GPU batch size          Milvus sharding          Database replication
```

---

## ✅ ARCHITECTURE STRENGTHS

✅ **Modular:** Each component is independently testable & replaceable  
✅ **Scalable:** Horizontal scaling via Kubernetes & Milvus sharding  
✅ **Efficient:** GPU-optimized with multi-level caching  
✅ **Extensible:** Plugin-based scrapers & matching algorithms  
✅ **Observable:** Comprehensive logging & monitoring built-in  
✅ **Secure:** Encrypted storage, rate limiting, audit logs  
✅ **Legal:** Only public data sources, respectful scraping  
✅ **Cost-effective:** Local GPU usage, batch processing  

---

## ⚠️ KNOWN CONSTRAINTS & MITIGATIONS

| Constraint | Impact | Mitigation |
|-----------|--------|-----------|
| **GPU VRAM Limited** | Can't process large batches | Quantization, mixed precision, streaming |
| **LLM Inference Slow** | 2-5s per explanation | Only for top-5 matches, async processing |
| **Vector DB Indexing** | Overhead on inserts | Batch inserts, background indexing |
| **CV Parsing Errors** | Wrong skill extraction | ML-based parser, fallback heuristics |
| **Skill Taxonomy Drift** | New skills emerge | Weekly taxonomy updates, user feedback |

---

## 📈 SUCCESS METRICS

**Technical:**
- Recommendation latency: < 15 seconds
- API uptime: 99.9%
- Matching accuracy: > 85% (HR expert validation)

**Business:**
- User satisfaction: > 4.0/5.0
- Match acceptance rate: > 60%
- Daily active users: Steadily growing

**Operational:**
- Test coverage: > 80%
- Deployment success: 100%
- Security incidents: 0

---

## 📚 DOCUMENTATION LINKS

| Document | Purpose |
|----------|---------|
| `ARCHITECTURE.md` | Detailed architecture breakdown, component descriptions |
| `DATA_FLOW.md` | Visual data flows, dependency graphs, integration patterns |
| `TECHNOLOGY_STACK.md` | Tech choices, configurations, GPU optimization details |
| `IMPLEMENTATION_CHECKLIST.md` | Week-by-week roadmap, testing strategy, deployment guide |
| `ARCHITECTURE_SUMMARY.md` | This file - quick visual reference |

---

**Ready to implement? Start with Phase 1 MVP (Week 1-4) following the IMPLEMENTATION_CHECKLIST.md**


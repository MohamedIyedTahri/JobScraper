# Module Interaction & Data Flow Documentation

## 1. COMPONENT INTERACTION DIAGRAM

```
┌───────────────────────────────────────────────────────────────────────────┐
│                            EXTERNAL SOURCES                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐             │
│  │ LinkedIn │  │ Indeed   │  │ Glassdoor│  │ Training     │             │
│  │ API      │  │ API      │  │ API      │  │ Platforms    │             │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────┬───────┘             │
└───────┼─────────────┼─────────────┼─────────────────┼────────────────────┘
        │             │             │                 │
        └─────────────┴─────────────┴─────────────────┘
                      │
    ┌─────────────────▼────────────────────┐
    │   data-ingestion/scrapers/           │
    │   ├─ linkedin_scraper.py             │
    │   ├─ indeed_scraper.py               │
    │   ├─ glassdoor_scraper.py            │
    │   └─ training_scraper.py             │
    │                                      │
    │   RESPONSIBILITIES:                  │
    │   • Fetch raw data                   │
    │   • Rate limiting                    │
    │   • Deduplication (quick check)      │
    └─────────────┬──────────────────────┘
                  │
    ┌─────────────▼──────────────────────┐
    │   data-processing/                  │
    │   ├─ text_cleaning.py               │
    │   ├─ cv_parser.py                   │
    │   ├─ skill_extractor.py             │
    │   └─ taxonomy_builder.py            │
    │                                     │
    │   RESPONSIBILITIES:                 │
    │   • Parse & clean text              │
    │   • Extract entities (NER)          │
    │   • Normalize skills               │
    │   • Link to taxonomy               │
    └─────────────┬──────────────────────┘
                  │
    ┌─────────────▼──────────────────────┐
    │   embedding-service/                │
    │   ├─ embedder.py                    │
    │   ├─ batch_processor.py             │
    │   ├─ gpu_manager.py                 │
    │   └─ cache_manager.py               │
    │                                     │
    │   RESPONSIBILITIES:                 │
    │   • Generate embeddings             │
    │   • GPU resource mgmt               │
    │   • Cache hit/miss optimization     │
    │   • Batch processing                │
    └─────────────┬──────────────────────┘
                  │
    ┌─────────────▼──────────────────────┐
    │   database/                         │
    │   ├─ postgres_client.py             │
    │   ├─ vector_db_client.py            │
    │   ├─ file_storage_client.py         │
    │   └─ models/                        │
    │                                     │
    │   STORAGE:                          │
    │   • Structured data (PostgreSQL)    │
    │   • Embeddings (Milvus)             │
    │   • Files (MinIO)                   │
    │   • Cache (Redis)                   │
    └──┬──────────────────────┬──────────┘
       │                      │
       │                ┌─────▼──────────┐
       │                │ matching-engine│
       │                ├─ similarity.py │
       │                ├─ ranker.py     │
       │                ├─ explainer.py  │
       │                └─ filters.py    │
       │                                 │
       │                RESPONSIBILITIES:│
       │                • Compute scores │
       │                • Rank matches   │
       │                • Filter results │
       │                • Explain why    │
       │                                 │
       │         ┌───────────┬───────────┘
       │         │           │
    ┌──▼─────────▼──┐   ┌────▼──────────┐
    │ Recommendations│   │ LLM Service   │
    │ (Top-N jobs)   │   │ (Optional)    │
    │ (Training)     │   │ • Ollama      │
    │                │   │ • Mistral 7B  │
    └────────┬───────┘   │ • Llama 2     │
             │           └───────┬───────┘
             │                   │
             └─────────┬─────────┘
                       │
    ┌──────────────────▼────────────────────┐
    │   api/ (FastAPI)                      │
    │   ├─ /cv/upload                       │
    │   ├─ /recommendations/{cv_id}         │
    │   ├─ /jobs                            │
    │   ├─ /training/suggest                │
    │   ├─ /feedback/{rec_id}               │
    │   └─ /market-insights                 │
    │                                       │
    │   RESPONSIBILITIES:                   │
    │   • Request validation                │
    │   • Response formatting               │
    │   • Authentication                    │
    │   • Error handling                    │
    └──────────────────┬─────────────────────┘
                       │
         ┌─────────────┴──────────────┐
         │                            │
    ┌────▼─────────────┐    ┌────────▼────────┐
    │  Frontend        │    │  Scheduler      │
    │  (React)         │    │  (Celery)       │
    │  • Dashboard     │    │  • Scraping     │
    │  • Upload UI     │    │  • Re-embedding │
    │  • Results Viz   │    │  • Cleanup      │
    │  • Analytics     │    │  • Updates      │
    └──────────────────┘    └─────────────────┘
```

---

## 2. DATA FLOW DETAILED EXAMPLES

### **Data Flow A: New Job Posting Ingestion**

```
TIMELINE: Every day at 2:00 AM (via Scheduler)

Step 1: TRIGGERING
┌─────────────────────────────┐
│ Celery Beat (Scheduler)     │
│ scheduled_job_scrape task   │
└────────────┬────────────────┘
             │
Step 2: FETCHING
             ▼
┌─────────────────────────────┐
│ indeed_scraper.py           │
│ • Fetch last 24h jobs       │
│ • Handle pagination         │
│ • Respect rate limits       │
│ Raw output: [{url, title,   │
│   company, description}]    │
└────────────┬────────────────┘
             │
Step 3: VALIDATION
             ▼
┌─────────────────────────────┐
│ data-processing/validators  │
│ • Check MD5 hash (dedup)    │
│ • Validate JSON schema      │
│ • Remove malformed entries  │
└────────────┬────────────────┘
             │
Step 4: PARSING & ENRICHMENT
             ▼
┌─────────────────────────────┐
│ data-processing/            │
│ • text_cleaning.py          │
│   - Remove HTML             │
│   - Normalize whitespace    │
│ • skill_extractor.py        │
│   - Run spaCy NER model     │
│   - Extract skills array    │
│ • Link to taxonomy          │
│ Output: Clean structured    │
│   job object + skills array │
└────────────┬────────────────┘
             │
Step 5: EMBEDDING GENERATION
             ▼
┌─────────────────────────────┐
│ embedding-service/          │
│ • Check cache (Redis)       │
│ • Batch 1000 jobs           │
│ • Load model to GPU         │
│ • Generate embeddings       │
│ • Cache new embeddings      │
│ Output: [embedding_id,      │
│   embedding_vector]         │
└────────────┬────────────────┘
             │
Step 6: STORAGE
             ▼
         ┌───┴───┐
         │       │
         ▼       ▼
    ┌────────┐ ┌──────────────┐
    │PostgreS│ │ Milvus       │
    │QL      │ │ (Vector DB)  │
    ├────────┤ ├──────────────┤
    │job {   │ │embedding_id  │
    │ id,    │ │vector        │
    │ title, │ │metadata      │
    │ company │ │{job_id,     │
    │ desc,  │ │skill_ids}    │
    │ skills │ │              │
    │}      │ └──────────────┘
    └────────┘
         │
Step 7: CACHE INVALIDATION
         ▼
┌─────────────────────────────┐
│ Redis: Clear/Update         │
│ • Top-100 matches per skill │
│ • Top jobs globally         │
│ • Analytics cache           │
└────────────┬────────────────┘
             │
Step 8: NOTIFICATION
             ▼
┌─────────────────────────────┐
│ Notify API that new jobs    │
│ are available for search    │
└─────────────────────────────┘
```

---

### **Data Flow B: CV Upload & Recommendation Generation**

```
TIMELINE: User action (milliseconds to seconds)

Step 1: FILE UPLOAD
┌─────────────────────────────┐
│ Frontend (React)            │
│ • Drag-drop CV file         │
│ • Validate file type        │
│ • Show upload progress      │
└────────────┬────────────────┘
             │
Step 2: API RECEIVES FILE
             ▼
┌─────────────────────────────┐
│ api/routes/cv_routes.py     │
│ POST /cv/upload             │
│ • Auth check                │
│ • File size validation      │
│ • MIME type validation      │
│ • Virus scan (ClamAV)       │
└────────────┬────────────────┘
             │
Step 3: FILE STORAGE
             ▼
┌─────────────────────────────┐
│ MinIO (S3-compatible)       │
│ • Generate unique path      │
│ • Store encrypted file      │
│ • Return file_id            │
│ • Create audit log          │
└────────────┬────────────────┘
             │
Step 4: CV PARSING
             ▼
┌─────────────────────────────┐
│ data-processing/cv_parser.py│
│ • Detect file format (PDF)  │
│ • Extract text              │
│ • Identify sections:        │
│   - Experience              │
│   - Education               │
│   - Skills                  │
│   - Certifications          │
│ Output: structured CV JSON  │
└────────────┬────────────────┘
             │
Step 5: SKILL EXTRACTION & NORMALIZATION
             ▼
┌─────────────────────────────┐
│ data-processing/            │
│ skill_extractor.py          │
│ • Run NER model             │
│ • Extract skill entities    │
│ • Map to taxonomy           │
│ • Calculate experience level│
│ Output: {skills: [name,     │
│   category, level, years]}  │
└────────────┬────────────────┘
             │
Step 6: STORE IN PostgreSQL
             ▼
┌─────────────────────────────┐
│ INSERT INTO cv_candidates   │
│ {                           │
│   user_id: "uuid",          │
│   file_path: "s3://...",    │
│   extracted_data: {         │
│     experience: [...],      │
│     education: [...],       │
│     skills: [...]           │
│   },                        │
│   skill_profile: {...}      │
│ }                           │
│ RETURN: cv_id               │
└────────────┬────────────────┘
             │
Step 7: GENERATE CV EMBEDDING
             ▼
┌─────────────────────────────┐
│ embedding-service/          │
│ • Concatenate CV text       │
│ • Check cache               │
│ • Generate full embedding   │
│ • Generate skill embeddings │
│ • Cache locally             │
│ Output: [cv_embedding_id,   │
│   vector]                   │
└────────────┬────────────────┘
             │
Step 8: VECTOR SEARCH
             ▼
┌─────────────────────────────┐
│ Milvus (Vector Database)    │
│ • Query by embedding        │
│ • ANN (approximate nearest) │
│ • TOP-500 candidates        │
│ • Return [job_id, score]    │
│ latency: ~50-200ms          │
└────────────┬────────────────┘
             │
Step 9: HYBRID RANKING
             ▼
┌─────────────────────────────┐
│ matching-engine/            │
│ hybrid_ranker.py            │
│ For each of TOP-500:        │
│  • Semantic score (0.9)     │
│  • Skill match score (0.8)  │
│  • Exp level score (0.75)   │
│  • Location score (0.6)     │
│ Combined = weighted avg     │
│ Re-rank by combined score   │
│ SELECT TOP-50               │
│ latency: ~100-500ms         │
└────────────┬────────────────┘
             │
Step 10: FILTERING & CONSTRAINTS
             ▼
┌─────────────────────────────┐
│ matching-engine/filter_      │
│ engine.py                   │
│ Apply user preferences:     │
│  • Min match score > 0.6    │
│  • Experience range         │
│  • Location (if specified)  │
│  • Salary range             │
│ OUTPUT: TOP-25 jobs         │
└────────────┬────────────────┘
             │
Step 11: GENERATE EXPLANATIONS (Optional)
             ▼
┌─────────────────────────────┐
│ llm-service/                │
│ explanation_generator.py    │
│ For each of TOP-5:          │
│ • Call Ollama + Mistral     │
│   "Why is this job          │
│    suitable for CV owner?"  │
│ • Generate skill gaps       │
│ • Suggest training          │
│ latency: ~2-5s per match    │
│                             │
│ (Can be async/background)   │
└────────────┬────────────────┘
             │
Step 12: STORE RECOMMENDATIONS
             ▼
┌─────────────────────────────┐
│ INSERT INTO recommendations │
│ {                           │
│   candidate_id: "uuid",     │
│   job_id: "uuid",           │
│   match_score: 0.87,        │
│   match_explanation: "...", │
│   skill_gaps: [...]         │
│   generated_at: NOW()       │
│ }                           │
└────────────┬────────────────┘
             │
Step 13: CACHE FOR UI
             ▼
┌─────────────────────────────┐
│ Redis: Cache recommendations│
│ KEY: cv:{cv_id}:recs       │
│ TTL: 24 hours              │
└────────────┬────────────────┘
             │
Step 14: RETURN TO USER
             ▼
┌─────────────────────────────┐
│ API Response (JSON)         │
│ {                           │
│   cv_id: "uuid",            │
│   recommendations: [{       │
│     job_id: "uuid",         │
│     title: "...",           │
│     company: "...",         │
│     match_score: 0.87,      │
│     explanation: "...",     │
│     skill_gaps: [...]       │
│   }],                       │
│   generated_at: "ISO8601"   │
│ }                           │
│ latency: ~5-15 seconds      │
│ (depending on LLM use)      │
└────────────┬────────────────┘
             │
Step 15: FRONTEND RENDERING
             ▼
┌─────────────────────────────┐
│ React Dashboard             │
│ • Display TOP-25 cards      │
│ • Show match scores         │
│ • Show explanations         │
│ • Show skill gaps           │
│ • Filter/sort options       │
│ • Save/share recommendations│
└─────────────────────────────┘
```

---

## 3. INTER-MODULE COMMUNICATION PATTERNS

### **Pattern 1: Synchronous Request-Response (CV Upload)**
```
Frontend
    │ POST /cv/upload [form-data]
    ▼
API (cv_routes.py)
    │ validate & store
    ▼
Database + File Storage
    │ return cv_id
    ▼
API
    │ return cv_id + status
    ▼
Frontend
```

### **Pattern 2: Asynchronous Task Queue (Daily Scraping)**
```
Scheduler (Celery Beat)
    │ trigger job_scrape task
    ▼
Celery Worker
    │ scraper.py → data_processing → embedding_service
    ▼
Database
    │ store results
    ▼
Redis Cache
    │ invalidate old caches
    ▼
Scheduler logs completion
```

### **Pattern 3: Event-Driven (Feedback Loop)**
```
User clicks "Liked this job"
    │
API (feedback_routes.py)
    │ store feedback
    ▼
PostgreSQL (recommendations table)
    │ flag feedback
    ▼
Background Job (Optional ML Retraining)
    │ aggregate feedback weekly
    ▼
Model Fine-tuning Pipeline
    │ adjust weights
    ▼
Deploy updated model
```

---

## 4. DEPENDENCY GRAPH

```
Layer 1 (Data Sources)
└── LinkedIn API, Indeed API, Glassdoor API, Training Platforms

Layer 2 (Ingestion & Parsing)
├── depends on: Layer 1
└── scrapers, text_cleaning, cv_parser

Layer 3 (NLP & Skill Extraction)
├── depends on: Layer 2
└── skill_extractor, taxonomy_builder, spaCy models

Layer 4 (Embedding & Vectorization)
├── depends on: Layer 3 + GPU resources
├── embedding_service (Sentence-Transformers)
├── gpu_manager
└── cache_manager

Layer 5 (Storage)
├── depends on: Layer 4
├── PostgreSQL (structured data)
├── Milvus (embeddings)
├── MinIO (files)
└── Redis (cache)

Layer 6 (Matching & Ranking)
├── depends on: Layer 5
├── similarity_engine
├── hybrid_ranker
└── filter_engine

Layer 7 (Optional Intelligence)
├── depends on: Layer 6
└── llm_service (Ollama)

Layer 8 (API & Orchestration)
├── depends on: Layer 6 + Layer 7 (optional)
├── FastAPI routes
├── scheduler (Celery)
└── middleware (auth, logging)

Layer 9 (Frontend)
├── depends on: Layer 8
└── React dashboard
```

---

## 5. CONFIGURATION & ENVIRONMENT VARIABLES

```ini
# .env.example

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Database
POSTGRES_URL=postgresql://user:pass@localhost:5432/cv_jobs
REDIS_URL=redis://localhost:6379
MILVUS_URL=http://localhost:19530
MINIO_URL=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# LLM (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral
OLLAMA_ENABLED=true

# Scraper Configuration
SCRAPER_RATE_LIMIT=1  # requests per second
SCRAPER_TIMEOUT=30    # seconds
INDEED_API_KEY=xxx
LINKEDIN_API_KEY=xxx

# Embedding Service
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
BATCH_SIZE=128
GPU_DEVICE=cuda:0
QUANTIZATION_ENABLED=true

# Storage
FILE_UPLOAD_MAX_SIZE=10485760  # 10MB in bytes
CV_RETENTION_DAYS=365

# Security
JWT_SECRET=your-secret-key
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

---

## 6. ERROR HANDLING & RECOVERY

### **Scraper Failure**
```
FAILURE: LinkedIn scraper timeout
    │
    ▼
Catch in try-except
    │
    ▼
Log error to PostgreSQL (audit_logs)
    │
    ▼
Retry logic: exponential backoff (3 attempts)
    │
    ├─ If success: continue
    └─ If all fail: alert admin, use cached data
```

### **GPU Out-of-Memory**
```
FAILURE: Batch size too large for GPU
    │
    ▼
Catch CUDA OOM error
    │
    ▼
Reduce batch size by 50%
    │
    ▼
Retry embedding generation
```

### **Database Connection Lost**
```
FAILURE: PostgreSQL connection timeout
    │
    ▼
Connection pool exhaust check
    │
    ├─ If pool exhausted: wait for connection release
    ├─ If connection error: attempt reconnect (3x)
    └─ If all fail: queue task in Redis, retry later
```

---

## 7. PERFORMANCE CHARACTERISTICS

| Operation | Latency | Throughput | Notes |
|-----------|---------|-----------|-------|
| CV Upload & Parse | 2-5s | - | Depends on CV size |
| Skill Extraction | 1-3s | - | NER model inference |
| Embedding Generation (1 CV) | 50-200ms | - | GPU-accelerated |
| Vector Search (Milvus) | 50-500ms | 1000s/sec | ANN index |
| Hybrid Ranking (TOP-500) | 100-500ms | - | CPU + memory bound |
| LLM Explanation (per job) | 2-5s | - | Only for top-5 |
| **Total Recommendation** | **5-20s** | - | Without LLM: ~3-5s |

---

## 8. SCALE CONSIDERATIONS

| Metric | Small | Medium | Large |
|--------|-------|--------|-------|
| Job Postings | 10K | 100K | 1M+ |
| CVs/Month | 100 | 1000 | 10K+ |
| Concurrent Users | 10 | 100 | 1000+ |
| Database Size | 10GB | 100GB | 1TB+ |
| GPU VRAM Needed | 4GB | 8GB | 16GB+ |
| Embedding Cache (Redis) | 1GB | 10GB | 100GB+ |

**Scaling Strategy:**
- Small → Single machine (docker-compose)
- Medium → Kubernetes (1-3 nodes)
- Large → Distributed Kubernetes (5-10 nodes) + sharded Milvus


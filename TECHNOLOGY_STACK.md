# Technology Stack & Implementation Guide

## 1. TECHNOLOGY RECOMMENDATIONS BY COMPONENT

### **A. DATA INGESTION & SCRAPING**

#### Primary Technologies:
- **Scrapy** → Production-grade web scraping framework
  - Advantages: Async, built-in rate limiting, middleware support
  - Use for: LinkedIn, Indeed, Glassdoor crawlers
  
- **Selenium** → Browser automation for JavaScript-heavy sites
  - Advantages: Full browser emulation, handles dynamic content
  - Use for: LinkedIn (requires login), job sites with infinite scroll
  
- **httpx/aiohttp** → Async HTTP client
  - Advantages: Fast, async-native
  - Use for: API calls to Indeed, Stack Overflow APIs
  
- **BeautifulSoup4** → HTML parsing
  - Advantages: Intuitive, robust parsing
  - Use for: Quick HTML extraction from scraped content

#### Configuration Best Practices:
```
Scrapy Settings:
├─ USER_AGENT: Rotate realistic user agents
├─ DOWNLOAD_DELAY: 2-3 seconds (respect robots.txt)
├─ CONCURRENT_REQUESTS: 16-32 (depends on target)
├─ RETRY_TIMES: 3 with exponential backoff
├─ COOKIES_ENABLED: False (avoid tracking)
└─ MIDDLEWARE: Use RandomUserAgentMiddleware
```

#### Legal/Ethical Considerations:
- ✅ Check `robots.txt` before scraping
- ✅ Use official APIs where available
- ✅ Set appropriate User-Agent headers
- ✅ Respect Retry-After headers
- ✅ Don't overload servers (rate limiting)
- ✅ Review Terms of Service
- ✅ Cache results to minimize repeated requests

---

### **B. TEXT PROCESSING & NLP**

#### Tier 1: General Text Processing
- **spaCy 3.x**
  - Components: Tokenization, NER, POS tagging, lemmatization
  - Pre-trained models: `en_core_web_lg` (best), `en_core_web_sm` (fast)
  - GPU acceleration: ✅ Supports CUDA
  - Use for: Main skill extraction pipeline
  
- **NLTK**
  - Components: Stopword removal, stemming, sentence segmentation
  - Use for: Lightweight text preprocessing

- **TextBlob**
  - Components: Sentiment analysis, noun phrase extraction
  - Use for: Language detection (multilingual CVs)

#### Tier 2: Advanced NLP
- **Hugging Face Transformers**
  - Components: Pre-trained BERT, RoBERTa, DistilBERT models
  - Use cases:
    - Fine-tuned NER for skill extraction
    - Text classification (job category prediction)
    - Semantic similarity
  - Model size: DistilBERT (66M params) best for local GPU
  
- **Sentence-Transformers** (SBERT)
  - Purpose: Generate embeddings for semantic matching
  - Models:
    - `all-MiniLM-L6-v2`: 22M params, ultra-fast
    - `all-mpnet-base-v2`: 109M params, highest quality
    - `multi-qa-MiniLM-L6-cos-v1`: Fine-tuned for QA
  - GPU memory: ~300-500MB (fits any GPU)

#### Tier 3: Document Parsing
- **PyPDF2** or **pdfplumber**
  - Purpose: Extract text from PDF CVs
  - pdfplumber better for complex layouts
  
- **python-docx**
  - Purpose: Extract text from .docx files
  
- **Pydantic**
  - Purpose: Validate and serialize extracted CV data
  - Schema validation, auto-documentation

#### Skill Taxonomy Management
```python
# Taxonomy Structure (JSON/Database)
{
  "skill_id": "python-001",
  "name": "Python",
  "category": "programming-language",
  "parent_skill_id": "language",
  "aliases": ["python3", "python 3.8", "py3"],
  "keywords": ["python", "py", "django", "flask", "numpy"],
  "frequency": 450,  # market demand metric
  "market_trend": "stable",
  "related_skills": ["django", "fastapi", "sql"]
}
```

---

### **C. EMBEDDING & VECTORIZATION**

#### Sentence-Transformers Architecture
```python
# Model Architecture
Input Text
    ↓
[Tokenizer] → Token IDs
    ↓
[BERT Encoder] → Contextual embeddings
    ↓
[Mean Pooling] → Fixed-size vector (384-1024 dims)
    ↓
[Optional: Optional Projection] → Final embedding
    ↓
Output: 384-1024 dimensional vector
```

#### GPU Optimization Strategies

**Strategy 1: Mixed Precision (FP16)**
```
Benefit: 2x faster, ~1/2 memory
Implementation:
├─ Enable with torch.cuda.amp
├─ Forward pass in FP16
├─ Backward pass scales loss
└─ Update parameters in FP32
```

**Strategy 2: Model Quantization**
```
Benefit: 4x smaller model, 2-3x faster
Options:
├─ INT8 quantization (ONNX)
├─ INT4 quantization (for inference only)
└─ Distillation (train smaller model)
```

**Strategy 3: Batch Processing**
```
GPU VRAM Optimization for RTX 4060/1660Ti/1650Ti:
├─ RTX 4060 (8GB) → Batch size 64-128
├─ RTX 1660Ti (6GB) → Batch size 48-96
└─ RTX 1650Ti (4GB) → Batch size 32-64
```

**Strategy 4: Flash Attention**
```
Library: flash-attn
Benefit: O(N) complexity instead of O(N²)
Impact: Process longer texts efficiently
```

#### Embedding Caching
```
Levels:
├─ L1: In-memory (Python dict) for current batch
├─ L2: Redis (persistent cache, shared across workers)
├─ L3: Database (permanent storage + search index)
├─ L4: GPU cache (model weights in VRAM)

Key: SHA256(text)
TTL:
├─ Job embeddings: 1 week (data changes slowly)
├─ CV embeddings: 30 days (user-specific)
└─ Skill embeddings: 30 days (taxonomy updates)
```

---

### **D. VECTOR DATABASE (SIMILARITY SEARCH)**

#### Milvus vs. Weaviate vs. Chroma

| Feature | Milvus | Weaviate | Chroma |
|---------|--------|----------|--------|
| **Scalability** | Distributed (sharding) | Good | Single node |
| **Speed** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **API** | REST, gRPC | GraphQL, REST | REST, Python |
| **Filters** | Range, scalar | Structured | Basic |
| **Memory** | Efficient | Moderate | High |
| **Cloud** | Self-hosted or Zilliz | Self-hosted or Weaviate Cloud | Self-hosted or Chroma Cloud |
| **Best For** | Large-scale (1M+ vectors) | General use | Prototyping |

#### Recommendation:
- **Development/MVP:** Chroma (simple setup)
- **Production (Small-Medium):** Weaviate (good balance)
- **Production (Large Scale):** Milvus (distributed, scalable)

#### Index Configuration for Milvus
```python
# Index Strategy for Different Use Cases

# Case 1: Accuracy-First (smaller dataset ~100K jobs)
{
  "metric_type": "COSINE",
  "index_type": "HNSW",
  "params": {
    "M": 30,  # graph connectivity
    "efConstruction": 500,  # construction effort
    "ef": 500  # search effort
  }
  # Search time: 10-50ms
  # Accuracy: 99%
}

# Case 2: Speed-First (large dataset ~1M jobs)
{
  "metric_type": "COSINE",
  "index_type": "IVF_FLAT",
  "params": {
    "nlist": 1024,  # cluster count
    "nprobe": 32  # clusters to search
  }
  # Search time: 50-200ms
  # Accuracy: 95%
}
```

---

### **E. RELATIONAL DATABASE (PostgreSQL)**

#### Schema Optimization
```sql
-- Indexes
CREATE INDEX idx_jobs_skills ON jobs USING GIN(skills);
CREATE INDEX idx_cv_skills ON cv_candidates USING GIN(skill_profile);
CREATE INDEX idx_recommendations_score ON recommendations(match_score DESC);

-- Materialized View for fast reporting
CREATE MATERIALIZED VIEW top_skills_by_month AS
SELECT
  DATE_TRUNC('month', job.scraped_date) as month,
  skill,
  COUNT(*) as frequency
FROM jobs, unnest(jobs.skills) as skill
GROUP BY month, skill
ORDER BY month DESC, frequency DESC;

-- Partitioning for large tables
CREATE TABLE jobs_partitioned (
  id UUID,
  title TEXT,
  scraped_date TIMESTAMP
) PARTITION BY RANGE (EXTRACT(YEAR FROM scraped_date));

CREATE TABLE jobs_2024 PARTITION OF jobs_partitioned
  FOR VALUES FROM (2024) TO (2025);
```

#### Connection Pooling
```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    'postgresql://user:pass@localhost/cv_jobs',
    poolclass=QueuePool,
    pool_size=20,           # connections in pool
    max_overflow=10,        # extra connections allowed
    pool_recycle=3600,      # recycle every hour
    echo_pool=True          # log pool activity
)
```

---

### **F. FILE STORAGE (MinIO/S3)**

#### Bucket Structure
```
s3://
├── cv-uploads/
│   ├── {user_id}/
│   │   ├── {timestamp}/
│   │   │   ├── original.pdf
│   │   │   ├── original.txt (extracted text)
│   │   │   └── metadata.json
│   │   └── ...
│   └── ...
│
├── job-scrapes/
│   ├── indeed/
│   │   ├── 2024-12-05/
│   │   │   ├── jobs_raw.jsonl
│   │   │   ├── jobs_processed.jsonl
│   │   │   └── metadata.json
│   │   └── ...
│   └── ...
│
└── embeddings/
    ├── models/
    │   ├── all-MiniLM-L6-v2/
    │   │   ├── config.json
    │   │   └── model.bin
    │   └── ...
    └── cache/  # Backup embeddings
```

#### Lifecycle Policy
```json
{
  "Rules": [
    {
      "ID": "delete-old-cvs",
      "Filter": {"Prefix": "cv-uploads/"},
      "Expiration": {"Days": 365},
      "Status": "Enabled"
    },
    {
      "ID": "archive-old-scrapes",
      "Filter": {"Prefix": "job-scrapes/"},
      "Transitions": [
        {
          "Days": 90,
          "StorageClass": "GLACIER"  // Compress to cheaper storage
        }
      ],
      "Status": "Enabled"
    }
  ]
}
```

---

### **G. MESSAGE QUEUE & TASK SCHEDULER**

#### Celery + Redis Architecture
```python
# Broker: Redis
# Result Backend: PostgreSQL (or Redis)

# Task Priority Queues
CELERY_TASK_ROUTES = {
    'tasks.scrape_jobs': {'queue': 'scraping'},
    'tasks.embed_cv': {'queue': 'embedding'},
    'tasks.generate_recommendations': {'queue': 'recommendations'},
}

# Rate Limits
CELERY_TASK_DEFAULT_RATE_LIMIT = '100/m'  # 100 tasks per minute

# Task Scheduling (Celery Beat)
from celery.schedules import crontab

app.conf.beat_schedule = {
    'scrape-jobs-daily': {
        'task': 'tasks.scrape_jobs',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
        'options': {'queue': 'scraping', 'priority': 10}
    },
    'rebuild-embeddings-weekly': {
        'task': 'tasks.rebuild_embeddings',
        'schedule': crontab(day_of_week=0, hour=3),  # Sunday 3 AM
        'options': {'queue': 'embedding', 'priority': 5}
    },
    'cleanup-old-data-monthly': {
        'task': 'tasks.cleanup_old_data',
        'schedule': crontab(day_of_month=1, hour=4),  # 1st at 4 AM
        'options': {'queue': 'maintenance', 'priority': 1}
    }
}
```

#### Workers Configuration
```bash
# Start workers for different queues
celery -A app worker -Q scraping --concurrency=4 --loglevel=info
celery -A app worker -Q embedding --concurrency=1 -l info
celery -A app worker -Q recommendations --concurrency=4 -l info
celery -A app worker -Q maintenance --concurrency=1 -l info
```

---

### **H. API FRAMEWORK (FastAPI)**

#### Project Structure
```python
# main.py
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.util import get_remote_address

app = FastAPI(
    title="CV-Job Recommendation API",
    version="1.0.0",
    docs_url="/api/docs"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate Limiting
@app.on_event("startup")
async def startup():
    await FastAPILimiter.init(redis)

# Include Routers
from api.routes import cv_routes, job_routes, recommendation_routes

app.include_router(cv_routes.router, prefix="/api/v1/cv")
app.include_router(job_routes.router, prefix="/api/v1/jobs")
app.include_router(recommendation_routes.router, prefix="/api/v1/recommendations")
```

#### Key Endpoints
```python
# 1. CV Operations
POST   /api/v1/cv/upload
GET    /api/v1/cv/{cv_id}
DELETE /api/v1/cv/{cv_id}
GET    /api/v1/cv/{cv_id}/parsed-data

# 2. Job Operations
GET    /api/v1/jobs?page=1&limit=50
GET    /api/v1/jobs/{job_id}
GET    /api/v1/jobs/search?q=python

# 3. Recommendations
POST   /api/v1/recommendations/generate
GET    /api/v1/recommendations/{cv_id}
POST   /api/v1/recommendations/{rec_id}/feedback

# 4. Insights
GET    /api/v1/market-insights/trending-skills
GET    /api/v1/market-insights/salary-trends
GET    /api/v1/market-insights/skill-demand

# 5. Admin
GET    /api/v1/admin/stats
POST   /api/v1/admin/trigger-scrape
GET    /api/v1/admin/queue-status
```

---

### **I. FRONTEND (React + TypeScript)**

#### Tech Stack
```json
{
  "runtime": "Node.js 18+",
  "framework": "React 18",
  "language": "TypeScript 5",
  "styling": "Tailwind CSS 3",
  "state-management": "TanStack Query (React Query)",
  "http-client": "axios",
  "form-handling": "react-hook-form",
  "charts": "Recharts or Chart.js",
  "ui-components": "shadcn/ui or Headless UI",
  "build-tool": "Vite",
  "testing": "Vitest + React Testing Library"
}
```

#### Key Components
```tsx
// Components Structure
src/components/
├── CVUploader.tsx          // Drag-drop upload
├── RecommendationCard.tsx  // Job card + match info
├── SkillMatcher.tsx        // Skill comparison UI
├── FilterPanel.tsx         // Filter & sort
├── Dashboard.tsx           // Main layout
├── MarketInsights.tsx      // Trending skills, salary
└── Analytics.tsx           // User analytics

src/services/
├── api.ts                  // Axios instance + endpoints
├── cv.service.ts
├── jobs.service.ts
└── recommendations.service.ts

src/hooks/
├── useCVUpload.ts
├── useRecommendations.ts
└── useMarketData.ts
```

#### Performance Optimization
```tsx
// Code Splitting
const CVUploader = lazy(() => import('./CVUploader'));
const Dashboard = lazy(() => import('./Dashboard'));

// Memoization
const RecommendationCard = memo(({ job, score }) => (...))

// Virtual Scrolling for large lists
import { FixedSizeList } from 'react-window';

// Image Optimization
import { Image } from 'next/image';  // or similar solution

// Lazy Loading Images
<img loading="lazy" src={...} />
```

---

### **J. LLM SERVICE (Ollama Integration)**

#### Model Selection for Local GPU

| Model | Size | VRAM | Speed | Quality |
|-------|------|------|-------|---------|
| Mistral 7B | 7B params | 4-6GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Llama 2 7B | 7B params | 4-6GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Neural Chat 7B | 7B params | 4-6GB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Orca 2 7B | 7B params | 4-6GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

#### Integration Pattern
```python
# llm_service/ollama_client.py

class OllamaClient:
    def __init__(self, base_url="http://localhost:11434"):
        self.base_url = base_url
        self.model = "mistral"
    
    def generate_explanation(self, cv_skills, job_requirements):
        prompt = f"""
        Given:
        - Candidate skills: {cv_skills}
        - Job requirements: {job_requirements}
        
        Generate a concise explanation (2-3 sentences) of why this is a good match.
        Highlight matching skills.
        """
        
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.3,
                "top_p": 0.9,
                "num_predict": 150
            }
        )
        
        return response.json()['response'].strip()

# Usage
llm = OllamaClient()
explanation = llm.generate_explanation(
    cv_skills=["Python", "Django", "PostgreSQL"],
    job_requirements=["Python", "FastAPI", "SQL"]
)
```

#### Prompt Templates
```python
# llm_service/prompt_templates.py

TEMPLATES = {
    "match_explanation": """
    CV Skills: {cv_skills}
    Job Requirements: {job_requirements}
    
    Explain (2 sentences) why this candidate matches this role.
    Focus on overlapping skills.
    """,
    
    "skill_gap_analysis": """
    CV Skills: {cv_skills}
    Job Requirements: {job_requirements}
    
    Identify 3 key skill gaps and suggest learning resources.
    """,
    
    "interview_prep": """
    Role: {job_title}
    Company: {company}
    Candidate Skills: {cv_skills}
    
    Generate 3 common interview questions for this role.
    """,
    
    "career_path": """
    Current Skills: {current_skills}
    Target Role: {target_role}
    
    Suggest a learning path (max 3 steps) to reach this role.
    """
}
```

---

## 2. DEVELOPMENT ENVIRONMENT SETUP

### **Local Development (Docker Compose)**

```yaml
version: '3.8'

services:
  # API
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - POSTGRES_URL=postgresql://postgres:password@postgres:5432/cv_jobs
      - REDIS_URL=redis://redis:6379
      - MILVUS_URL=http://milvus:19530
      - OLLAMA_BASE_URL=http://ollama:11434
    depends_on:
      - postgres
      - redis
      - milvus
      - ollama
    volumes:
      - ./api:/app/api
    command: uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

  # PostgreSQL
  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=cv_jobs
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  # Redis
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  # Milvus Vector DB
  milvus:
    image: milvusdb/milvus:v0.18.0
    environment:
      - ETCD_ENDPOINTS=etcd:2379
      - COMMON_STORAGETYPE=local
    ports:
      - "19530:19530"
    depends_on:
      - etcd
    volumes:
      - milvus_data:/var/lib/milvus

  # Etcd (for Milvus)
  etcd:
    image: quay.io/coreos/etcd:v3.5.5
    environment:
      - ETCD_AUTO_COMPACTION_MODE=revision
      - ETCD_AUTO_COMPACTION_RETENTION=1000
    volumes:
      - etcd_data:/etcd

  # Ollama (Local LLM)
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_MODELS=/root/.ollama/models
    # GPU support
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # Celery Worker
  celery:
    build: .
    command: celery -A app.celery worker -Q scraping,embedding,recommendations -l info
    environment:
      - REDIS_URL=redis://redis:6379
      - POSTGRES_URL=postgresql://postgres:password@postgres:5432/cv_jobs
    depends_on:
      - redis
      - postgres
    volumes:
      - ./app:/app

  # Frontend
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - REACT_APP_API_URL=http://localhost:8000
    command: npm start
    volumes:
      - ./frontend/src:/app/src

volumes:
  postgres_data:
  redis_data:
  milvus_data:
  etcd_data:
  ollama_data:
```

---

## 3. GPU OPTIMIZATION CHECKLIST

### **Pre-deployment Verification**

- [ ] GPU Driver installed: `nvidia-smi`
- [ ] CUDA 11.8+ available: `nvcc --version`
- [ ] cuDNN 8.6+ installed
- [ ] PyTorch with CUDA support: `python -c "import torch; print(torch.cuda.is_available())"`
- [ ] Test GPU memory: `python -c "import torch; print(torch.cuda.get_device_properties(0).total_memory / 1e9)"`

### **GPU Memory Management**

```python
import torch
import gc

def clear_gpu_memory():
    torch.cuda.empty_cache()
    gc.collect()

def get_gpu_stats():
    device = torch.device('cuda')
    allocated = torch.cuda.memory_allocated(device) / 1e9
    reserved = torch.cuda.memory_reserved(device) / 1e9
    total = torch.cuda.get_device_properties(device).total_memory / 1e9
    
    return {
        'allocated_gb': allocated,
        'reserved_gb': reserved,
        'total_gb': total,
        'free_gb': reserved - allocated
    }

# Monitor during training
print(get_gpu_stats())  # {'allocated_gb': 6.2, 'reserved_gb': 7.1, 'total_gb': 8.0, 'free_gb': 0.9}
```

---

## 4. DEPLOYMENT CONFIGURATIONS

### **Production GPU Node Requirements**

```yaml
# Kubernetes GPU Node
apiVersion: v1
kind: Node
metadata:
  name: gpu-worker-1
  labels:
    accelerator: nvidia-gpu

spec:
  # RTX 4060 / 1660Ti / 1650Ti
  capacity:
    nvidia.com/gpu: "1"
    memory: "16Gi"
    cpu: "8"
    
# Pod requesting GPU
apiVersion: v1
kind: Pod
metadata:
  name: embedding-job
spec:
  containers:
  - name: embedder
    image: cv-recommendation:latest
    resources:
      limits:
        nvidia.com/gpu: "1"  # Request 1 GPU
        memory: "12Gi"
        cpu: "4"
      requests:
        nvidia.com/gpu: "1"
        memory: "8Gi"
        cpu: "2"
```


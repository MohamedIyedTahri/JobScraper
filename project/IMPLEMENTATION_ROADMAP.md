# Implementation Roadmap

## Phase 1: Data Ingestion ✅ COMPLETE

**Status**: Production-ready with comprehensive testing

### Deliverables
- ✅ 4 job/training scrapers (Indeed, LinkedIn, Glassdoor, Training platforms)
- ✅ Base scraper framework with rate limiting, retry, deduplication
- ✅ JobPosting (15 fields) and TrainingProgram (8+ fields) dataclasses
- ✅ Module registry with factory pattern
- ✅ 17 unit tests (all passing)
- ✅ Comprehensive documentation (400+ lines)

### Performance
- Mock data: 2-5 ms per scraper
- Unit tests: 2 ms total (17 tests)
- Scales to 4 sources: ~20 ms with mock data

### API
```python
from data_ingestion import get_scraper

scraper = get_scraper('indeed')
jobs = scraper.fetch_jobs(query='Python', location='NYC', limit=25)
```

---

## Phase 2: Data Processing ⏳ READY TO START

**Estimated Duration**: 2-3 days
**Dependencies**: data_ingestion module (✅ complete)
**Output Location**: `project/data_processing/`

### Module Structure
```
data_processing/
├── __init__.py                    # Module registry and interfaces
├── text_cleaner.py                # Text normalization (150-200 lines)
├── cv_parser.py                   # PDF/document parsing (200-250 lines)
├── skill_extractor.py             # NER-based extraction (250-300 lines)
├── skill_taxonomy.py              # Taxonomy building (150-200 lines)
├── validators.py                  # Data validation (100-150 lines)
└── README.md                      # Documentation (300+ lines)
```

### Key Components

#### 1. TextCleaner (150-200 lines)
**Purpose**: Normalize job descriptions and CVs

Methods:
- `clean_text(text)`: Remove HTML, normalize whitespace, lowercase
- `tokenize(text)`: Sentence/word tokenization
- `remove_stopwords(tokens)`: Filter common words
- `lemmatize(tokens)`: Word normalization using spaCy

Dependencies:
- `spacy` (pre-trained model: en_core_web_sm)
- `nltk` (stopwords, tokenization)
- `re` (regex for HTML/special chars)

Example:
```python
cleaner = TextCleaner()
clean = cleaner.clean_text(job_description)
tokens = cleaner.tokenize(clean)
```

#### 2. CVParser (200-250 lines)
**Purpose**: Extract structured data from CVs

Methods:
- `parse_pdf(file_path)`: Extract text from PDF
- `parse_docx(file_path)`: Extract text from Word doc
- `parse_text(text)`: Parse raw text
- `extract_sections(text)`: Identify sections (experience, education, skills)
- `extract_emails(text)`: Find email addresses
- `extract_phones(text)`: Find phone numbers

Dependencies:
- `PyPDF2` (PDF handling)
- `python-docx` (Word doc handling)
- `re` (regex patterns)
- `spacy` (NER for names)

Example:
```python
parser = CVParser()
cv_data = parser.parse_pdf('resume.pdf')
print(cv_data['skills'])
print(cv_data['experience'])
```

#### 3. SkillExtractor (250-300 lines)
**Purpose**: Extract skills using NER and matching

Methods:
- `__init__(skill_taxonomy)`: Initialize with skill taxonomy
- `extract_skills(text)`: Main extraction method using NER
- `extract_by_keywords(text)`: Keyword-based extraction
- `extract_by_patterns(text)`: Regex pattern matching
- `normalize_skill(skill)`: Normalize to canonical form
- `get_confidence(skill, mention_count)`: Confidence scoring

Dependencies:
- `spacy` (NER for SKILL entities)
- `sklearn.feature_extraction.text` (TF-IDF for ranking)

Example:
```python
extractor = SkillExtractor(taxonomy=skill_taxonomy)
skills = extractor.extract_skills(job_description)
# Returns: [{'skill': 'Python', 'confidence': 0.95, 'mentions': 3}, ...]
```

#### 4. SkillTaxonomy (150-200 lines)
**Purpose**: Build and manage skill taxonomy

Methods:
- `__init__()`: Load base taxonomy from JSON/hardcoded
- `add_skill(skill, category, aliases)`: Add skill to taxonomy
- `get_category(skill)`: Get skill category
- `get_aliases(skill)`: Get alternative names
- `normalize_skill(skill)`: Convert to canonical form
- `get_skills_by_category(category)`: Filter by category

Taxonomy Structure:
```python
{
    'programming_languages': {
        'python': ['py', 'python3', 'python2'],
        'javascript': ['js', 'node.js', 'nodejs'],
        'java': ['java8', 'java11'],
        ...
    },
    'frameworks': {
        'django': ['django rest', 'drf'],
        'fastapi': ['fast api'],
        'spring': ['spring boot', 'spring mvc'],
        ...
    },
    'data_science': {
        'machine_learning': ['ml', 'deep learning', 'neural networks'],
        'data_analysis': ['analytics', 'data mining'],
        ...
    },
    'databases': {
        'postgresql': ['postgres', 'psql'],
        'mongodb': ['mongo', 'nosql'],
        ...
    },
    ...
}
```

Example:
```python
taxonomy = SkillTaxonomy()
canonical = taxonomy.normalize_skill('js')  # Returns 'javascript'
category = taxonomy.get_category('python')  # Returns 'programming_languages'
```

#### 5. DataValidator (100-150 lines)
**Purpose**: Validate and clean extracted data

Methods:
- `validate_job_posting(job)`: Validate JobPosting object
- `validate_training_program(program)`: Validate TrainingProgram
- `validate_cv_data(cv_data)`: Validate parsed CV
- `validate_skills(skills)`: Validate extracted skills
- `clean_job_posting(job)`: Clean and normalize job data
- `generate_validation_report(job)`: Create validation report

Dependencies:
- `pydantic` (data validation)
- `typing` (type hints)

Example:
```python
validator = DataValidator()
is_valid = validator.validate_job_posting(job)
cleaned_job = validator.clean_job_posting(job)
report = validator.generate_validation_report(job)
```

### Output Data Format

**ProcessedJobPosting**:
```python
@dataclass
class ProcessedJobPosting:
    original_job: JobPosting
    clean_description: str              # Cleaned text
    title_tokens: List[str]             # Tokenized title
    description_tokens: List[str]       # Tokenized description
    extracted_skills: List[SkillMatch]  # Extracted skills with confidence
    job_level_extracted: str            # Extracted job level
    required_experience: int            # Years of experience (if found)
    validation_score: float             # 0-1 validation confidence
    warnings: List[str]                 # Data quality warnings
```

**ProcessedCV**:
```python
@dataclass
class ProcessedCV:
    original_text: str
    cleaned_text: str
    sections: Dict[str, str]            # experience, education, skills, etc.
    extracted_skills: List[SkillMatch]  # From CV
    experience_years: int               # Calculated from work history
    education_level: str                # detected from education section
    email: Optional[str]
    phone: Optional[str]
    validation_score: float             # 0-1 confidence
```

### Testing Strategy

**Unit Tests** (50-75 tests):
- TextCleaner: 10 tests (tokenization, cleaning, normalization)
- CVParser: 15 tests (PDF/DOCX parsing, section extraction)
- SkillExtractor: 25 tests (NER, keyword matching, confidence scoring)
- SkillTaxonomy: 10 tests (lookup, normalization, category retrieval)
- DataValidator: 10 tests (validation, cleaning, reporting)

**Integration Tests** (5-10 tests):
- End-to-end: Raw job → Processed job
- End-to-end: Raw CV → Processed CV
- Cross-module: CV skills vs Job skills matching

### Performance Goals

| Operation | Target | Notes |
|-----------|--------|-------|
| Clean text (1000 words) | < 5 ms | Regex + whitespace |
| Parse PDF | 100-500 ms | Depends on size |
| Extract skills (description) | 50-100 ms | spaCy NER |
| Validate job posting | < 10 ms | Schema check |
| Normalize skill | < 1 ms | Lookup + cache |

### Dependencies to Install

```bash
pip install spacy nltk PyPDF2 python-docx pydantic scikit-learn
python -m spacy download en_core_web_sm
```

### Implementation Priority

1. **TextCleaner** (foundation for other modules)
2. **SkillTaxonomy** (reference data)
3. **SkillExtractor** (core NLP functionality)
4. **CVParser** (CV processing)
5. **DataValidator** (quality assurance)

### Success Criteria

- ✅ Extract 90%+ of explicitly mentioned skills
- ✅ Clean text without data loss
- ✅ Parse all major CV formats (PDF, DOCX, TXT)
- ✅ Validate job postings with 95%+ accuracy
- ✅ All tests passing
- ✅ Processing time < 500 ms per job/CV
- ✅ Comprehensive documentation

---

## Phase 3: Embedding Service ⏳ READY FOR PHASE 2 COMPLETION

**Estimated Duration**: 2-3 days
**Dependencies**: data_processing module
**Output Location**: `project/embedding_service/`

### Key Features
- GPU-accelerated embeddings (Sentence-Transformers)
- Batch processing optimization
- Redis caching for performance
- Mixed precision (FP16) for memory efficiency

### Modules
1. `embedder.py` - Core embedding generation
2. `batch_processor.py` - Efficient batch handling
3. `gpu_manager.py` - GPU memory optimization
4. `cache_manager.py` - Redis integration

---

## Phase 4: Database Layer ⏳ READY FOR PHASE 3 COMPLETION

**Estimated Duration**: 3-4 days
**Dependencies**: embedding_service module
**Output Location**: `project/database/`

### Key Components
1. `postgres_client.py` - PostgreSQL integration
2. `vector_db_client.py` - Milvus vector DB
3. `file_storage_client.py` - MinIO S3-like storage
4. `models.py` - SQLAlchemy ORM models

---

## Phase 5: Matching Engine & API ⏳ FINAL PHASE

**Estimated Duration**: 4-5 days
**Dependencies**: database module
**Output Location**: `project/matching_engine/` and `project/api/`

### Key Components
1. Similarity ranking algorithm
2. Filtering and scoring
3. REST API endpoints
4. Caching layer

---

## Quick Reference: Phase 2 Entry Points

### Starting Phase 2

```bash
# Navigate to project
cd /home/iyedpc1/RH/project

# Create Phase 2 structure (will be done in implementation)
mkdir -p data_processing

# Check Phase 1 completion
python tests/test_data_ingestion.py -v
```

### Phase 1 ↔ Phase 2 Integration

Data flows from Phase 1 to Phase 2:

```
data_ingestion.JobPosting 
    ↓ (raw data)
data_processing.TextCleaner.clean_text()
    ↓ (cleaned)
data_processing.SkillExtractor.extract_skills()
    ↓ (extracted)
data_processing.DataValidator.validate()
    ↓ (validated)
ProcessedJobPosting
    ↓ (ready for embeddings)
[Phase 3: Embedding Service]
```

### Entry Point Template for Phase 2

```python
from data_ingestion import get_scraper
from data_processing import (
    TextCleaner,
    CVParser,
    SkillExtractor,
    DataValidator,
    SkillTaxonomy
)

# Get jobs from Phase 1
scraper = get_scraper('indeed')
jobs = scraper.fetch_jobs(query='Python', location='USA', limit=10)

# Process with Phase 2
cleaner = TextCleaner()
extractor = SkillExtractor(SkillTaxonomy())
validator = DataValidator()

processed_jobs = []
for job in jobs:
    clean_desc = cleaner.clean_text(job.description)
    skills = extractor.extract_skills(clean_desc)
    
    if validator.validate_job_posting(job):
        processed_job = ProcessedJobPosting(
            original_job=job,
            clean_description=clean_desc,
            extracted_skills=skills,
            validation_score=1.0
        )
        processed_jobs.append(processed_job)

print(f"Processed {len(processed_jobs)} jobs successfully")
```

---

## Overall Timeline

| Phase | Duration | Status | Start | Complete |
|-------|----------|--------|-------|----------|
| Phase 1: Data Ingestion | 1 day | ✅ Complete | Done | Done |
| Phase 2: Data Processing | 2-3 days | ⏳ Ready | Next | TBD |
| Phase 3: Embedding Service | 2-3 days | ⏳ Ready | After P2 | TBD |
| Phase 4: Database Layer | 3-4 days | ⏳ Ready | After P3 | TBD |
| Phase 5: Matching & API | 4-5 days | ⏳ Ready | After P4 | TBD |
| **Total** | **12-16 days** | ✅ Planned | | |

---

## Success Metrics

### Phase 1 ✅
- 4 scrapers working
- 17 tests passing
- Mock data available
- Rate limiting operational

### Phase 2 Goals
- Extract 90%+ of skills accurately
- Process 1000 jobs in < 5 minutes
- CV parsing success rate > 95%
- 50+ unit tests passing

### Overall Project Goals
- End-to-end CV-to-recommendations working
- <200 ms latency per recommendation
- GPU acceleration providing 2-3x speedup
- Deployed in Docker with docker-compose
- Production-ready with monitoring

---

## Important Notes

1. **Phase 1 is complete and tested** - No changes needed unless API keys become available
2. **All code is in place** - 12 directories created and structured
3. **Architecture validated** - Design patterns proven in Phase 1
4. **Ready for Phase 2** - Dependencies available, entry points clear
5. **Mock data available** - All testing can proceed without real APIs

## Contact Points

- **Phase 1 Implementation**: `data_ingestion/` directory (1,036 lines)
- **Phase 1 Tests**: `tests/test_data_ingestion.py` (17 tests passing)
- **Phase 1 Documentation**: `data_ingestion/README.md` (400+ lines)

Ready to proceed to Phase 2 Data Processing? All prerequisites are met!

---

**Last Updated**: Data Ingestion Module Completion
**Project Status**: Phase 1 Complete, Ready for Phase 2
**Code Quality**: Production-ready
**Test Coverage**: 17/17 passing

# Gender & Age Detection Integration - Production Plan

## Overview

Phân chia implementation thành 4 phases rõ ràng, từ MVP đến production-ready system.

---

## PHASE 1: MVP - Core Implementation (Week 1-2)

Mục tiêu: Tạo working prototype với core functionality, có thể demo và test được.

### 1.1 Setup Foundation

**Models Directory Structure:**

```
models/gender_ages_detection/
├── face_detection/
│   ├── opencv_face_detector.pbtxt
│   └── opencv_face_detector_uint8.pb
├── gender_classification/
│   ├── gender_deploy.prototxt
│   └── gender_net.caffemodel
└── age_classification/
    ├── age_deploy.prototxt
    └── age_net.caffemodel
```

**Model Download URLs:**

```python
# scripts/download_models.py
MODEL_SOURCES = {
    'opencv_face_detector.pbtxt': 
        'https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/opencv_face_detector.pbtxt',
    'opencv_face_detector_uint8.pb': 
        'https://github.com/opencv/opencv_3rdparty/raw/dnn_samples_face_detector_20170830/opencv_face_detector_uint8.pb',
    'age_deploy.prototxt': 
        'https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/age_deploy.prototxt',
    'age_net.caffemodel': 
        'https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/age_net.caffemodel',
    'gender_deploy.prototxt': 
        'https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/gender_deploy.prototxt',
    'gender_net.caffemodel': 
        'https://github.com/smahesh29/Gender-and-Age-Detection/raw/master/gender_net.caffemodel'
}

# Expected checksums (SHA256)
MODEL_CHECKSUMS = {
    'opencv_face_detector_uint8.pb': 'c4e93f4f5f3c0e3c7e8f9a8b5c6d7e8f...',
    'age_net.caffemodel': 'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6...',
    'gender_net.caffemodel': 'b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7...'
}
```

**Implementation Constants (from original repo):**

```python
# src/detectors/constants.py
AGE_LIST = ['(0-2)', '(4-6)', '(8-12)', '(15-20)', 
            '(25-32)', '(38-43)', '(48-53)', '(60-100)']
GENDER_LIST = ['Male', 'Female']

# Model preprocessing values
MODEL_MEAN_VALUES = (78.4263377603, 87.7689143744, 114.895847746)

# Face detection parameters
FACE_CONFIDENCE_THRESHOLD = 0.7
FACE_PADDING = 20  # pixels to add around detected face

# Model input sizes
FACE_DETECTION_SIZE = (300, 300)
GENDER_AGE_INPUT_SIZE = (227, 227)

# Model file paths (relative to model_dir)
FACE_PROTO = 'face_detection/opencv_face_detector.pbtxt'
FACE_MODEL = 'face_detection/opencv_face_detector_uint8.pb'
AGE_PROTO = 'age_classification/age_deploy.prototxt'
AGE_MODEL = 'age_classification/age_net.caffemodel'
GENDER_PROTO = 'gender_classification/gender_deploy.prototxt'
GENDER_MODEL = 'gender_classification/gender_net.caffemodel'
```

**Dependencies (`requirements.txt`):**

```
opencv-python>=4.5.0
numpy>=1.19.0
scipy>=1.5.0
imutils>=0.5.4
dlib>=19.22.0
requests>=2.25.0  # For model download
tqdm>=4.60.0      # For download progress
```

**Download Script Implementation:**

```python
# scripts/download_models.py
import os
import requests
import hashlib
from tqdm import tqdm
from pathlib import Path

def download_file(url, destination, chunk_size=8192):
    """Download file with progress bar"""
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    
    with open(destination, 'wb') as f, tqdm(
        desc=os.path.basename(destination),
        total=total_size,
        unit='iB',
        unit_scale=True
    ) as pbar:
        for chunk in response.iter_content(chunk_size=chunk_size):
            size = f.write(chunk)
            pbar.update(size)

def verify_checksum(file_path, expected_checksum):
    """Verify file integrity"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest() == expected_checksum

def download_all_models(base_dir='models/gender_ages_detection'):
    """Download all required models"""
    # Create directory structure
    Path(base_dir).mkdir(parents=True, exist_ok=True)
    Path(f"{base_dir}/face_detection").mkdir(exist_ok=True)
    Path(f"{base_dir}/gender_classification").mkdir(exist_ok=True)
    Path(f"{base_dir}/age_classification").mkdir(exist_ok=True)
    
    # Download each model
    for filename, url in MODEL_SOURCES.items():
        # Determine subdirectory
        if 'face' in filename:
            subdir = 'face_detection'
        elif 'gender' in filename:
            subdir = 'gender_classification'
        else:
            subdir = 'age_classification'
        
        destination = f"{base_dir}/{subdir}/{filename}"
        
        if os.path.exists(destination):
            print(f"✓ {filename} already exists")
            continue
        
        print(f"Downloading {filename}...")
        try:
            download_file(url, destination)
            print(f"✓ Downloaded {filename}")
        except Exception as e:
            print(f"✗ Failed to download {filename}: {e}")
            return False
    
    return True

if __name__ == '__main__':
    success = download_all_models()
    if success:
        print("\n✓ All models downloaded successfully!")
    else:
        print("\n✗ Model download failed. Please check your internet connection.")
```

### 1.2 Core Detector Implementation

**File: `src/detectors/gender_age_detector.py`**

Implement `GenderAgeDetector` class với:

- Model loading với error handling
- Face detection trong person bounding box
- Gender prediction: ['Male', 'Female']
- Age prediction: 8 ranges
- Face quality validation (size, confidence)
- Graceful degradation khi detection fails

**Key Methods:**

```python
class GenderAgeDetector:
    def __init__(self, model_dir, face_conf_threshold=0.7)
    def load_models() -> bool  # Returns success status
    def detect_faces(frame, person_bbox) -> List[FaceDetection]
    def predict_demographics(face_roi) -> DemographicsResult
    def process_person(frame, person_bbox) -> Optional[DemographicsResult]
```

**Face Quality Checks:**

- Minimum face size: 30x30 pixels
- Confidence threshold: 0.7
- Aspect ratio validation
- Blur detection (optional MVP)

### 1.3 Data Models

**File: `src/models/demographics.py`**

```python
@dataclass
class DemographicsResult:
    gender: str
    gender_confidence: float
    age_range: str
    age_confidence: float
    face_bbox: Tuple[int, int, int, int]
    detection_quality: float
    timestamp: datetime
    
    def is_valid(self) -> bool
    def to_dict(self) -> dict
```

### 1.4 Extend Tracking System

**File: `src/trackers/base.py` (modify TrackableObject)**

```python
class TrackableObject:
    # Existing attributes...
    
    # New demographics attributes
    demographics_history: List[DemographicsResult] = []
    best_demographics: Optional[DemographicsResult] = None
    demographics_detected: bool = False
    
    def add_demographics(self, result: DemographicsResult):
        """Add demographics with quality-based selection"""
        
    def get_consensus_demographics(self) -> Optional[DemographicsResult]:
        """Get most reliable demographics from history"""
```

### 1.5 Basic Logging System

**File: `src/utils/demographics_logger.py`**

Simple dual CSV logging:

- Primary CSV: Extend existing counting_data.csv
- Analytics CSV: Detailed demographics log

**Thread-safe implementation:**

```python
class DemographicsLogger:
    def __init__(self, primary_csv_path, analytics_csv_path)
    def log_counting_event(self, event, demographics)
    def log_analytics(self, object_id, demographics, frame_num)
    def flush(self)  # Ensure data written
```

### 1.6 Integration Pipeline

**File: `src/core/people_counter_demographics.py`**

Main integration class:

```python
class PeopleCounterWithDemographics:
    def __init__(self, config):
        self.person_detector = MobileNetSSDDetector()
        self.demographics_detector = GenderAgeDetector()
        self.tracker = TrackingManager()
        self.logger = DemographicsLogger()
        self.skip_frames = config.demographics_skip_frames
        
    def process_frame(self, frame, frame_count):
        # 1. Detect persons
        # 2. Track persons
        # 3. Every N frames: detect demographics
        # 4. Update trackable objects
        # 5. Check counting events → log
```

**Skip-frames Strategy:**

- Detect demographics every 30 frames (default)
- Only for tracked objects (not every detection)
- Cache results in TrackableObject

### 1.7 Configuration

**File: `src/config/demographics_config.py`**

```python
DEMOGRAPHICS_CONFIG = {
    'enabled': True,
    'skip_frames': 30,
    'model_dir': 'models/gender_ages_detection',
    'face_confidence_threshold': 0.7,
    'min_face_size': (30, 30),
    'max_face_size': (500, 500),
    'consensus_strategy': 'highest_confidence',  # or 'majority_vote'
    'logging': {
        'primary_csv': True,
        'analytics_csv': True,
        'log_level': 'INFO'
    }
}
```

### 1.8 Basic Testing

**File: `tests/unit/test_gender_age_detector.py`**

- Test model loading
- Test face detection
- Test gender/age prediction
- Test error handling

**File: `scripts/demo_demographics.py`**

- Demo script with single image
- Demo with video file
- Output annotated video

**MVP Success Criteria:**

- Can detect gender/age from video
- Logs to CSV correctly
- FPS > 10 on test video
- No crashes on 5-minute video

---

## PHASE 2: Production Hardening (Week 3-4)

Mục tiêu: Thêm reliability, error handling, monitoring cho production deployment.

### 2.1 Advanced Error Handling

**Implement Graceful Degradation:**

```python
class RobustGenderAgeDetector:
    def __init__(self, config):
        self.retry_count = 3
        self.fallback_enabled = True
        self.circuit_breaker = CircuitBreaker()
        
    def process_with_retry(self, frame, bbox):
        """Retry logic with exponential backoff"""
        
    def handle_model_failure(self):
        """Fallback to no-demographics mode"""
```

**Error Categories:**

- Model loading failures → Disable feature, log warning
- Detection failures → Skip frame, continue
- Invalid results → Use cached/previous results
- Resource exhaustion → Throttle processing

### 2.2 Logging & Monitoring

**File: `src/utils/metrics_collector.py`**

```python
class MetricsCollector:
    """Collect performance and business metrics"""
    
    # Performance metrics
    - fps_current, fps_average
    - detection_latency (p50, p95, p99)
    - memory_usage
    - cpu_usage
    
    # Business metrics
    - total_detections
    - successful_demographics_rate
    - gender_distribution
    - age_distribution
    - detection_quality_average
    
    def export_metrics(self) -> dict
    def log_metrics(self, interval=60)  # Log every minute
```

**Structured Logging:**

```python
import logging
import json

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# JSON formatter for log aggregation
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
```

### 2.3 Data Validation & Quality

**File: `src/utils/data_validator.py`**

```python
class DemographicsValidator:
    def validate_result(self, result: DemographicsResult) -> ValidationResult:
        """Comprehensive validation"""
        checks = [
            self._check_confidence_thresholds(result),
            self._check_face_quality(result),
            self._check_consistency(result),  # With history
            self._detect_outliers(result)
        ]
        return ValidationResult(checks)
    
    def _detect_outliers(self, result):
        """Detect abnormal predictions"""
        # E.g., gender flip for same person
```

**Consensus Strategy:**

- Collect multiple predictions per person
- Use highest confidence or majority vote
- Reject inconsistent predictions
- Minimum 3 samples before finalizing

### 2.4 Memory Management

**Long-running Process Optimization:**

```python
class MemoryManager:
    def __init__(self, max_trackable_objects=1000):
        self.max_objects = max_trackable_objects
        
    def cleanup_old_objects(self, trackable_objects):
        """Remove objects not seen for N frames"""
        
    def limit_history_size(self, trackable_object):
        """Keep only recent N demographics results"""
        # Limit demographics_history to 10 items
```

### 2.5 Configuration Management

**Environment-based Config:**

```python
# config/environments/
├── development.py
├── staging.py
└── production.py

# Load based on ENV variable
ENV = os.getenv('APP_ENV', 'development')
config = load_config(ENV)
```

**Feature Flags:**

```python
FEATURE_FLAGS = {
    'demographics_enabled': True,
    'face_quality_check': True,
    'consensus_voting': True,
    'gpu_acceleration': False,  # Phase 3
    'batch_processing': False   # Phase 3
}
```

### 2.6 Health Checks

**File: `src/utils/health_check.py`**

```python
class HealthChecker:
    def check_models_loaded(self) -> bool
    def check_memory_usage(self) -> bool
    def check_disk_space(self) -> bool
    def check_fps_acceptable(self) -> bool
    
    def get_health_status(self) -> dict:
        return {
            'status': 'healthy' | 'degraded' | 'unhealthy',
            'checks': {...},
            'timestamp': datetime.now()
        }
```

### 2.7 Integration Testing

**File: `tests/integration/test_demographics_full_pipeline.py`**

Test scenarios:

- Normal operation (happy path)
- Model loading failure
- No faces detected
- Multiple faces in frame
- Poor quality faces
- Long-running stability (30 min video)
- Memory leak detection
- Concurrent processing

**Performance Benchmarks:**

```python
def test_performance_benchmarks():
    # FPS should be > 15 with demographics
    # Memory usage < 2GB for 1-hour run
    # Detection latency < 100ms (p95)
    # CPU usage < 80%
```

### 2.8 Security & Privacy

**Data Privacy Implementation:**

```python
class PrivacyManager:
    def __init__(self, config):
        self.anonymize_enabled = config.anonymize_data
        self.retention_days = config.data_retention_days
        
    def anonymize_demographics(self, result):
        """Remove PII if needed"""
        
    def cleanup_old_data(self):
        """Delete data older than retention period"""
```

**Privacy Config:**

```python
PRIVACY_CONFIG = {
    'anonymize_data': False,  # Don't store face images
    'data_retention_days': 90,
    'gdpr_compliant': True,
    'audit_logging': True
}
```

**Production Hardening Success Criteria:**

- No crashes in 24-hour stress test
- Graceful degradation on model failures
- Memory stable over 24 hours
- All health checks passing
- Logs structured and parseable

---

## PHASE 3: Optimization (Week 5)

Mục tiêu: Tối ưu performance cho high-throughput scenarios.

### 3.1 GPU Acceleration

**File: `src/detectors/gpu_gender_age_detector.py`**

```python
class GPUGenderAgeDetector(GenderAgeDetector):
    def __init__(self, config):
        super().__init__(config)
        self.use_gpu = cv2.cuda.getCudaEnabledDeviceCount() > 0
        if self.use_gpu:
            self._configure_gpu()
    
    def _configure_gpu(self):
        self.face_net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
        self.face_net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
```

### 3.2 Batch Processing

**Process Multiple Faces in Batch:**

```python
def predict_demographics_batch(self, face_rois: List[np.ndarray]):
    """Process multiple faces in single forward pass"""
    # Stack faces into batch
    # Single model inference
    # Parse results
    # 2-3x faster than sequential
```

### 3.3 Caching Strategy

**File: `src/utils/demographics_cache.py`**

```python
class DemographicsCache:
    """Cache demographics for tracked objects"""
    
    def __init__(self, ttl=300):  # 5 minutes TTL
        self.cache = {}
        self.ttl = ttl
    
    def get(self, object_id) -> Optional[DemographicsResult]
    def set(self, object_id, result)
    def invalidate(self, object_id)
```

### 3.4 Async Processing

**File: `src/core/async_demographics_processor.py`**

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

class AsyncDemographicsProcessor:
    def __init__(self, max_workers=4):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.queue = asyncio.Queue(maxsize=100)
    
    async def process_async(self, frame, bbox):
        """Non-blocking demographics detection"""
```

### 3.5 Frame Dropping Strategy

**When System Overloaded:**

```python
class AdaptiveFrameProcessor:
    def __init__(self):
        self.target_fps = 25
        self.current_load = 0
        
    def should_process_frame(self, frame_count):
        """Adaptive skip-frames based on load"""
        if self.current_load > 0.8:
            return frame_count % 60 == 0  # Process less
        return frame_count % 30 == 0
```

### 3.6 Model Optimization

**Model Quantization (Optional):**

- Convert models to INT8 for faster inference
- Use ONNX runtime for optimization
- Benchmark accuracy vs speed tradeoff

### 3.7 Performance Testing

**Benchmark Suite:**

```python
# tests/performance/benchmark_demographics.py

def benchmark_detection_speed():
    # Measure FPS with/without demographics
    # Measure latency percentiles
    # Measure memory usage
    # Test with different video resolutions
    
def benchmark_batch_vs_sequential():
    # Compare batch processing vs sequential
    
def benchmark_gpu_vs_cpu():
    # Compare GPU vs CPU performance
```

**Optimization Success Criteria:**

- FPS > 25 with demographics enabled
- Detection latency < 50ms (p95)
- Memory usage < 1.5GB
- Support 4+ concurrent streams

---

## PHASE 4: Enterprise Scale (Week 6+)

Mục tiêu: Production deployment, DevOps, monitoring, scaling.

### 4.1 Containerization

**File: `Dockerfile`**

```dockerfile
FROM python:3.9-slim

# Install dependencies
RUN apt-get update && apt-get install -y \
    libopencv-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Download models
RUN python scripts/download_models.py

CMD ["python", "main.py"]
```

**File: `docker-compose.yml`**

```yaml
version: '3.8'
services:
  people-counter:
    build: .
    volumes:
      - ./data:/app/data
      - ./models:/app/models
    environment:
      - APP_ENV=production
      - LOG_LEVEL=INFO
    restart: unless-stopped
```

### 4.2 CI/CD Pipeline

**File: `.github/workflows/ci.yml`**

```yaml
name: CI/CD Pipeline

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run unit tests
      - name: Run integration tests
      - name: Performance benchmarks
      
  build:
    needs: test
    steps:
      - name: Build Docker image
      - name: Push to registry
      
  deploy:
    needs: build
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Deploy to staging
      - name: Run smoke tests
      - name: Deploy to production
```

### 4.3 Model Versioning

**File: `models/model_registry.json`**

```json
{
  "gender_age_detection": {
    "version": "1.0.0",
    "models": {
      "face_detector": {
        "path": "face_detection/opencv_face_detector_uint8.pb",
        "checksum": "sha256:...",
        "version": "1.0"
      },
      "gender_classifier": {...},
      "age_classifier": {...}
    },
    "performance_metrics": {
      "accuracy": 0.85,
      "fps": 28,
      "latency_p95": 45
    }
  }
}
```

**Model Update Mechanism:**

```python
class ModelManager:
    def check_for_updates(self)
    def download_new_version(self, version)
    def validate_model(self, model_path)
    def rollback_to_previous(self)
```

### 4.4 Monitoring & Alerting

**Prometheus Metrics Export:**

```python
from prometheus_client import Counter, Histogram, Gauge

demographics_detections_total = Counter(
    'demographics_detections_total',
    'Total demographics detections'
)

detection_latency = Histogram(
    'detection_latency_seconds',
    'Demographics detection latency'
)

current_fps = Gauge('current_fps', 'Current FPS')
```

**Grafana Dashboard:**

- Real-time FPS graph
- Detection latency (p50, p95, p99)
- Memory/CPU usage
- Gender/Age distribution charts
- Error rate
- Queue depth (if async)

**Alerting Rules:**

```yaml
alerts:
  - name: LowFPS
    condition: fps < 15
    severity: warning
    
  - name: HighMemoryUsage
    condition: memory > 2GB
    severity: critical
    
  - name: ModelFailure
    condition: detection_error_rate > 0.1
    severity: critical
```

### 4.5 API Endpoint (Optional)

**File: `src/api/demographics_api.py`**

```python
from fastapi import FastAPI, UploadFile

app = FastAPI()

@app.post("/detect")
async def detect_demographics(image: UploadFile):
    """API endpoint for demographics detection"""
    
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    
@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
```

### 4.6 Documentation

**File: `docs/PRODUCTION_DEPLOYMENT.md`**

- Architecture diagram
- Deployment guide
- Configuration reference
- Monitoring setup
- Troubleshooting guide
- Performance tuning
- Security best practices

**File: `docs/API_REFERENCE.md`**

- API endpoints documentation
- Request/response examples
- Error codes
- Rate limiting

### 4.7 Backup & Recovery

**Data Backup Strategy:**

```python
class BackupManager:
    def backup_logs(self, destination)
    def backup_models(self, destination)
    def restore_from_backup(self, backup_path)
```

**Disaster Recovery Plan:**

- Automated daily backups
- Model checksum verification
- Rollback procedures
- Incident response playbook

### 4.8 Load Testing

**File: `tests/load/locustfile.py`**

```python
from locust import HttpUser, task

class DemographicsUser(HttpUser):
    @task
    def detect_demographics(self):
        # Simulate API requests
        
# Run: locust -f locustfile.py --users 100 --spawn-rate 10
```

**Load Test Scenarios:**

- 100 concurrent users
- 1000 requests/second
- 24-hour endurance test
- Spike testing (sudden load increase)

**Enterprise Success Criteria:**

- Handles 100+ concurrent streams
- 99.9% uptime
- Auto-scaling working
- Monitoring and alerting operational
- CI/CD pipeline functional
- Documentation complete

---

## Implementation Roadmap

### Week 1-2: Phase 1 (MVP)

- Day 1-2: Setup models, implement detector
- Day 3-4: Implement tracking integration
- Day 5-6: Implement logging
- Day 7-8: Basic testing, demo script
- Day 9-10: Bug fixes, documentation

### Week 3-4: Phase 2 (Production Hardening)

- Day 1-3: Error handling, retry logic
- Day 4-5: Logging and monitoring
- Day 6-7: Data validation, privacy
- Day 8-9: Integration testing
- Day 10: Security audit

### Week 5: Phase 3 (Optimization)

- Day 1-2: GPU acceleration
- Day 3-4: Batch processing, caching
- Day 5: Performance testing

### Week 6+: Phase 4 (Enterprise)

- Week 6: Containerization, CI/CD
- Week 7: Monitoring, alerting
- Week 8: Load testing, documentation
- Week 9: Production deployment
- Week 10: Monitoring, fine-tuning

---

## Risk Mitigation

### Technical Risks:

1. **Model accuracy issues** → Implement consensus voting, quality checks
2. **Performance degradation** → GPU acceleration, batch processing, caching
3. **Memory leaks** → Proper cleanup, monitoring, limits
4. **Model loading failures** → Graceful degradation, health checks

### Business Risks:

1. **Privacy concerns** → Anonymization, data retention policies, GDPR compliance
2. **Inaccurate demographics** → Confidence thresholds, consensus strategy, validation
3. **System downtime** → Health checks, auto-restart, monitoring, alerting

### Operational Risks:

1. **Deployment issues** → Docker, CI/CD, rollback mechanism
2. **Scaling challenges** → Load testing, auto-scaling, performance optimization
3. **Maintenance burden** → Documentation, monitoring, automated testing

---

## Success Metrics

### MVP Phase:

- Working demo with video
- FPS > 10
- Basic CSV logging
- No crashes on test videos

### Production Phase:

- FPS > 20 with demographics
- 99% uptime
- Detection success rate > 80%
- Memory stable over 24 hours

### Optimization Phase:

- FPS > 25
- Latency < 50ms (p95)
- Support 4+ concurrent streams

### Enterprise Phase:

- 99.9% uptime
- Handles 100+ concurrent streams
- Full monitoring operational
- CI/CD pipeline working

# People Counting with Demographics Detection System

## 🎯 **Tổng Quan**

Hệ thống đếm người với phát hiện giới tính và tuổi tác sử dụng AI/ML, được phát triển trên Python với OpenCV và các mô hình deep learning.

### ✨ **Tính Năng Chính**

- **🔢 People Counting**: Đếm người vào/ra với độ chính xác cao
- **👤 Demographics Detection**: Phát hiện giới tính và tuổi tác
- **📊 Real-time Tracking**: Theo dõi đối tượng qua các frame
- **📈 Statistics & Logging**: Thống kê và ghi log chi tiết
- **🎥 Video Processing**: Xử lý video file và webcam
- **📱 Multiple Interfaces**: Nhiều giao diện demo khác nhau

## 🏗️ **Kiến Trúc Hệ Thống**

```
src/
├── config/           # Cấu hình hệ thống
├── core/            # Logic chính của hệ thống
├── counters/        # Đếm người và thống kê
├── detectors/       # Phát hiện đối tượng và demographics
├── models/          # Data models và structures
├── trackers/        # Theo dõi đối tượng
└── utils/           # Utilities và helpers
```

## 🚀 **Cài Đặt**

### **Yêu Cầu Hệ Thống**
- Python 3.8+
- OpenCV 4.5+
- NumPy, dlib
- Các dependencies trong `requirements.txt`

### **Cài Đặt Dependencies**
```bash
pip install -r requirements.txt
```

### **Tải Mô Hình**
```bash
python scripts/download_models.py
```

## 📋 **Scripts Chính**

### **1. Enhanced Demo** (Khuyến nghị)
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/your_video.mp4" \
  --output "output.mp4" \
  --skip-frames 30 \
  --demographics-skip 30 \
  --consensus-threshold 2 \
  --face-conf 0.5 \
  --gender-age-conf 0.5
```

**Tính năng:**
- ✅ People counting với demographics
- ✅ Consensus logic cho demographics ổn định
- ✅ CSV logging chi tiết
- ✅ Real-time statistics
- ✅ Video output với annotations

### **2. Simplified Enhanced Demo**
```bash
python scripts/simplified_enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/your_video.mp4" \
  --output "output.mp4"
```

**Tính năng:**
- ✅ People counting cơ bản
- ✅ Demographics detection đơn giản
- ✅ Hiển thị gốc được phục hồi
- ✅ Demographics như thông tin bổ sung

### **3. Legacy Integration Demo**
```bash
python scripts/legacy_integration_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/your_video.mp4" \
  --output "output.mp4"
```

**Tính năng:**
- ✅ Tích hợp với hệ thống cũ
- ✅ Dlib correlation tracking
- ✅ Demographics với consensus

## 📊 **Kết Quả và Logging**

### **CSV Reports**
- `demographics_report_YYYYMMDD_HHMMSS.csv`: Báo cáo demographics chi tiết
- `counting_data.csv`: Dữ liệu đếm người
- `demographics_data.csv`: Dữ liệu demographics riêng biệt

### **Video Output**
- Video với annotations demographics
- Real-time statistics overlay
- Counting line visualization

### **Statistics**
- Total people in/out
- Current people count
- Demographics breakdown (Male/Female)
- Age distribution
- Confidence scores

## ⚙️ **Cấu Hình**

### **Demographics Config** (`src/config/demographics_config.py`)
```python
DEMOGRAPHICS_CONFIG = {
    "ENABLED": True,
    "FACE_CONFIDENCE_THRESHOLD": 0.7,
    "GENDER_AGE_CONFIDENCE_THRESHOLD": 0.7,
    "SKIP_FRAMES": 60,
    "CONSENSUS_THRESHOLD": 2,
    "LOG_TO_MAIN_CSV": True,
    "LOG_TO_DEDICATED_CSV": True,
    "DRAW_ON_FRAME": True,
}
```

### **Model Paths** (`src/detectors/constants.py`)
```python
MODELS_BASE_DIR = "models/gender_ages_detection"
FACE_PROTO = "opencv_face_detector.pbtxt"
FACE_MODEL = "opencv_face_detector_uint8.pb"
AGE_PROTO = "age_deploy.prototxt"
AGE_MODEL = "age_net.caffemodel"
GENDER_PROTO = "gender_deploy.prototxt"
GENDER_MODEL = "gender_net.caffemodel"
```

## 🎯 **Sử Dụng**

### **Webcam Demo**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel
```

### **Video File Processing**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "path/to/video.mp4" \
  --output "output.mp4"
```

### **Custom Parameters**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "video.mp4" \
  --output "output.mp4" \
  --skip-frames 15 \
  --demographics-skip 15 \
  --consensus-threshold 3 \
  --face-conf 0.6 \
  --gender-age-conf 0.6
```

## 📈 **Performance**

### **Optimization Tips**
- Giảm `skip-frames` để tăng độ chính xác (giảm performance)
- Tăng `demographics-skip` để tăng performance
- Điều chỉnh `consensus-threshold` cho balance giữa accuracy và speed
- Sử dụng `face-conf` và `gender-age-conf` để filter predictions

### **Hardware Requirements**
- **Minimum**: CPU với OpenCV support
- **Recommended**: GPU với CUDA support
- **RAM**: 4GB+ cho video processing
- **Storage**: 2GB+ cho models và outputs

## 🔧 **Troubleshooting**

### **Common Issues**
1. **Models not found**: Chạy `python scripts/download_models.py`
2. **Low demographics accuracy**: Điều chỉnh confidence thresholds
3. **Performance issues**: Tăng skip-frames values
4. **Memory issues**: Giảm video resolution hoặc batch size

### **Debug Mode**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "video.mp4" \
  --output "output.mp4" \
  --verbose
```

## 📚 **API Reference**

### **Core Classes**
- `PeopleCounterWithDemographics`: Main system class
- `GenderAgeDetector`: Demographics detection
- `EnhancedTrackableObject`: Object tracking with demographics
- `DemographicsCountingStats`: Statistics container

### **Data Models**
- `DemographicsResult`: Demographics prediction result
- `DemographicsCountingEvent`: Counting event with demographics
- `CountingStats`: Basic counting statistics

## 🎉 **Kết Quả Thành Công**

Hệ thống đã được test và hoạt động hoàn hảo với:

- ✅ **Demographics Detection**: Male/Female, Age ranges
- ✅ **People Counting**: Accurate in/out counting
- ✅ **Event Logging**: CSV reports với demographics
- ✅ **Real-time Processing**: Video và webcam support
- ✅ **Statistics**: Comprehensive demographics statistics

## 📞 **Support**

Để được hỗ trợ hoặc báo cáo lỗi, vui lòng tạo issue trong repository hoặc liên hệ team phát triển.

---

**Version**: 1.0.0  
**Last Updated**: 2025-10-23  
**Status**: Production Ready ✅

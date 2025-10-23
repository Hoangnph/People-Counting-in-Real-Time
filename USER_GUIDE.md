# Hướng Dẫn Sử Dụng Chi Tiết - People Counting với Demographics Detection

## 🎯 **Mục Lục**

1. [Cài Đặt và Setup](#cài-đặt-và-setup)
2. [Chạy Demo Cơ Bản](#chạy-demo-cơ-bản)
3. [Cấu Hình Nâng Cao](#cấu-hình-nâng-cao)
4. [Xử Lý Video](#xử-lý-video)
5. [Webcam Demo](#webcam-demo)
6. [Hiểu Kết Quả](#hiểu-kết-quả)
7. [Troubleshooting](#troubleshooting)
8. [Tips và Tricks](#tips-và-tricks)

---

## 🚀 **Cài Đặt và Setup**

### **Bước 1: Kiểm tra Python**
```bash
python --version
# Cần Python 3.8+
```

### **Bước 2: Cài đặt Dependencies**
```bash
pip install -r requirements.txt
```

### **Bước 3: Tải Models**
```bash
python scripts/download_models.py
```

**Kiểm tra models đã tải:**
```bash
ls models/gender_ages_detection/
# Cần có: opencv_face_detector.pbtxt, opencv_face_detector_uint8.pb, 
#          age_deploy.prototxt, age_net.caffemodel,
#          gender_deploy.prototxt, gender_net.caffemodel
```

---

## 🎮 **Chạy Demo Cơ Bản**

### **Demo 1: Enhanced Demo (Khuyến nghị)**

**Cú pháp cơ bản:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/test_1.mp4" \
  --output "output_enhanced.mp4"
```

**Với webcam:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel
```

### **Demo 2: Simplified Enhanced Demo**

**Cú pháp:**
```bash
python scripts/simplified_enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/test_1.mp4" \
  --output "output_simplified.mp4"
```

### **Demo 3: Legacy Integration**

**Cú pháp:**
```bash
python scripts/legacy_integration_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/test_1.mp4" \
  --output "output_legacy.mp4"
```

---

## ⚙️ **Cấu Hình Nâng Cao**

### **Enhanced Demo - Tất Cả Tham Số**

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
  --gender-age-conf 0.5 \
  --no-display \
  --verbose
```

### **Giải Thích Tham Số**

| Tham Số | Mô Tả | Giá Trị Mặc Định | Khuyến Nghị |
|---------|-------|------------------|-------------|
| `--skip-frames` | Số frame bỏ qua giữa các lần detection chính | 30 | 15-60 |
| `--demographics-skip` | Số frame bỏ qua giữa các lần demographics detection | 30 | 15-60 |
| `--consensus-threshold` | Số predictions cần để tạo demographics ổn định | 2 | 1-5 |
| `--face-conf` | Ngưỡng confidence cho face detection | 0.5 | 0.3-0.8 |
| `--gender-age-conf` | Ngưỡng confidence cho gender/age prediction | 0.5 | 0.3-0.8 |
| `--no-display` | Không hiển thị video (chỉ xử lý) | False | True cho batch processing |
| `--verbose` | Hiển thị log chi tiết | False | True cho debug |

### **Tối Ưu Performance**

**Cho Video Chất Lượng Cao:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "high_quality_video.mp4" \
  --output "output.mp4" \
  --skip-frames 15 \
  --demographics-skip 15 \
  --consensus-threshold 3 \
  --face-conf 0.6 \
  --gender-age-conf 0.6
```

**Cho Performance Cao:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "video.mp4" \
  --output "output.mp4" \
  --skip-frames 60 \
  --demographics-skip 60 \
  --consensus-threshold 1 \
  --face-conf 0.4 \
  --gender-age-conf 0.4
```

---

## 🎥 **Xử Lý Video**

### **Video Formats Hỗ Trợ**
- MP4, AVI, MOV, MKV
- WebM, FLV, WMV

### **Batch Processing**

**Script xử lý nhiều video:**
```bash
#!/bin/bash
for video in data/videos/*.mp4; do
    echo "Processing: $video"
    python scripts/enhanced_demo.py \
      --prototxt detector/MobileNetSSD_deploy.prototxt \
      --model detector/MobileNetSSD_deploy.caffemodel \
      --input "$video" \
      --output "output_$(basename "$video")" \
      --no-display
done
```

### **Video Quality Settings**

**High Quality Output:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "input.mp4" \
  --output "output_hq.mp4" \
  --skip-frames 10 \
  --demographics-skip 10 \
  --consensus-threshold 5
```

**Fast Processing:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "input.mp4" \
  --output "output_fast.mp4" \
  --skip-frames 60 \
  --demographics-skip 60 \
  --consensus-threshold 1
```

---

## 📹 **Webcam Demo**

### **Cơ Bản**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel
```

### **Với Cấu Hình**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --skip-frames 15 \
  --demographics-skip 15 \
  --consensus-threshold 2 \
  --face-conf 0.6 \
  --gender-age-conf 0.6
```

### **Controls**
- `q`: Thoát
- `p`: Pause/Resume
- `s`: Save current frame
- `r`: Reset counters

---

## 📊 **Hiểu Kết Quả**

### **Console Output**

**Trong quá trình xử lý:**
```
2025-10-23 15:39:25,6,up,Male,(25-32),1.00,1.00,1.00
Person up: ID=6, Gender=Male, Age=(25-32), Confidence=1.00
```

**Thống kê cuối:**
```
============================================================
Final Statistics
============================================================
Total people in: 3
Total people out: 4
Current people: 11
Male in: 0, Female in: 0
Male out: 1, Female out: 0
Current male: 5, Current female: 6
Total events: 7

Demographics Statistics:
Objects with demographics: 11
Objects with stable demographics: 2
Average confidence: 0.88
Total predictions: 122
```

### **CSV Reports**

**Demographics Report** (`demographics_report_YYYYMMDD_HHMMSS.csv`):
```csv
Demographics Report,Generated,2025-10-23 15:40:07

Statistics
timestamp,total_male_in,total_female_in,total_male_out,total_female_out,current_male,current_female,total_people_in,total_people_out,current_people
2025-10-23 15:40:07,0,0,1,0,5,6,3,4,11

Events
timestamp,object_id,direction,gender,age,gender_confidence,age_confidence,overall_confidence
2025-10-23 15:39:25,6,up,Male,(25-32),1.00,1.00,1.00
```

**Counting Data** (`utils/data/logs/counting_data.csv`):
```csv
Move In,In Time,Move Out,Out Time,Gender In,Age In,Gender Out,Age Out
3,2025-10-23 15:39,4,2025-10-23 15:40,Male,(25-32),Female,(38-43)
```

### **Video Output**

Video output sẽ có:
- Bounding boxes cho detected people
- Demographics labels (Gender, Age)
- Counting line
- Real-time statistics overlay
- Object IDs

---

## 🔧 **Troubleshooting**

### **Lỗi Thường Gặp**

**1. Models not found:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'models/gender_ages_detection/opencv_face_detector.pbtxt'
```
**Giải pháp:**
```bash
python scripts/download_models.py
```

**2. Low demographics accuracy:**
```
Person up: ID=2, Gender=Unknown, Age=Unknown, Confidence=0.00
```
**Giải pháp:**
```bash
# Giảm confidence thresholds
--face-conf 0.3 --gender-age-conf 0.3

# Hoặc tăng consensus threshold
--consensus-threshold 5
```

**3. Performance issues:**
```
Processing very slow...
```
**Giải pháp:**
```bash
# Tăng skip frames
--skip-frames 60 --demographics-skip 60

# Hoặc disable display
--no-display
```

**4. Memory issues:**
```
MemoryError: Unable to allocate array
```
**Giải pháp:**
```bash
# Giảm video resolution hoặc sử dụng smaller batch
# Hoặc tăng skip frames
--skip-frames 120 --demographics-skip 120
```

### **Debug Mode**

**Bật verbose logging:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "video.mp4" \
  --output "output.mp4" \
  --verbose
```

**Kiểm tra model loading:**
```bash
python -c "
from src.detectors.gender_age_detector import GenderAgeDetector
detector = GenderAgeDetector()
detector.load_models()
print('Models loaded successfully!')
"
```

---

## 💡 **Tips và Tricks**

### **Tối Ưu Accuracy**

1. **Sử dụng consensus threshold cao hơn:**
   ```bash
   --consensus-threshold 5
   ```

2. **Giảm skip frames:**
   ```bash
   --skip-frames 10 --demographics-skip 10
   ```

3. **Tăng confidence thresholds:**
   ```bash
   --face-conf 0.7 --gender-age-conf 0.7
   ```

### **Tối Ưu Performance**

1. **Tăng skip frames:**
   ```bash
   --skip-frames 60 --demographics-skip 60
   ```

2. **Disable display:**
   ```bash
   --no-display
   ```

3. **Sử dụng consensus threshold thấp:**
   ```bash
   --consensus-threshold 1
   ```

### **Batch Processing**

**Script xử lý nhiều video:**
```bash
#!/bin/bash
INPUT_DIR="data/videos"
OUTPUT_DIR="outputs"

mkdir -p "$OUTPUT_DIR"

for video in "$INPUT_DIR"/*.mp4; do
    if [ -f "$video" ]; then
        basename=$(basename "$video" .mp4)
        echo "Processing: $basename"
        
        python scripts/enhanced_demo.py \
          --prototxt detector/MobileNetSSD_deploy.prototxt \
          --model detector/MobileNetSSD_deploy.caffemodel \
          --input "$video" \
          --output "$OUTPUT_DIR/${basename}_processed.mp4" \
          --no-display \
          --skip-frames 30 \
          --demographics-skip 30
    fi
done
```

### **Monitoring và Logging**

**Theo dõi progress:**
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "long_video.mp4" \
  --output "output.mp4" \
  --verbose 2>&1 | tee processing.log
```

**Kiểm tra logs:**
```bash
tail -f utils/data/logs/counting_data.csv
tail -f demographics_report_*.csv
```

---

## 🎯 **Kết Luận**

Hệ thống People Counting với Demographics Detection đã được tối ưu và test kỹ lưỡng. Với hướng dẫn này, bạn có thể:

- ✅ Cài đặt và setup hệ thống
- ✅ Chạy các demo khác nhau
- ✅ Cấu hình parameters cho use case cụ thể
- ✅ Xử lý video và webcam
- ✅ Hiểu và phân tích kết quả
- ✅ Troubleshoot các vấn đề thường gặp
- ✅ Tối ưu performance và accuracy

**Hệ thống sẵn sàng cho production!** 🚀

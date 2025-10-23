# Scripts Directory

## 📋 **Scripts Chính**

### 🎬 **enhanced_demo.py** ⭐ (Khuyến nghị)
**Mô tả**: Demo chính với people counting + demographics detection hoàn chỉnh  
**Tính năng**:
- ✅ People counting với MobileNetSSD
- ✅ Demographics detection (Gender/Age)
- ✅ Consensus logic cho demographics ổn định
- ✅ CSV logging chi tiết
- ✅ Real-time statistics
- ✅ Video output với annotations

**Sử dụng**:
```bash
python scripts/enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/your_video.mp4" \
  --output "output.mp4"
```

### 🎬 **simplified_enhanced_demo.py** 
**Mô tả**: Demo đơn giản với hiển thị gốc được phục hồi  
**Tính năng**:
- ✅ People counting cơ bản
- ✅ Demographics detection đơn giản
- ✅ Hiển thị format gốc
- ✅ Demographics như thông tin bổ sung

**Sử dụng**:
```bash
python scripts/simplified_enhanced_demo.py \
  --prototxt detector/MobileNetSSD_deploy.prototxt \
  --model detector/MobileNetSSD_deploy.caffemodel \
  --input "data/videos/your_video.mp4" \
  --output "output.mp4"
```

### 📥 **download_models.py**
**Mô tả**: Tải các models cần thiết cho demographics detection  
**Tính năng**:
- ✅ Tải face detection models
- ✅ Tải gender classification models  
- ✅ Tải age classification models
- ✅ Checksum verification
- ✅ Automatic retry on failure

**Sử dụng**:
```bash
python scripts/download_models.py
```

### 📊 **measure_baseline.py**
**Mô tả**: Đo baseline performance của hệ thống  
**Tính năng**:
- ✅ Đo accuracy của people counting
- ✅ Đo accuracy của demographics detection
- ✅ Generate performance reports
- ✅ Compare với expected results

**Sử dụng**:
```bash
python scripts/measure_baseline.py
```

### ✅ **verify_migration.py**
**Mô tả**: Verify migration từ hệ thống cũ sang hệ thống mới  
**Tính năng**:
- ✅ Verify model loading
- ✅ Verify functionality
- ✅ Compare results với legacy system
- ✅ Generate migration report

**Sử dụng**:
```bash
python scripts/verify_migration.py
```

---

## 🎯 **Khuyến Nghị Sử Dụng**

### **Cho Production**:
- Sử dụng `enhanced_demo.py` - đầy đủ tính năng và robust

### **Cho Testing/Development**:
- Sử dụng `simplified_enhanced_demo.py` - đơn giản và dễ debug

### **Cho Setup**:
- Chạy `download_models.py` trước khi sử dụng bất kỳ demo nào

### **Cho Quality Assurance**:
- Sử dụng `measure_baseline.py` và `verify_migration.py` để đảm bảo chất lượng

---

## 📚 **Documentation**

- **README_DEMOGRAPHICS.md**: Tổng quan hệ thống
- **USER_GUIDE.md**: Hướng dẫn sử dụng chi tiết
- **PROJECT_SUMMARY.md**: Tổng kết dự án

---

**Last Updated**: 2025-10-23  
**Status**: Production Ready ✅

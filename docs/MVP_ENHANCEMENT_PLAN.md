# MVP Cải Tiến - Phục Hồi Hiển Thị Gốc + Demographics Tracking

## 🎯 **Vấn Đề Hiện Tại:**

1. **Hiển thị bị thay đổi**: Demo hiện tại không giữ nguyên format hiển thị của hệ thống đếm người gốc
2. **Thiếu tracking**: Demographics không được track qua các frame
3. **Thiếu thống kê**: Không có thống kê in_male, in_female như yêu cầu

## 📋 **Kế Hoạch Cải Tiến MVP:**

### **Phase 1.1: Phục Hồi Hiển Thị Gốc**
- [ ] **Giữ nguyên format hiển thị** từ `people_counter.py`:
  - Exit: X (số người ra)
  - Enter: Y (số người vào) 
  - Status: Detecting/Tracking/Waiting
  - Total people inside: Z
  - Prediction border line ở giữa frame
  - Object ID và centroid tracking

### **Phase 1.2: Thêm Demographics Tracking**
- [ ] **Extend TrackableObject** với demographics:
  - `demographics_history`: List các predictions qua frames
  - `final_demographics`: Demographics cuối cùng sau consensus
  - `demographics_confidence`: Confidence score tổng hợp

### **Phase 1.3: Thống Kê Demographics**
- [ ] **Thêm counters**:
  - `total_male_in`: Tổng nam vào
  - `total_female_in`: Tổng nữ vào  
  - `total_male_out`: Tổng nam ra
  - `total_female_out`: Tổng nữ ra
  - `current_male`: Nam hiện tại trong khu vực
  - `current_female`: Nữ hiện tại trong khu vực

### **Phase 1.4: Hiển Thị Bổ Sung**
- [ ] **Thêm thông tin demographics** vào frame:
  - Male In: X, Female In: Y
  - Male Out: A, Female Out: B
  - Current Male: M, Current Female: F
  - Demographics confidence cho mỗi object

### **Phase 1.5: CSV Logging Enhancement**
- [ ] **Mở rộng CSV** với demographics columns:
  - Move In, In Time, Move Out, Out Time
  - Male In, Female In, Male Out, Female Out
  - Demographics details per entry

## 🔧 **Implementation Plan:**

### **Step 1: Tạo Enhanced TrackableObject**
```python
class EnhancedTrackableObject(TrackableObject):
    def __init__(self, objectID, centroid):
        super().__init__(objectID, centroid)
        self.demographics_history = []
        self.final_demographics = None
        self.demographics_confidence = 0.0
        self.demographics_stable_frames = 0
```

### **Step 2: Tạo DemographicsTracker**
```python
class DemographicsTracker:
    def __init__(self, consensus_threshold=5):
        self.consensus_threshold = consensus_threshold
        self.gender_age_detector = GenderAgeDetector()
    
    def update_demographics(self, trackable_object, frame):
        # Detect demographics
        # Add to history
        # Apply consensus logic
        # Update final_demographics
```

### **Step 3: Tạo Enhanced People Counter**
```python
class EnhancedPeopleCounter:
    def __init__(self):
        self.total_male_in = 0
        self.total_female_in = 0
        self.total_male_out = 0
        self.total_female_out = 0
        self.current_male = 0
        self.current_female = 0
    
    def update_counters(self, direction, demographics):
        if direction == "in":
            if demographics.gender == "Male":
                self.total_male_in += 1
                self.current_male += 1
            elif demographics.gender == "Female":
                self.total_female_in += 1
                self.current_female += 1
        # Similar for "out"
```

### **Step 4: Tạo Enhanced Display**
```python
def draw_enhanced_info(frame, counters, status):
    # Original info
    info_status = [
        ("Exit", counters.total_up),
        ("Enter", counters.total_down),
        ("Status", status),
    ]
    
    # Demographics info
    info_demographics = [
        ("Male In", counters.total_male_in),
        ("Female In", counters.total_female_in),
        ("Male Out", counters.total_male_out),
        ("Female Out", counters.total_female_out),
        ("Current Male", counters.current_male),
        ("Current Female", counters.current_female),
    ]
    
    # Draw both sections
```

## 📊 **Expected Output Format:**

### **Video Display:**
```
Exit: 5                    Male In: 3
Enter: 8                   Female In: 5  
Status: Tracking           Male Out: 2
                          Female Out: 3
Total people inside: 3     Current Male: 1
                          Current Female: 2
```

### **CSV Log Format:**
```csv
Move In,In Time,Move Out,Out Time,Male In,Female In,Male Out,Female Out
8,2024-10-23 14:00,5,2024-10-23 14:05,3,5,2,3
```

## 🎯 **Success Criteria:**

- ✅ **Giữ nguyên hiển thị gốc** của people counter
- ✅ **Thêm demographics tracking** qua frames
- ✅ **Thống kê in_male, in_female** chính xác
- ✅ **CSV logging** với demographics columns
- ✅ **Performance** không giảm đáng kể
- ✅ **Backward compatibility** với hệ thống cũ

## 🚀 **Timeline:**

- **Day 1**: Implement Enhanced TrackableObject + DemographicsTracker
- **Day 2**: Implement Enhanced People Counter + Display
- **Day 3**: Implement CSV Logging Enhancement
- **Day 4**: Testing + Integration với legacy system
- **Day 5**: Performance optimization + Final testing

## 📝 **Files to Create/Modify:**

### **New Files:**
- `src/trackers/enhanced_trackable_object.py`
- `src/trackers/demographics_tracker.py`
- `src/counters/enhanced_people_counter.py`
- `src/core/enhanced_people_counter_demographics.py`

### **Modified Files:**
- `src/trackers/base.py` (extend existing)
- `src/utils/demographics_logger.py` (enhance CSV)
- `scripts/enhanced_demo.py` (new demo script)

## 🔍 **Testing Strategy:**

1. **Unit Tests**: Test từng component riêng biệt
2. **Integration Tests**: Test với video test_1.mp4
3. **Regression Tests**: Đảm bảo people counting vẫn hoạt động
4. **Performance Tests**: Đo FPS và memory usage
5. **Accuracy Tests**: So sánh demographics accuracy

---

**Mục tiêu**: Tạo một hệ thống hoàn chỉnh vừa giữ nguyên functionality gốc vừa thêm demographics tracking một cách seamless và professional.

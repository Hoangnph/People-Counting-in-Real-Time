# KẾ HOẠCH FIX KHẨN CẤP - DEMOGRAPHICS DETECTION

## 🚨 VẤN ĐỀ NGHIÊM TRỌNG

### Root Cause Analysis:
1. **Face Detection Model Thất Bại**: Max confidence chỉ 0.127 (threshold = 0.7)
2. **Haar Cascade Cũng Thất Bại**: Không detect được face nào
3. **Video Quality Issues**: Có thể video có chất lượng thấp hoặc lighting kém
4. **Model Mismatch**: Face detection model có thể không phù hợp với video này

### Impact:
- **100% Demographics Detection Failure**: Tất cả đều "Unknown"
- **No Gender/Age Predictions**: Confidence = 0.00
- **Poor User Experience**: Hệ thống không hoạt động như mong đợi

## 📋 KẾ HOẠCH FIX (6 Phases)

### Phase 1: Emergency Face Detection Fix
**Priority: CRITICAL**
- Giảm face confidence threshold từ 0.7 → 0.1
- Thêm fallback Haar Cascade detection
- Implement multiple face detection strategies
- Add face detection debugging logs

### Phase 2: Video Quality Enhancement
**Priority: HIGH**
- Add frame preprocessing (brightness, contrast)
- Implement multiple frame sampling
- Add face detection on multiple scales
- Test với video có chất lượng cao hơn

### Phase 3: Model Validation & Fallback
**Priority: HIGH**
- Validate face detection model với test images
- Implement alternative face detection methods
- Add model performance monitoring
- Create fallback detection pipeline

### Phase 4: Tracking Parameter Optimization
**Priority: MEDIUM**
- Tăng max_missed_frames từ 30 → 60
- Giảm IoU threshold từ 0.3 → 0.2
- Optimize skip_frames strategy
- Improve object persistence

### Phase 5: Demographics Pipeline Enhancement
**Priority: MEDIUM**
- Add confidence-based filtering
- Implement temporal smoothing
- Add face quality assessment
- Improve bbox estimation

### Phase 6: Testing & Validation
**Priority: HIGH**
- Test với multiple video sources
- Validate với ground truth data
- Performance benchmarking
- User acceptance testing

## 🎯 Expected Results After Fix

### Before Fix:
- Face Detection Success: 0%
- Demographics Accuracy: 0%
- User Satisfaction: Very Low

### After Fix:
- Face Detection Success: 70%+
- Demographics Accuracy: 60%+
- User Satisfaction: Acceptable

## ⚡ Immediate Actions Required

1. **URGENT**: Giảm face confidence threshold
2. **URGENT**: Thêm Haar Cascade fallback
3. **HIGH**: Test với video chất lượng cao
4. **HIGH**: Add debugging logs
5. **MEDIUM**: Optimize tracking parameters

## 📊 Success Metrics

- Face Detection Rate: > 70%
- Demographics Accuracy: > 60%
- False Positive Rate: < 20%
- System Stability: > 95%

## 🚀 Implementation Timeline

- **Phase 1-2**: 2 hours (Emergency fixes)
- **Phase 3-4**: 4 hours (Core improvements)
- **Phase 5-6**: 2 hours (Testing & validation)
- **Total**: 8 hours

## 📝 Notes

- Focus on getting basic functionality working first
- Prioritize face detection over advanced features
- Test extensively với multiple video sources
- Document all changes for future reference

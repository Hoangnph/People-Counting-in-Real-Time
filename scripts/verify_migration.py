#!/usr/bin/env python3
"""Verify migration completeness."""

from pathlib import Path
import json

def verify_structure():
    """Check all expected directories and files exist."""
    required_dirs = [
        'legacy/old_scripts', 'legacy/tracker', 'legacy/utils', 'legacy/docs',
        'data/outputs', 'data/videos', 'data/logs', 'data/models',
        'tests/integration', 'tests/fixtures',
        'docs/plans', 'docs/guides', 'docs/api',
        'scripts'
    ]

    required_files = [
        'requirements.txt',
        'legacy/README.md',
        'tests/fixtures/expected_results.json',
        'scripts/measure_baseline.py',
        'scripts/verify_migration.py'
    ]

    missing_dirs = [d for d in required_dirs if not Path(d).exists()]
    missing_files = [f for f in required_files if not Path(f).exists()]

    if missing_dirs or missing_files:
        print("❌ Migration incomplete!")
        if missing_dirs:
            print(f"Missing directories: {missing_dirs}")
        if missing_files:
            print(f"Missing files: {missing_files}")
        return False

    print("✅ Migration structure verified!")
    return True

def verify_legacy_files():
    """Check that legacy files are properly moved."""
    legacy_scripts = [
        'people_counter.py', 'enhanced_people_counter.py', 'people_counter_complete.py',
        'quick_start.py', 'run_demo.py', 'fine_tune_ssd.py', 'train_new_object.py',
        'yolo_integration.py'
    ]
    
    missing_scripts = []
    for script in legacy_scripts:
        if not Path(f'legacy/old_scripts/{script}').exists():
            missing_scripts.append(script)
    
    if missing_scripts:
        print(f"❌ Missing legacy scripts: {missing_scripts}")
        return False
    
    print("✅ All legacy scripts moved successfully!")
    return True

def verify_test_data():
    """Check test data exists."""
    test_video = Path('data/videos/test_1.mp4')
    expected_results = Path('tests/fixtures/expected_results.json')
    
    if not test_video.exists():
        print("❌ Test video not found!")
        return False
    
    if not expected_results.exists():
        print("❌ Expected results file not found!")
        return False
    
    # Verify expected results format
    try:
        with open(expected_results) as f:
            data = json.load(f)
        if 'test_1.mp4' not in data:
            print("❌ Expected results missing test_1.mp4 data!")
            return False
    except json.JSONDecodeError:
        print("❌ Expected results file is invalid JSON!")
        return False
    
    print("✅ Test data verified!")
    return True

def verify_baseline_metrics():
    """Check baseline metrics exist."""
    baseline_file = Path('tests/fixtures/baseline_metrics.json')
    
    if not baseline_file.exists():
        print("⚠️  Baseline metrics not found - run measure_baseline.py first")
        return False
    
    try:
        with open(baseline_file) as f:
            metrics = json.load(f)
        
        required_keys = ['fps', 'processing_time', 'memory_avg', 'total_in', 'total_out']
        missing_keys = [key for key in required_keys if key not in metrics]
        
        if missing_keys:
            print(f"❌ Baseline metrics missing keys: {missing_keys}")
            return False
        
        print("✅ Baseline metrics verified!")
        return True
        
    except json.JSONDecodeError:
        print("❌ Baseline metrics file is invalid JSON!")
        return False

def main():
    """Run all verification checks."""
    print("🔍 Verifying migration completeness...")
    print("=" * 50)
    
    checks = [
        ("Directory Structure", verify_structure),
        ("Legacy Files", verify_legacy_files),
        ("Test Data", verify_test_data),
        ("Baseline Metrics", verify_baseline_metrics)
    ]
    
    passed = 0
    total = len(checks)
    
    for name, check_func in checks:
        print(f"\n📋 {name}:")
        if check_func():
            passed += 1
        else:
            print(f"   Status: FAILED")
    
    print("\n" + "=" * 50)
    print(f"📊 Verification Results: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 Migration verification SUCCESSFUL!")
        return True
    else:
        print("⚠️  Migration verification INCOMPLETE!")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)

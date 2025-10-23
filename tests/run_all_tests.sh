#!/bin/bash
"""Run all integration tests and generate reports."""

set -e  # Exit on any error

echo "🧪 Running All Integration Tests"
echo "================================="

# Create reports directory
mkdir -p tests/reports

# Run tests with coverage and HTML report
echo "📊 Running tests with coverage..."
pytest tests/integration/ \
    --cov=legacy \
    --cov-report=html:tests/reports/coverage-report \
    --cov-report=term \
    --html=tests/reports/pytest-report.html \
    --self-contained-html \
    --timeout=300 \
    -v

# Check if all tests passed
if [ $? -eq 0 ]; then
    echo "✅ All tests PASSED!"
    
    # Generate summary
    echo "📋 Test Summary:" > tests/reports/test_summary.txt
    echo "=================" >> tests/reports/test_summary.txt
    echo "Date: $(date)" >> tests/reports/test_summary.txt
    echo "Status: ALL TESTS PASSED" >> tests/reports/test_summary.txt
    echo "Coverage Report: tests/reports/coverage-report/index.html" >> tests/reports/test_summary.txt
    echo "Test Report: tests/reports/pytest-report.html" >> tests/reports/test_summary.txt
    
else
    echo "❌ Some tests FAILED!"
    echo "📋 Check reports in tests/reports/ for details"
    exit 1
fi

echo "🎉 Test execution completed!"
echo "📁 Reports saved in tests/reports/"

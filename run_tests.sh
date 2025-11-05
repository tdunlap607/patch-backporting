#!/bin/bash
# Test runner script for PortGPT
# Runs all unit tests for Python support

set -e

echo "=========================================="
echo "Running PortGPT Python Support Tests"
echo "=========================================="
echo ""

# Activate virtual environment if it exists
if [ -d ".venv" ]; then
    source .venv/bin/activate
    echo "✓ Using virtual environment"
else
    echo "⚠ No virtual environment found. Creating one..."
    python3 -m venv .venv
    source .venv/bin/activate
    echo "✓ Installing dependencies..."
    pip install -q rich GitPython Levenshtein langchain langchain-openai langchain-core pyyaml
fi

echo ""
echo "Running tests..."
echo ""

# Run python_symbols tests
echo "📦 Testing python_symbols.py..."
cd test
python test_python_symbols.py
echo "✅ python_symbols tests passed!"
echo ""

# Run python_validator tests
echo "📦 Testing python_validator.py..."
python test_python_validator.py
echo "✅ python_validator tests passed!"
echo ""

# Run integration tests
echo "📦 Testing Python project integration..."
python test_python_project_integration.py
echo "✅ Integration tests passed!"
echo ""

cd ..

echo "=========================================="
echo "✅ All tests passed!"
echo "=========================================="

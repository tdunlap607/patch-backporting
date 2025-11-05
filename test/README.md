# Test Suite for PortGPT Python Support

This directory contains comprehensive unit tests for the Python language support added to PortGPT.

## Test Files

### 1. test_python_symbols.py (15 tests)

Tests the AST-based symbol extraction functionality for Python files.

**Test Classes:**
- `TestPythonSymbolExtractor`: Tests the AST visitor class
  - Extracting functions, classes, methods, async functions
  - Handling nested classes
  - Multiple symbol extraction

- `TestExtractPythonSymbols`: Tests repository-wide symbol extraction
  - Extracting from repositories with Python files
  - Handling syntax errors gracefully
  - Ignoring non-Python files
  - Handling empty repositories

- `TestFindSymbolInFile`: Tests finding symbols in individual files
  - Finding functions and classes
  - Handling non-existent files
  - Handling syntax errors

### 2. test_python_validator.py (20 tests)

Tests Python syntax validation and patch validation functionality.

**Test Classes:**
- `TestValidatePythonSyntax`: Tests syntax validation
  - Valid Python syntax
  - Syntax errors (missing parentheses, etc.)
  - Indentation errors
  - Non-existent files
  - Empty files

- `TestGetModifiedPythonFiles`: Tests patch parsing
  - Single and multiple file extraction
  - Files in subdirectories
  - Ignoring non-Python files
  - Handling duplicates

- `TestValidatePythonPatch`: Tests complete patch validation
  - Patches with valid files
  - Patches with syntax errors
  - Patches with no Python files

- `TestRunPythonTests`: Tests test execution
  - Missing test scripts
  - Successful test runs
  - Failed test runs

- `TestRunPythonPoC`: Tests PoC execution
  - Missing PoC scripts
  - Successful PoC (vulnerability fixed)
  - Failed PoC (vulnerability still exists)

### 3. test_python_project_integration.py (11 tests)

Integration tests for Python support in the Project class.

**Test Classes:**
- `TestProjectPythonSupport`: Tests Project class Python integration
  - Project type defaults and configuration
  - Case-insensitive project types
  - Python vs C/C++ dispatch in `_prepare()`
  - Python validator dispatch in `_compile_patch()`
  - Language-aware messaging

- `TestProjectLocateSymbol`: Tests symbol localization
  - Locating exact symbols
  - Finding similar symbols (fuzzy matching)

- `TestProjectValidation`: Tests validation workflow
  - Validation flag initialization
  - Tool generation and structure

## Running Tests

### Run All Tests

```bash
# From project root
./run_tests.sh
```

### Run Individual Test Files

```bash
# Activate virtual environment
source ../.venv/bin/activate

# Run specific test file
python test_python_symbols.py
python test_python_validator.py
python test_python_project_integration.py

# Run with verbose output
python test_python_symbols.py -v
```

### Run Specific Test Class or Method

```bash
python -m unittest test_python_symbols.TestPythonSymbolExtractor
python -m unittest test_python_symbols.TestPythonSymbolExtractor.test_extract_function
```

## Test Statistics

- **Total Tests**: 46
- **Test Files**: 3
- **Test Classes**: 8
- **Coverage Areas**:
  - Symbol extraction and AST parsing
  - Syntax validation
  - Patch parsing and validation
  - Test/PoC execution
  - Project class integration
  - Language dispatch logic

## Dependencies

Tests require the following packages (installed via requirements.txt):
- Python standard library (unittest, ast, tempfile, os)
- rich (for logging)
- GitPython (for git operations)
- Levenshtein (for fuzzy matching)
- langchain, langchain-openai, langchain-core (for LLM integration)
- PyYAML (for config parsing)

## Test Design

### Mocking Strategy

Tests use Python's `unittest.mock` to:
- Mock git repositories and file access
- Mock subprocess calls (for ctags, test execution)
- Isolate units under test
- Avoid external dependencies

### Temporary Files

Tests that need real files use Python's `tempfile` module to:
- Create temporary files and directories
- Automatically clean up after tests
- Ensure tests don't affect the file system

### Assertions

Tests use standard unittest assertions:
- `assertEqual`, `assertNotEqual`
- `assertTrue`, `assertFalse`
- `assertIn`, `assertNotIn`
- `assertIsNone`, `assertIsNotNone`

## Adding New Tests

When adding new Python support features:

1. Add unit tests to the appropriate test file
2. Follow existing naming conventions: `test_<feature_name>`
3. Include docstrings explaining what is being tested
4. Use mocks to isolate the unit under test
5. Clean up temporary resources in `tearDown()`
6. Run all tests to ensure no regressions

## Continuous Integration

These tests can be integrated into CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run Tests
  run: |
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cd test
    python test_python_symbols.py
    python test_python_validator.py
    python test_python_project_integration.py
```

## Known Issues

- Some tests may produce warnings about invalid escape sequences in `utils.py`
- These warnings are from the existing codebase, not the new Python support code

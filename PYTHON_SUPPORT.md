# Python Support for PortGPT

This document describes the Python language support added to PortGPT.

## Overview

PortGPT now supports automatic patch backporting for Python projects in addition to C/C++ projects. The implementation uses AST-based symbol extraction and syntax validation instead of ctags and compilation.

## Architecture

### New Modules

1. **`src/tools/python_symbols.py`**
   - AST-based symbol extraction for Python files
   - Extracts functions, classes, methods, and async functions
   - Replaces ctags functionality for Python projects

2. **`src/tools/python_validator.py`**
   - Python syntax validation using AST parsing
   - Identifies modified `.py` files in patches
   - Provides detailed error messages with line numbers
   - Replaces compilation step for Python projects

### Modified Modules

1. **`src/tools/project.py`**
   - Added `project_type` attribute (defaults to "c" for backward compatibility)
   - Updated `_prepare()` to use AST parsing for Python projects
   - Added `_validate_python_patch()` method for Python validation
   - Updated `_compile_patch()` to dispatch to Python validator
   - Updated `_run_testcase()` to work with both languages

2. **`src/backporting.py`**
   - Loads `project_type` from config file
   - Passes project type to Project class

3. **`src/agent/prompt.py`**
   - Added `get_system_prompt()` function for language-aware prompts
   - Added `get_patch_example()` function for language-specific examples
   - Maintains backward compatibility with original `SYSTEM_PROMPT`

4. **`src/agent/invoke_llm.py`**
   - Uses language-aware prompts based on project type
   - Generates appropriate examples for Python or C/C++

### New Files

1. **`src/example_python.yml`**
   - Example configuration for Python projects
   - Shows required `project_type: python` setting

2. **`PYTHON_SUPPORT.md`** (this file)
   - Documentation for Python support

## Usage

### Configuration

Add `project_type: python` to your YAML config file:

```yaml
project: my-python-project
project_type: python  # Required for Python projects
project_url: https://github.com/example/my-python-project
# ... rest of config
```

### Symbol Localization

Python projects use AST parsing to extract:
- Top-level functions: `def my_function():`
- Classes: `class MyClass:`
- Methods: `def method(self):` (stored as both `ClassName.method` and `method`)
- Async functions: `async def async_function():`

### Validation Process

For Python projects, the validation chain is:

1. **Apply Patch**: Same as C/C++ (git apply)
2. **Syntax Validation**: Parse all modified `.py` files with AST
3. **Test Execution**: Run `test.sh` (if present)
4. **PoC Execution**: Run `poc.sh` (if present)

### Test Scripts

Example `test.sh` for Python:
```bash
#!/bin/bash
pytest tests/ -v
```

Example `poc.sh` for Python:
```bash
#!/bin/bash
python3 poc.py
```

## Design Decisions

### Why AST Parsing?

1. **Accuracy**: AST parsing is more accurate than regex/text-based symbol extraction
2. **Python-native**: Uses Python's built-in `ast` module
3. **No external dependencies**: Doesn't require ctags for Python files
4. **Rich information**: Can extract detailed symbol information (classes, methods, etc.)

### Why Not Compile?

Python is interpreted, so compilation isn't necessary or meaningful. Instead:
- Syntax validation catches parse errors
- Test execution catches runtime errors
- PoC execution verifies the vulnerability fix

### Backward Compatibility

All changes maintain backward compatibility:
- `project_type` defaults to "c" if not specified
- Existing C/C++ configs work without modification
- Original `SYSTEM_PROMPT` variable still exists

## Extending to Other Languages

The architecture makes it easy to add support for more languages:

1. Add language-specific symbol extractor (like `python_symbols.py`)
2. Add language-specific validator (like `python_validator.py`)
3. Update `_prepare()` to dispatch based on `project_type`
4. Update `_compile_patch()` to dispatch to appropriate validator
5. Add language-specific examples to `get_system_prompt()` and `get_patch_example()`

Potential future languages:
- Go: Use `go/parser` package
- Rust: Use `syn` crate for parsing
- Java: Use JavaParser
- JavaScript/TypeScript: Use Babel or TypeScript compiler API

## Testing

To test Python support:

1. Prepare a Python project with a security patch
2. Create a YAML config with `project_type: python`
3. Set up `test.sh` and `poc.sh` scripts
4. Run: `python3 backporting.py --config your_config.yml --debug`

## Limitations

Current limitations:
- No import validation (doesn't check if imported modules exist)
- No type checking (could add mypy integration)
- No linting (could add pylint/flake8 integration)

These could be added in future versions if needed.

## Files Changed

- `src/tools/project.py` - Core logic for language support
- `src/tools/python_symbols.py` - NEW: Python symbol extraction
- `src/tools/python_validator.py` - NEW: Python validation
- `src/backporting.py` - Load project type from config
- `src/agent/prompt.py` - Language-aware prompts
- `src/agent/invoke_llm.py` - Use language-aware prompts
- `src/example_python.yml` - NEW: Python config example
- `README.md` - Updated documentation
- `PYTHON_SUPPORT.md` - NEW: This file

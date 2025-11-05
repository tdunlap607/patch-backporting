# Complete Guide: Backporting Security Patches to Python Projects with PortGPT

This guide walks you through the entire process of using PortGPT to backport a security patch from a newer version of a Python project to an older version.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Understanding the Backporting Scenario](#understanding-the-backporting-scenario)
4. [Step-by-Step Process](#step-by-step-process)
5. [Complete Example](#complete-example)
6. [Troubleshooting](#troubleshooting)
7. [Best Practices](#best-practices)

## Prerequisites

Before starting, you need:

- **Python 3.8+** installed on your system
- **Git** installed and configured
- **OpenAI API key** (for GPT-4 access)
- **The target Python project** you want to backport a patch to
- **Knowledge of the vulnerability**: CVE number, affected versions, fix commit

## Installation

### Step 1: Clone PortGPT

```bash
# Clone the PortGPT repository
git clone https://github.com/tdunlap607/patch-backporting
cd patch-backporting
```

### Step 2: Set Up Virtual Environment

```bash
# Create a virtual environment
python3 -m venv .venv

# Activate the virtual environment
source .venv/bin/activate  # On macOS/Linux
```

### Step 3: Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

**Required packages include**:
- `rich` - For beautiful terminal output
- `GitPython` - For git operations
- `Levenshtein` - For fuzzy symbol matching
- `langchain`, `langchain-openai`, `langchain-core` - For LLM integration
- `PyYAML` - For config file parsing

### Step 4: Verify Installation

```bash
# Run the test suite to verify everything is working
./run_tests.sh
```

You should see:
```
✅ All tests passed!
```

## Understanding the Backporting Scenario

PortGPT helps you with this scenario:

```
                Version A           Version A (Fixed)
  ┌───┐         ┌───┐              ┌───┐
  │   ├────────►│   ├─────────────►│   │  ← Security patch applied here
  └─┬─┘         └───┘              └───┘
    │
    │
    │           Version B
    │           ┌───┐
    └──────────►│   ├─────────────► ??   ← We want to apply the patch here
                └───┘
```

**What you have**:
- **Version A**: A newer version before the security fix
- **Version A (Fixed)**: The same newer version with the security fix applied
- **Version B**: An older version that has the same vulnerability

**What PortGPT does**:
- Analyzes the patch that fixed Version A
- Adapts that patch to work on Version B (which may have different code structure)
- Generates a backported patch for Version B

## Step-by-Step Process

### Step 1: Clone the Target Python Project

First, clone the Python project you want to backport a patch to:

```bash
# Create a working directory
mkdir -p ~/backports
cd ~/backports

# Clone the target project
git clone https://github.com/example/vulnerable-python-app
cd vulnerable-python-app
```

### Step 2: Identify the Git Commits

You need to find three specific git commits:

#### A. Find the Security Fix Commit (new_patch)

```bash
# Search for the CVE or security fix in git history
git log --oneline --all | grep -i "cve-2024-12345"
# OR
git log --oneline --all | grep -i "security fix"
# OR check the project's security advisories/changelog
```

Example output:
```
abc123d Fix CVE-2024-12345: Prevent path traversal in file upload
```

Note the commit hash: `abc123d`

#### B. Find the Commit Before the Fix (new_patch_parent)

```bash
# Get the parent commit of the security fix
git log --oneline abc123d^..abc123d

# OR use git parent notation
git show abc123d^
```

Note the parent commit hash, e.g., `789abc1`

#### C. Find the Target Older Version (target_release)

```bash
# List all tags to find the older version
git tag -l

# OR find a specific release commit
git log --oneline --all | grep -i "release 1.5.0"
```

For example, if you want to backport to version 1.5.0:
```bash
git show-ref --tags | grep "v1.5.0"
```

Note the commit hash, e.g., `456def7`

### Step 3: Create the Patch Dataset Directory

Create a directory structure to hold your test scripts and PoC:

```bash
# Create the directory
mkdir -p ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345
cd ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345
```

### Step 4: Create the test.sh Script

The `test.sh` script tells PortGPT how to run your project's test suite.

#### Understanding test.sh

- **Purpose**: Verify that the backported patch doesn't break existing functionality
- **Input**: Receives the project directory as the first argument (`$1`)
- **Expected behavior**:
  - Exit code `0` = tests passed
  - Exit code `non-zero` = tests failed

#### Example test.sh for pytest

```bash
#!/bin/bash
# test.sh - Run tests to verify the patch doesn't break functionality

set -e  # Exit on any error

PROJECT_DIR=$1

echo "============================================"
echo "Running tests for backported patch..."
echo "============================================"

cd "$PROJECT_DIR"

# Install the project in development mode
echo "Installing project dependencies..."
pip install -e . -q

# Run the test suite with pytest
echo "Running pytest..."
pytest tests/ -v --tb=short

# Check exit code
if [ $? -eq 0 ]; then
    echo "✅ All tests passed!"
    exit 0
else
    echo "❌ Tests failed!"
    exit 1
fi
```

#### Example test.sh for unittest

```bash
#!/bin/bash
# test.sh - Run tests using Python's unittest framework

set -e

PROJECT_DIR=$1

echo "============================================"
echo "Running tests for backported patch..."
echo "============================================"

cd "$PROJECT_DIR"

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt -q

# Run unittest discover
echo "Running unittest..."
python -m unittest discover tests/ -v

if [ $? -eq 0 ]; then
    echo "✅ All tests passed!"
    exit 0
else
    echo "❌ Tests failed!"
    exit 1
fi
```

#### Example test.sh for Custom Test Runner

```bash
#!/bin/bash
# test.sh - Run custom test script

set -e

PROJECT_DIR=$1

cd "$PROJECT_DIR"

# Install dependencies
pip install -r requirements.txt -q

# Run custom test script
python run_tests.py --verbose

exit $?
```

#### Make test.sh Executable

```bash
chmod +x test.sh
```

### Step 5: Create the poc.sh Script

The `poc.sh` script tells PortGPT how to verify that the vulnerability is fixed.

#### Understanding poc.sh

- **Purpose**: Verify that the security vulnerability no longer exists
- **Input**: Receives the project directory as the first argument (`$1`)
- **Expected behavior**:
  - Exit code `0` = vulnerability is fixed (PoC doesn't trigger the bug)
  - Exit code `non-zero` = vulnerability still exists (PoC triggers the bug)

#### Step 5a: Create the PoC Python Script

First, create a `poc.py` script that attempts to exploit the vulnerability:

```python
#!/usr/bin/env python3
"""
poc.py - Proof of Concept for CVE-2024-12345

This script attempts to exploit a path traversal vulnerability
in the file upload function. If the vulnerability exists, the
script will successfully read /etc/passwd (or similar sensitive file).
"""

import sys
import os

# Import the vulnerable module
try:
    from vulnerable_app import FileUploader
except ImportError:
    print("ERROR: Could not import vulnerable_app")
    sys.exit(1)


def test_path_traversal():
    """
    Attempt to exploit path traversal vulnerability.

    Returns:
        True if vulnerability exists (exploit succeeded)
        False if vulnerability is fixed (exploit failed)
    """
    uploader = FileUploader()

    # Try to traverse outside the upload directory
    malicious_filename = "../../../etc/passwd"

    try:
        # This should be blocked if patched correctly
        result = uploader.upload_file(malicious_filename, b"dummy content")

        # If we got here, check if we actually wrote outside the upload dir
        if "/etc/passwd" in result.get("path", ""):
            print(f"❌ VULNERABLE: Path traversal succeeded!")
            print(f"   File was written to: {result['path']}")
            return True
        else:
            print(f"✅ SAFE: Path traversal was blocked")
            print(f"   File was written to: {result['path']}")
            return False

    except ValueError as e:
        # Expected exception when vulnerability is patched
        if "invalid path" in str(e).lower() or "path traversal" in str(e).lower():
            print(f"✅ SAFE: Path traversal attempt raised ValueError: {e}")
            return False
        else:
            # Unexpected error
            print(f"⚠️  Unexpected ValueError: {e}")
            raise

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        raise


def main():
    print("=" * 60)
    print("Running PoC for CVE-2024-12345: Path Traversal")
    print("=" * 60)
    print()

    is_vulnerable = test_path_traversal()

    print()
    print("=" * 60)

    if is_vulnerable:
        print("RESULT: Vulnerability still exists!")
        print("=" * 60)
        sys.exit(1)  # Non-zero exit = vulnerability exists
    else:
        print("RESULT: Vulnerability is fixed!")
        print("=" * 60)
        sys.exit(0)  # Zero exit = vulnerability is fixed


if __name__ == "__main__":
    main()
```

#### Step 5b: Create the poc.sh Script

Now create the `poc.sh` script that runs the PoC:

```bash
#!/bin/bash
# poc.sh - Run Proof of Concept to verify vulnerability is fixed

set -e

PROJECT_DIR=$1
ERROR_MESSAGE=$2  # Expected error message from config (optional)

echo "============================================"
echo "Running PoC for CVE-2024-12345..."
echo "============================================"

cd "$PROJECT_DIR"

# Install project dependencies
echo "Installing dependencies..."
pip install -e . -q

# Run the PoC script
echo "Running poc.py..."
python ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345/poc.py

# Capture exit code
POC_EXIT_CODE=$?

if [ $POC_EXIT_CODE -eq 0 ]; then
    echo "✅ PoC passed: Vulnerability is fixed!"
    exit 0
else
    echo "❌ PoC failed: Vulnerability still exists!"
    exit 1
fi
```

#### Alternative: Simpler poc.sh Using Error Messages

If the vulnerability always produces a specific error message, you can check for it:

```bash
#!/bin/bash
# poc.sh - Check if vulnerability is fixed by looking for error message

set -e

PROJECT_DIR=$1
ERROR_MESSAGE=$2

cd "$PROJECT_DIR"

# Install dependencies
pip install -e . -q

# Run the exploit attempt and capture output
OUTPUT=$(python exploit_attempt.py 2>&1) || true

# Check if the expected error message appears
if echo "$OUTPUT" | grep -q "$ERROR_MESSAGE"; then
    echo "❌ PoC failed: Vulnerability still exists!"
    echo "Found error message: $ERROR_MESSAGE"
    exit 1
else
    echo "✅ PoC passed: Vulnerability is fixed!"
    exit 0
fi
```

#### Make poc.sh Executable

```bash
chmod +x poc.sh
```

### Step 6: Create the Configuration File

Create a YAML configuration file that tells PortGPT about your backporting task.

```bash
cd ~/patch-backporting/src
nano my_python_backport.yml
```

#### Configuration File Template

```yaml
# Project Information
project: vulnerable-python-app
project_type: python  # REQUIRED for Python projects!
project_url: https://github.com/example/vulnerable-python-app

# Git Commit IDs
new_patch: abc123def456789abc123def456789abc123def4  # Commit with the security fix
new_patch_parent: 789abc123def456789abc123def456789abc123d  # Commit before the fix
target_release: 456789abc123def456789abc123def456789abc1  # Old version needing the fix

# Vulnerability Information
tag: CVE-2024-12345
error_message: "ValueError: invalid path"  # Expected error message when vulnerability exists
sanitizer: ""  # Optional for Python (used for C/C++ projects)

# API Configuration
openai_key: sk-proj-your-openai-api-key-here  # Your OpenAI API key

# Directory Paths
project_dir: ~/backports/vulnerable-python-app  # Path to cloned project
patch_dataset_dir: ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345/  # Path to test.sh and poc.sh
```

#### Configuration Fields Explained

| Field | Required | Description |
|-------|----------|-------------|
| `project` | Yes | Name of the project (for logging/identification) |
| `project_type` | **Yes** | Must be `python` for Python projects |
| `project_url` | Yes | Git repository URL |
| `new_patch` | Yes | Commit hash where security fix was applied |
| `new_patch_parent` | Yes | Commit hash before the security fix |
| `target_release` | Yes | Commit hash of the older version to backport to |
| `tag` | Yes | CVE identifier or vulnerability tag |
| `error_message` | Optional | Error message that indicates vulnerability exists |
| `sanitizer` | Optional | Leave empty for Python (used for C/C++ projects) |
| `openai_key` | Yes | Your OpenAI API key for GPT-4 access |
| `project_dir` | Yes | Absolute path to cloned project repository |
| `patch_dataset_dir` | Yes | Absolute path to directory containing test.sh and poc.sh |

#### Getting an OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the key and paste it into the config file
5. **Note**: PortGPT uses GPT-4, which requires a paid OpenAI account

### Step 7: Run PortGPT

Now you're ready to run the backporting process!

```bash
cd ~/patch-backporting/src
python backporting.py --config my_python_backport.yml --debug
```

#### Command Line Options

- `--config <file>`: Path to your configuration YAML file (required)
- `--debug`: Enable debug logging for detailed output (optional but recommended)

### Step 8: Monitor the Process

PortGPT will go through several stages:

#### Stage 0: Initialization

```
[INFO] Loading configuration from my_python_backport.yml
[INFO] Project type: python
[INFO] Initializing project: vulnerable-python-app
[INFO] Repository URL: https://github.com/example/vulnerable-python-app
```

#### Stage 1: Symbol Extraction

```
[INFO] Extracting Python symbols using AST for ref abc123...
[INFO] Found symbols: upload_file, FileUploader, validate_path, ...
[INFO] Extracting Python symbols using AST for ref 456def7...
[INFO] Found symbols: upload_file, FileUploader, check_path, ...
```

PortGPT uses AST (Abstract Syntax Tree) parsing to find all functions, classes, and methods in both versions.

#### Stage 2: Patch Analysis

```
[INFO] Analyzing security patch...
[INFO] Found 3 hunks in patch
[INFO] Hunk 1: Modifies function 'upload_file' in file_handler.py
[INFO] Hunk 2: Adds function 'validate_path' in validators.py
[INFO] Hunk 3: Modifies class 'FileUploader' in uploader.py
```

#### Stage 3: Per-Hunk Adaptation

```
[INFO] Starting Stage 1: Per-Hunk Adaptation
[INFO] Processing hunk 1/3...
[INFO] Locating symbol 'upload_file' in target version...
[INFO] Found at file_handler.py:156
[INFO] Calling GPT-4 to adapt hunk...
[INFO] ✓ Hunk adapted successfully
[INFO] ✓ Python syntax validation passed
```

This is where GPT-4 analyzes each code change and adapts it to work with the older version's code structure.

#### Stage 4: Patch Combination & Validation

```
[INFO] Starting Stage 2: Final Patch Combination
[INFO] Combining all adapted hunks...
[INFO] Validating Python syntax for all modified files...
[INFO] ✓ file_handler.py: Valid syntax
[INFO] ✓ validators.py: Valid syntax
[INFO] ✓ uploader.py: Valid syntax
[INFO] Running test.sh...
[INFO] ✓ Tests passed!
[INFO] Running poc.sh...
[INFO] ✓ PoC passed - vulnerability is fixed!
```

#### Stage 5: Completion

```
[SUCCESS] Backporting completed successfully!
[INFO] Backported patch saved to:
       ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345/backported.patch
[INFO] Total API cost: $0.45
[INFO] Total time: 2m 34s
```

### Step 9: Review the Backported Patch

After PortGPT completes, review the generated patch:

```bash
cd ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345
cat backported.patch
```

Example patch output:
```diff
diff --git a/file_handler.py b/file_handler.py
index 1234567..abcdefg 100644
--- a/file_handler.py
+++ b/file_handler.py
@@ -154,6 +154,10 @@ def upload_file(filename, content):
     """Upload a file to the upload directory."""
     upload_path = os.path.join(UPLOAD_DIR, filename)

+    # Validate path to prevent traversal
+    if not validate_path(upload_path):
+        raise ValueError("Invalid path: potential path traversal detected")
+
     with open(upload_path, 'wb') as f:
         f.write(content)

diff --git a/validators.py b/validators.py
index abcdefg..1234567 100644
--- a/validators.py
+++ b/validators.py
@@ -45,6 +45,23 @@ def validate_filename(filename):
     return True


+def validate_path(path):
+    """
+    Validate that a path doesn't contain traversal attempts.
+
+    Args:
+        path: The path to validate
+
+    Returns:
+        True if path is safe, False otherwise
+    """
+    # Normalize the path and check for traversal
+    normalized = os.path.normpath(path)
+    if ".." in normalized or normalized.startswith("/"):
+        return False
+    return True
+
+
 def validate_content(content):
     """Validate file content."""
     # ... rest of function
```

### Step 10: Apply and Test the Patch Manually

Before deploying, manually verify the patch:

```bash
# Navigate to your project
cd ~/backports/vulnerable-python-app

# Checkout the target version
git checkout 456789abc123def456789abc123def456789abc1

# Create a new branch
git checkout -b backport-cve-2024-12345

# Apply the backported patch
git apply ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345/backported.patch

# Check the status
git status
git diff
```

#### Run Tests Manually

```bash
# Run the test suite
pytest tests/ -v

# Run the PoC
python ~/backports/patch_dataset/vulnerable-python-app/CVE-2024-12345/poc.py
```

#### Manual Code Review

Review the changes to ensure:
- ✅ The patch applies cleanly
- ✅ The logic matches the original security fix
- ✅ No unintended side effects
- ✅ Code style matches the project conventions
- ✅ Tests pass
- ✅ PoC confirms vulnerability is fixed

### Step 11: Commit and Deploy

Once verified, commit the changes:

```bash
git add .
git commit -m "Backport CVE-2024-12345 security fix to v1.5.0

This backports the security fix from commit abc123d to version 1.5.0.
The patch prevents path traversal in file upload functionality.

Fixes: CVE-2024-12345"

# Push to your fork or create a pull request
git push origin backport-cve-2024-12345
```

## Complete Example

Here's a complete end-to-end example using a hypothetical project.

### Scenario

**Project**: `flask-file-manager` (a Flask-based file management app)
**Vulnerability**: CVE-2024-99999 - Path traversal in file upload
**Goal**: Backport the security fix from version 2.0 to version 1.5

### Step-by-Step Execution

#### 1. Clone and Inspect

```bash
cd ~/backports
git clone https://github.com/example/flask-file-manager
cd flask-file-manager

# Find the security fix commit
git log --oneline --all | grep -i "cve-2024-99999"
# Output: abc123d Fix CVE-2024-99999: Prevent path traversal

# Get the parent commit
git rev-parse abc123d^
# Output: 789abc1

# Find version 1.5 commit
git show-ref --tags | grep "v1.5.0"
# Output: 456def7 refs/tags/v1.5.0
```

#### 2. Create Directory Structure

```bash
mkdir -p ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999
cd ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999
```

#### 3. Create test.sh

```bash
cat > test.sh << 'EOF'
#!/bin/bash
set -e

PROJECT_DIR=$1
cd "$PROJECT_DIR"

echo "Installing dependencies..."
pip install -e . -q
pip install pytest pytest-flask -q

echo "Running tests..."
pytest tests/ -v --tb=short

if [ $? -eq 0 ]; then
    echo "✅ All tests passed!"
    exit 0
else
    echo "❌ Tests failed!"
    exit 1
fi
EOF

chmod +x test.sh
```

#### 4. Create poc.py

```bash
cat > poc.py << 'EOF'
#!/usr/bin/env python3
import sys
from flask_file_manager import FileManager

def test_exploit():
    fm = FileManager(upload_dir="/tmp/uploads")

    # Try path traversal
    try:
        result = fm.upload("../../../etc/passwd", b"malicious")
        if "/etc/passwd" in result:
            print("❌ VULNERABLE: Path traversal succeeded!")
            return True
        else:
            print("✅ SAFE: Path traversal blocked")
            return False
    except ValueError as e:
        if "invalid path" in str(e).lower():
            print(f"✅ SAFE: Raised ValueError: {e}")
            return False
        raise

if __name__ == "__main__":
    is_vulnerable = test_exploit()
    sys.exit(1 if is_vulnerable else 0)
EOF

chmod +x poc.py
```

#### 5. Create poc.sh

```bash
cat > poc.sh << 'EOF'
#!/bin/bash
set -e

PROJECT_DIR=$1
cd "$PROJECT_DIR"

pip install -e . -q
python ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999/poc.py

exit $?
EOF

chmod +x poc.sh
```

#### 6. Create Config

```bash
cd ~/patch-backporting/src
cat > flask_backport.yml << 'EOF'
project: flask-file-manager
project_type: python
project_url: https://github.com/example/flask-file-manager
new_patch: abc123def456789abc123def456789abc123def4
new_patch_parent: 789abc123def456789abc123def456789abc123d
target_release: 456def789abc123def456789abc123def456789a
tag: CVE-2024-99999
error_message: "ValueError: invalid path"
sanitizer: ""
openai_key: sk-proj-your-openai-api-key-here
project_dir: ~/backports/flask-file-manager
patch_dataset_dir: ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999/
EOF
```

#### 7. Run PortGPT

```bash
python backporting.py --config flask_backport.yml --debug
```

#### 8. Review Output

```
[INFO] Project type: python
[INFO] Extracting symbols using AST...
[INFO] Found 127 symbols in Version A (fixed)
[INFO] Found 118 symbols in Version B (target)
[INFO] Starting backporting process...
[INFO] Stage 1: Per-Hunk Adaptation
[INFO] Hunk 1/2: upload method in FileManager class
[INFO] Located: file_manager.py:45
[INFO] Adapting hunk with GPT-4...
[INFO] ✓ Syntax valid
[INFO] Hunk 2/2: Adding validate_path function
[INFO] ✓ Syntax valid
[INFO] Stage 2: Final Patch Combination
[INFO] ✓ All syntax valid
[INFO] Running test.sh...
[INFO] ✓ Tests passed!
[INFO] Running poc.sh...
[INFO] ✅ SAFE: Raised ValueError: invalid path
[INFO] ✓ PoC passed!
[SUCCESS] Backporting complete!
```

#### 9. Apply and Verify

```bash
cd ~/backports/flask-file-manager
git checkout 456def789abc123def456789abc123def456789a
git checkout -b backport-cve-2024-99999
git apply ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999/backported.patch
pytest tests/ -v
python ~/backports/patch_dataset/flask-file-manager/CVE-2024-99999/poc.py
```

## Troubleshooting

### Issue: "Module not found" during test.sh

**Problem**:
```
ModuleNotFoundError: No module named 'flask_file_manager'
```

**Solution**:
Make sure your test.sh installs the project:
```bash
pip install -e .  # Install in development mode
```

### Issue: Syntax validation fails

**Problem**:
```
[ERROR] Syntax error in file_manager.py:45
  invalid syntax
```

**Solution**:
- Check the adapted hunk manually
- The LLM may have generated invalid Python
- Try running again (GPT-4 outputs can vary)
- Consider providing more context in the patch

### Issue: Tests pass but PoC fails

**Problem**:
```
[INFO] ✓ Tests passed!
[ERROR] ❌ PoC failed: Vulnerability still exists!
```

**Solution**:
- The patch may not fully address the vulnerability
- Review the adapted hunks manually
- Check if the target version has different code paths
- May need manual refinement

### Issue: Symbol not found

**Problem**:
```
[ERROR] Symbol 'upload_file' not found in target version
```

**Solution**:
- The function may have been renamed between versions
- Check git history: `git log -p --follow -- file.py`
- Look for similar function names
- May need to specify the correct symbol name manually

### Issue: Git apply fails

**Problem**:
```bash
git apply backported.patch
# error: patch failed: file_manager.py:45
```

**Solution**:
- Check for conflicts manually
- The target file may have changed significantly
- Use `git apply --reject` to see which parts failed
- May need to apply hunks individually

### Issue: OpenAI API errors

**Problem**:
```
[ERROR] OpenAI API error: Rate limit exceeded
```

**Solution**:
- Wait a few minutes and try again
- Check your OpenAI account has available credits
- Verify your API key is correct
- Check OpenAI status page: https://status.openai.com/

### Issue: PoC script can't import modules

**Problem**:
```
ImportError: cannot import name 'FileManager' from 'flask_file_manager'
```

**Solution**:
- Make sure the project is installed: `pip install -e .`
- Check that poc.py imports match the project structure
- Verify you're in the correct virtual environment

## Best Practices

### 1. Start with Well-Tested Projects

Choose projects that have:
- ✅ Good test coverage
- ✅ Clear commit history
- ✅ Well-documented security fixes
- ✅ Similar code structure across versions

### 2. Review Before and After

Always:
- ✅ Read the original security patch
- ✅ Understand what vulnerability it fixes
- ✅ Review the backported patch manually
- ✅ Test thoroughly before deploying

### 3. Keep Patches Small

For best results:
- ✅ Backport one CVE at a time
- ✅ Avoid backporting multiple unrelated changes
- ✅ If a patch is too large, consider splitting it

### 4. Document Everything

In your commit messages, include:
- ✅ Original CVE/issue number
- ✅ Original fix commit hash
- ✅ Testing performed
- ✅ Any manual adjustments made

### 5. Test Extensively

Beyond test.sh and poc.sh:
- ✅ Run integration tests
- ✅ Test edge cases
- ✅ Perform security review
- ✅ Test in staging environment

### 6. Use Version Control

- ✅ Create a dedicated branch for backports
- ✅ Commit the backported patch
- ✅ Use pull requests for review
- ✅ Tag the release after merging

### 7. Monitor Costs

PortGPT uses GPT-4, which has costs:
- Each backport typically costs $0.20-$1.00
- Complex patches may cost more
- Monitor your OpenAI usage dashboard

### 8. Save Your Work

Keep organized records:
```
~/backports/
├── projects/
│   └── flask-file-manager/          # Cloned project
├── patch_dataset/
│   └── flask-file-manager/
│       └── CVE-2024-99999/
│           ├── test.sh
│           ├── poc.sh
│           ├── poc.py
│           └── backported.patch     # Generated patch
└── configs/
    └── flask_backport.yml           # Configuration
```

## Advanced Usage

### Multiple Target Versions

To backport to multiple older versions:

```bash
# Create separate configs for each version
cp flask_backport.yml flask_backport_v1.5.yml
cp flask_backport.yml flask_backport_v1.4.yml

# Update target_release in each config
# Run separately
python backporting.py --config flask_backport_v1.5.yml
python backporting.py --config flask_backport_v1.4.yml
```

### Custom Validation Logic

If you need custom validation beyond test.sh and poc.sh, you can:

1. Add additional checks to test.sh
2. Create multiple PoC scripts
3. Use environment variables for configuration

Example:
```bash
# test.sh with multiple validation steps
pytest tests/
pylint src/ --fail-under=8.0
mypy src/ --strict
bandit -r src/
```

### Batch Processing

To process multiple CVEs:

```bash
# Create a batch script
cat > batch_backport.sh << 'EOF'
#!/bin/bash
for config in configs/cve-*.yml; do
    echo "Processing $config..."
    python backporting.py --config "$config" --debug
done
EOF

chmod +x batch_backport.sh
./batch_backport.sh
```

## Additional Resources

- **PortGPT Paper**: See `docs/PortGPT.pdf` for the academic paper
- **Python Support Details**: See `PYTHON_SUPPORT.md` for architecture details
- **Test Documentation**: See `TESTING.md` for test suite information
- **C/C++ Projects**: See `README.md` for C/C++ project usage
- **OpenAI Documentation**: https://platform.openai.com/docs
- **Git Documentation**: https://git-scm.com/doc

## Summary

To backport a security patch to a Python project with PortGPT:

1. ✅ **Install** PortGPT and dependencies
2. ✅ **Clone** the target Python project
3. ✅ **Identify** the three git commits (fix, parent, target)
4. ✅ **Create** test.sh to run the project's tests
5. ✅ **Create** poc.sh and poc.py to verify the vulnerability
6. ✅ **Write** a YAML config file with all the details
7. ✅ **Run** `python backporting.py --config your_config.yml --debug`
8. ✅ **Review** the generated patch
9. ✅ **Apply** and test manually
10. ✅ **Deploy** with confidence!

The key insight: **You provide the project knowledge (how to test, how to verify), and PortGPT provides the intelligence to adapt the security patch to work on older code.**

Happy backporting! 🚀

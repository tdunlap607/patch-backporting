"""
Unit tests for python_validator.py module.
Tests Python syntax validation and patch validation functionality.
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch, MagicMock

# Add src directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir_path = os.path.join(parent_dir, "src")
sys.path.insert(0, src_dir_path)

from tools.python_validator import (
    validate_python_syntax,
    get_modified_python_files,
    validate_python_patch,
    run_python_tests,
    run_python_poc,
)


class TestValidatePythonSyntax(unittest.TestCase):
    """Test cases for validate_python_syntax function."""

    def test_valid_syntax(self):
        """Test validation of a file with valid Python syntax."""
        code = """
def hello_world():
    print("Hello, World!")
    return True

class MyClass:
    def __init__(self):
        self.value = 42
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            is_valid, error_msg = validate_python_syntax(temp_file)
            self.assertTrue(is_valid)
            self.assertEqual(error_msg, "")
        finally:
            os.unlink(temp_file)

    def test_syntax_error(self):
        """Test validation of a file with syntax errors."""
        code = """
def broken_function(
    # Missing closing parenthesis
    print("This won't work")
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            is_valid, error_msg = validate_python_syntax(temp_file)
            self.assertFalse(is_valid)
            self.assertIn("Syntax error", error_msg)
            self.assertIn(temp_file, error_msg)
        finally:
            os.unlink(temp_file)

    def test_indentation_error(self):
        """Test validation of a file with indentation errors."""
        code = """
def my_function():
print("Wrong indentation")
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            is_valid, error_msg = validate_python_syntax(temp_file)
            self.assertFalse(is_valid)
            self.assertIn("Syntax error", error_msg)
        finally:
            os.unlink(temp_file)

    def test_nonexistent_file(self):
        """Test validation of a file that doesn't exist."""
        is_valid, error_msg = validate_python_syntax("/nonexistent/file.py")
        self.assertFalse(is_valid)
        self.assertIn("File not found", error_msg)

    def test_empty_file(self):
        """Test validation of an empty file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("")
            temp_file = f.name

        try:
            is_valid, error_msg = validate_python_syntax(temp_file)
            self.assertTrue(is_valid)
            self.assertEqual(error_msg, "")
        finally:
            os.unlink(temp_file)


class TestGetModifiedPythonFiles(unittest.TestCase):
    """Test cases for get_modified_python_files function."""

    def test_extract_single_file(self):
        """Test extraction of a single modified Python file."""
        patch = """
--- a/test.py
+++ b/test.py
@@ -1,3 +1,4 @@
 def hello():
+    print("world")
     pass
"""
        files = get_modified_python_files(patch, "/fake/dir")
        self.assertEqual(files, ["/fake/dir/test.py"])

    def test_extract_multiple_files(self):
        """Test extraction of multiple modified Python files."""
        patch = """
--- a/module1.py
+++ b/module1.py
@@ -1,3 +1,4 @@
 def func1():
     pass

--- a/module2.py
+++ b/module2.py
@@ -1,3 +1,4 @@
 def func2():
     pass
"""
        files = get_modified_python_files(patch, "/fake/dir")
        self.assertEqual(set(files), {"/fake/dir/module1.py", "/fake/dir/module2.py"})

    def test_extract_with_subdirectories(self):
        """Test extraction of files in subdirectories."""
        patch = """
--- a/src/module.py
+++ b/src/module.py
@@ -1,3 +1,4 @@
 def func():
     pass
"""
        files = get_modified_python_files(patch, "/fake/dir")
        self.assertEqual(files, ["/fake/dir/src/module.py"])

    def test_ignore_non_python_files(self):
        """Test that non-Python files are ignored."""
        patch = """
--- a/test.c
+++ b/test.c
@@ -1,3 +1,4 @@
 int main() {
     return 0;
 }

--- a/test.py
+++ b/test.py
@@ -1,3 +1,4 @@
 def func():
     pass
"""
        files = get_modified_python_files(patch, "/fake/dir")
        self.assertEqual(files, ["/fake/dir/test.py"])

    def test_empty_patch(self):
        """Test extraction from an empty patch."""
        files = get_modified_python_files("", "/fake/dir")
        self.assertEqual(files, [])

    def test_no_duplicates(self):
        """Test that duplicate file paths are not included."""
        patch = """
--- a/test.py
+++ b/test.py
@@ -1,3 +1,4 @@
 def func1():
     pass

--- a/test.py
+++ b/test.py
@@ -10,3 +11,4 @@
 def func2():
     pass
"""
        files = get_modified_python_files(patch, "/fake/dir")
        self.assertEqual(files, ["/fake/dir/test.py"])


class TestValidatePythonPatch(unittest.TestCase):
    """Test cases for validate_python_patch function."""

    def test_validate_patch_with_valid_files(self):
        """Test validation of a patch with valid Python files."""
        code = """
def hello():
    print("world")
"""
        patch = """
--- a/test.py
+++ b/test.py
@@ -1,2 +1,3 @@
 def hello():
+    print("world")
     pass
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create the Python file
            test_file = os.path.join(tmpdir, "test.py")
            with open(test_file, "w") as f:
                f.write(code)

            result = validate_python_patch(tmpdir, patch)
            self.assertIn("valid syntax", result)
            self.assertNotIn("FAILED", result)

    def test_validate_patch_with_syntax_errors(self):
        """Test validation of a patch with syntax errors."""
        code = """
def hello(
    # Missing closing paren
"""
        patch = """
--- a/test.py
+++ b/test.py
@@ -1,2 +1,3 @@
 def hello(
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create the Python file with syntax error
            test_file = os.path.join(tmpdir, "test.py")
            with open(test_file, "w") as f:
                f.write(code)

            result = validate_python_patch(tmpdir, patch)
            self.assertIn("FAILED", result)
            self.assertIn("syntax errors", result)

    def test_validate_patch_with_no_python_files(self):
        """Test validation of a patch with no Python files."""
        patch = """
--- a/test.c
+++ b/test.c
@@ -1,2 +1,3 @@
 int main() {
     return 0;
 }
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = validate_python_patch(tmpdir, patch)
            self.assertIn("No Python files", result)


class TestRunPythonTests(unittest.TestCase):
    """Test cases for run_python_tests function."""

    def test_no_test_script(self):
        """Test when no test.sh script exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result, success = run_python_tests(tmpdir)
            self.assertTrue(success)
            self.assertIn("No test.sh", result)

    @patch("subprocess.Popen")
    def test_successful_tests(self, mock_popen):
        """Test successful test execution."""
        mock_process = Mock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = ("", "All tests passed")
        mock_popen.return_value = mock_process

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test.sh
            test_script = os.path.join(tmpdir, "test.sh")
            with open(test_script, "w") as f:
                f.write("#!/bin/bash\nexit 0\n")

            result, success = run_python_tests(tmpdir)
            self.assertTrue(success)
            self.assertIn("passed all tests", result)

    @patch("subprocess.Popen")
    def test_failed_tests(self, mock_popen):
        """Test failed test execution."""
        mock_process = Mock()
        mock_process.returncode = 1
        mock_process.communicate.return_value = ("", "Test failed: assertion error")
        mock_popen.return_value = mock_process

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test.sh
            test_script = os.path.join(tmpdir, "test.sh")
            with open(test_script, "w") as f:
                f.write("#!/bin/bash\nexit 1\n")

            result, success = run_python_tests(tmpdir)
            self.assertFalse(success)
            self.assertIn("could not pass the tests", result)
            self.assertIn("assertion error", result)


class TestRunPythonPoC(unittest.TestCase):
    """Test cases for run_python_poc function."""

    def test_no_poc_script(self):
        """Test when no poc.sh script exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result, success = run_python_poc(tmpdir, "ERROR")
            self.assertTrue(success)
            self.assertIn("No poc.sh", result)

    @patch("subprocess.Popen")
    def test_successful_poc(self, mock_popen):
        """Test successful PoC execution (vulnerability is fixed)."""
        mock_process = Mock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = ("", "No error occurred")
        mock_popen.return_value = mock_process

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create poc.sh
            poc_script = os.path.join(tmpdir, "poc.sh")
            with open(poc_script, "w") as f:
                f.write("#!/bin/bash\nexit 0\n")

            result, success = run_python_poc(tmpdir, "ERROR: vulnerability")
            self.assertTrue(success)
            self.assertIn("could NOT trigger the bug", result)

    @patch("subprocess.Popen")
    def test_failed_poc_vulnerability_still_exists(self, mock_popen):
        """Test failed PoC execution (vulnerability still exists)."""
        mock_process = Mock()
        mock_process.returncode = 1
        mock_process.communicate.return_value = ("", "ERROR: vulnerability triggered")
        mock_popen.return_value = mock_process

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create poc.sh
            poc_script = os.path.join(tmpdir, "poc.sh")
            with open(poc_script, "w") as f:
                f.write("#!/bin/bash\nexit 1\n")

            result, success = run_python_poc(tmpdir, "ERROR: vulnerability")
            self.assertFalse(success)
            self.assertIn("could still trigger the bug", result)
            self.assertIn("ERROR: vulnerability triggered", result)


if __name__ == "__main__":
    unittest.main()

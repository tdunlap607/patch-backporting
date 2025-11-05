"""
Unit tests for python_symbols.py module.
Tests AST-based symbol extraction for Python files.
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, MagicMock, patch

# Add src directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir_path = os.path.join(parent_dir, "src")
sys.path.insert(0, src_dir_path)

from tools.python_symbols import (
    PythonSymbolExtractor,
    extract_python_symbols,
    find_symbol_in_file,
)


class TestPythonSymbolExtractor(unittest.TestCase):
    """Test cases for PythonSymbolExtractor class."""

    def test_extract_function(self):
        """Test extraction of a simple function."""
        code = """
def hello_world():
    print("Hello, World!")
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        self.assertIn("hello_world", extractor.symbols)
        self.assertEqual(extractor.symbols["hello_world"], [("test.py", 2)])

    def test_extract_class(self):
        """Test extraction of a class."""
        code = """
class MyClass:
    pass
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        self.assertIn("MyClass", extractor.symbols)
        self.assertEqual(extractor.symbols["MyClass"], [("test.py", 2)])

    def test_extract_method(self):
        """Test extraction of a class method."""
        code = """
class MyClass:
    def my_method(self):
        pass
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        # Should have both the class and the method
        self.assertIn("MyClass", extractor.symbols)
        self.assertIn("MyClass.my_method", extractor.symbols)
        self.assertIn("my_method", extractor.symbols)
        self.assertEqual(extractor.symbols["MyClass.my_method"], [("test.py", 3)])

    def test_extract_async_function(self):
        """Test extraction of an async function."""
        code = """
async def async_hello():
    return "Hello"
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        self.assertIn("async_hello", extractor.symbols)
        self.assertEqual(extractor.symbols["async_hello"], [("test.py", 2)])

    def test_extract_multiple_symbols(self):
        """Test extraction of multiple symbols."""
        code = """
def func1():
    pass

def func2():
    pass

class MyClass:
    def method1(self):
        pass

    async def method2(self):
        pass
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        self.assertIn("func1", extractor.symbols)
        self.assertIn("func2", extractor.symbols)
        self.assertIn("MyClass", extractor.symbols)
        self.assertIn("MyClass.method1", extractor.symbols)
        self.assertIn("MyClass.method2", extractor.symbols)
        self.assertIn("method1", extractor.symbols)
        self.assertIn("method2", extractor.symbols)

    def test_nested_classes(self):
        """Test extraction with nested classes."""
        code = """
class OuterClass:
    def outer_method(self):
        pass

    class InnerClass:
        def inner_method(self):
            pass
"""
        import ast
        tree = ast.parse(code)
        extractor = PythonSymbolExtractor("test.py")
        extractor.visit(tree)

        # Outer class and its method
        self.assertIn("OuterClass", extractor.symbols)
        self.assertIn("OuterClass.outer_method", extractor.symbols)
        # Inner class should be extracted but context changes
        self.assertIn("InnerClass", extractor.symbols)


class TestExtractPythonSymbols(unittest.TestCase):
    """Test cases for extract_python_symbols function."""

    def setUp(self):
        """Set up mock repo for testing."""
        self.mock_repo = Mock()

    def test_extract_from_empty_repo(self):
        """Test extraction from a repository with no Python files."""
        mock_tree = Mock()
        mock_tree.traverse.return_value = []
        self.mock_repo.tree.return_value = mock_tree

        symbols = extract_python_symbols(self.mock_repo, "abc123", "/fake/dir")

        self.assertEqual(symbols, {})

    def test_extract_from_repo_with_python_file(self):
        """Test extraction from a repository with a Python file."""
        # Create mock Python file
        code = b"""
def test_function():
    pass

class TestClass:
    def test_method(self):
        pass
"""
        mock_blob = Mock()
        mock_blob.type = "blob"
        mock_blob.path = "test_file.py"
        mock_blob.data_stream.read.return_value = code

        mock_tree = Mock()
        mock_tree.traverse.return_value = [mock_blob]
        self.mock_repo.tree.return_value = mock_tree

        symbols = extract_python_symbols(self.mock_repo, "abc123", "/fake/dir")

        self.assertIn("test_function", symbols)
        self.assertIn("TestClass", symbols)
        self.assertIn("TestClass.test_method", symbols)
        self.assertIn("test_method", symbols)

    def test_extract_handles_syntax_errors(self):
        """Test that extraction handles files with syntax errors gracefully."""
        # Create mock Python file with syntax error
        code = b"""
def broken_function(
    # Missing closing parenthesis
    pass
"""
        mock_blob = Mock()
        mock_blob.type = "blob"
        mock_blob.path = "broken.py"
        mock_blob.data_stream.read.return_value = code

        mock_tree = Mock()
        mock_tree.traverse.return_value = [mock_blob]
        self.mock_repo.tree.return_value = mock_tree

        # Should not raise an exception
        symbols = extract_python_symbols(self.mock_repo, "abc123", "/fake/dir")

        # Should return empty dict since file has syntax error
        self.assertEqual(symbols, {})

    def test_extract_ignores_non_python_files(self):
        """Test that extraction ignores non-Python files."""
        mock_c_file = Mock()
        mock_c_file.type = "blob"
        mock_c_file.path = "test.c"

        mock_txt_file = Mock()
        mock_txt_file.type = "blob"
        mock_txt_file.path = "readme.txt"

        mock_tree = Mock()
        mock_tree.traverse.return_value = [mock_c_file, mock_txt_file]
        self.mock_repo.tree.return_value = mock_tree

        symbols = extract_python_symbols(self.mock_repo, "abc123", "/fake/dir")

        self.assertEqual(symbols, {})


class TestFindSymbolInFile(unittest.TestCase):
    """Test cases for find_symbol_in_file function."""

    def test_find_function_in_file(self):
        """Test finding a function in a Python file."""
        code = """
def my_function():
    pass

def another_function():
    pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            line_numbers = find_symbol_in_file(temp_file, "my_function")
            self.assertEqual(line_numbers, [2])

            line_numbers = find_symbol_in_file(temp_file, "another_function")
            self.assertEqual(line_numbers, [5])
        finally:
            os.unlink(temp_file)

    def test_find_class_in_file(self):
        """Test finding a class in a Python file."""
        code = """
class MyClass:
    def method(self):
        pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            line_numbers = find_symbol_in_file(temp_file, "MyClass")
            self.assertEqual(line_numbers, [2])

            line_numbers = find_symbol_in_file(temp_file, "method")
            self.assertEqual(line_numbers, [3])
        finally:
            os.unlink(temp_file)

    def test_find_nonexistent_symbol(self):
        """Test finding a symbol that doesn't exist."""
        code = """
def my_function():
    pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            line_numbers = find_symbol_in_file(temp_file, "nonexistent")
            self.assertEqual(line_numbers, [])
        finally:
            os.unlink(temp_file)

    def test_find_in_nonexistent_file(self):
        """Test finding a symbol in a file that doesn't exist."""
        line_numbers = find_symbol_in_file("/nonexistent/file.py", "some_function")
        self.assertEqual(line_numbers, [])

    def test_find_with_syntax_error(self):
        """Test finding a symbol in a file with syntax errors."""
        code = """
def broken_function(
    # Missing closing parenthesis
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            line_numbers = find_symbol_in_file(temp_file, "broken_function")
            self.assertEqual(line_numbers, [])
        finally:
            os.unlink(temp_file)


if __name__ == "__main__":
    unittest.main()

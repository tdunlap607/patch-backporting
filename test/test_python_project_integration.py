"""
Integration tests for Python project support in the Project class.
Tests the integration between Project class and Python-specific functionality.
"""

import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock, patch

# Add src directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir_path = os.path.join(parent_dir, "src")
sys.path.insert(0, src_dir_path)

from tools.project import Project


class TestProjectPythonSupport(unittest.TestCase):
    """Integration tests for Project class with Python support."""

    def setUp(self):
        """Set up test fixtures."""
        # Create a mock data object
        self.data = SimpleNamespace()
        self.data.project_url = "https://github.com/test/project"
        self.data.project_dir = tempfile.mkdtemp()
        self.data.error_message = "ERROR: test error"
        self.data.new_patch_parent = "abc123"
        self.data.target_release = "def456"

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        if os.path.exists(self.data.project_dir):
            shutil.rmtree(self.data.project_dir)

    @patch("tools.project.Repo")
    def test_project_type_defaults_to_c(self, mock_repo_class):
        """Test that project_type defaults to 'c' when not specified."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        project = Project(self.data)

        self.assertEqual(project.project_type, "c")

    @patch("tools.project.Repo")
    def test_project_type_python(self, mock_repo_class):
        """Test that project_type is set correctly for Python projects."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        self.data.project_type = "python"
        project = Project(self.data)

        self.assertEqual(project.project_type, "python")

    @patch("tools.project.Repo")
    def test_project_type_case_insensitive(self, mock_repo_class):
        """Test that project_type is case insensitive."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        self.data.project_type = "PYTHON"
        project = Project(self.data)

        self.assertEqual(project.project_type, "python")

    @patch("tools.project.extract_python_symbols")
    @patch("tools.project.Repo")
    def test_prepare_uses_python_symbols_for_python_project(
        self, mock_repo_class, mock_extract_symbols
    ):
        """Test that _prepare uses Python symbol extraction for Python projects."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        mock_extract_symbols.return_value = {
            "test_function": [("test.py", 10)],
            "TestClass": [("test.py", 20)],
        }

        self.data.project_type = "python"
        project = Project(self.data)

        # Call _prepare
        project._prepare("test_ref")

        # Verify Python symbol extraction was called
        mock_extract_symbols.assert_called_once_with(
            mock_repo, "test_ref", self.data.project_dir
        )

        # Verify symbols were stored
        self.assertIn("test_function", project.symbol_map["test_ref"])
        self.assertIn("TestClass", project.symbol_map["test_ref"])

    @patch("subprocess.run")
    @patch("tools.project.Repo")
    def test_prepare_uses_ctags_for_c_project(self, mock_repo_class, mock_subprocess):
        """Test that _prepare uses ctags for C/C++ projects."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        # Mock ctags subprocess
        mock_process = Mock()
        mock_process.returncode = 0
        mock_subprocess.return_value = mock_process

        # Create a mock tags file
        tags_content = b'test_function\ttest.c\t10;"\n'
        tags_file = os.path.join(self.data.project_dir, "tags")
        with open(tags_file, "wb") as f:
            f.write(tags_content)

        self.data.project_type = "c"
        project = Project(self.data)

        # Call _prepare
        project._prepare("test_ref")

        # Verify ctags was called
        mock_subprocess.assert_called_once()
        call_args = mock_subprocess.call_args[0][0]
        self.assertEqual(call_args[0], "ctags")

    @patch("tools.project.validate_python_patch")
    @patch("tools.project.Repo")
    def test_compile_patch_dispatches_to_python_validator(
        self, mock_repo_class, mock_validate
    ):
        """Test that _compile_patch dispatches to Python validator for Python projects."""
        mock_repo = Mock()
        mock_repo.git = Mock()
        mock_repo.git.apply = Mock()
        mock_repo_class.return_value = mock_repo

        mock_validate.return_value = "All modified Python files have valid syntax!"

        self.data.project_type = "python"
        project = Project(self.data)

        patch_content = """--- a/test.py
+++ b/test.py
@@ -1,3 +1,4 @@
 def test():
+    print("hello")
     pass
"""

        result = project._compile_patch("test_ref", patch_content, False)

        # Verify Python validator was called
        mock_validate.assert_called_once()
        self.assertIn("valid syntax", result)

    @patch("tools.project.Repo")
    def test_run_testcase_message_for_python(self, mock_repo_class):
        """Test that _run_testcase uses appropriate message for Python projects."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        self.data.project_type = "python"
        project = Project(self.data)

        # Run testcase (will succeed because no test.sh exists)
        result = project._run_testcase()

        # Check that it mentions the right validation type
        # (This is indirectly tested through the debug log, but we verify no crash)
        self.assertIn("TESTCASE", result)


class TestProjectLocateSymbol(unittest.TestCase):
    """Test symbol localization for Python projects."""

    def setUp(self):
        """Set up test fixtures."""
        self.data = SimpleNamespace()
        self.data.project_url = "https://github.com/test/project"
        self.data.project_dir = tempfile.mkdtemp()
        self.data.error_message = "ERROR: test error"
        self.data.new_patch_parent = "abc123"
        self.data.target_release = "def456"
        self.data.project_type = "python"

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        if os.path.exists(self.data.project_dir):
            shutil.rmtree(self.data.project_dir)

    @patch("tools.project.Repo")
    def test_locate_symbol_python(self, mock_repo_class):
        """Test locating a symbol in a Python project."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        project = Project(self.data)

        # Manually populate symbol map as if _prepare was called
        project.symbol_map["test_ref"] = {
            "my_function": [("test.py", 10)],
            "MyClass": [("test.py", 20)],
            "MyClass.my_method": [("test.py", 22)],
        }

        result = project._locate_symbol("test_ref", "my_function")

        self.assertEqual(result, [("test.py", 10)])

    @patch("tools.project.Repo")
    def test_locate_similar_symbol_python(self, mock_repo_class):
        """Test locating a similar symbol when exact match not found."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        project = Project(self.data)

        # Manually populate symbol map
        project.symbol_map["test_ref"] = {
            "my_function": [("test.py", 10)],
            "my_function_new": [("test.py", 15)],
        }

        # Try to locate a symbol that doesn't exist but is similar
        result, similar_name = project._locate_similar_symbol("test_ref", "my_func")

        # Should find one of the similar symbols
        self.assertIsNotNone(result)
        self.assertTrue(similar_name in ["my_function", "my_function_new"])


class TestProjectValidation(unittest.TestCase):
    """Test validation workflow for Python projects."""

    def setUp(self):
        """Set up test fixtures."""
        self.data = SimpleNamespace()
        self.data.project_url = "https://github.com/test/project"
        self.data.project_dir = tempfile.mkdtemp()
        self.data.error_message = "ERROR: test error"
        self.data.new_patch_parent = "abc123"
        self.data.target_release = "def456"
        self.data.project_type = "python"

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        if os.path.exists(self.data.project_dir):
            shutil.rmtree(self.data.project_dir)

    @patch("tools.project.Repo")
    def test_validate_workflow_initialization(self, mock_repo_class):
        """Test that validation flags are initialized correctly."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        project = Project(self.data)

        self.assertFalse(project.compile_succeeded)
        self.assertFalse(project.testcase_succeeded)
        self.assertFalse(project.poc_succeeded)
        self.assertFalse(project.all_hunks_applied_succeeded)
        self.assertFalse(project.round_succeeded)

    @patch("tools.project.Repo")
    def test_get_tools(self, mock_repo_class):
        """Test that get_tools returns the correct tools."""
        mock_repo = Mock()
        mock_repo_class.return_value = mock_repo

        project = Project(self.data)

        tools = project.get_tools()

        # Should return 5 tools
        self.assertEqual(len(tools), 5)

        # All should be tool objects (have invoke method from LangChain)
        for tool in tools:
            # LangChain tools have an 'invoke' or 'func' attribute
            self.assertTrue(hasattr(tool, 'invoke') or hasattr(tool, 'func'))


if __name__ == "__main__":
    unittest.main()

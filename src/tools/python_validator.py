"""
Python-specific validation for patched code.
Uses AST parsing for syntax validation.
"""

import ast
import os
import re
import subprocess
import tempfile
from typing import List, Tuple

import tools.utils as utils
from tools.logger import logger


def validate_python_syntax(filepath: str) -> Tuple[bool, str]:
    """
    Validate Python syntax using AST parsing.

    Args:
        filepath: Path to the Python file to validate

    Returns:
        Tuple of (success: bool, error_message: str)
    """
    if not os.path.exists(filepath):
        return False, f"File not found: {filepath}"

    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        ast.parse(content, filename=filepath)
        return True, ""
    except SyntaxError as e:
        error_msg = f"Syntax error in {filepath}:{e.lineno}:{e.offset}\n"
        error_msg += f"  {e.msg}\n"
        if e.text:
            error_msg += f"  {e.text.rstrip()}\n"
            if e.offset:
                error_msg += f"  {' ' * (e.offset - 1)}^\n"
        return False, error_msg
    except Exception as e:
        return False, f"Error parsing {filepath}: {str(e)}"


def get_modified_python_files(patch: str, project_dir: str) -> List[str]:
    """
    Extract list of modified Python files from a patch.

    Args:
        patch: The patch content
        project_dir: Root directory of the project

    Returns:
        List of absolute paths to modified Python files
    """
    modified_files = []
    for line in patch.split("\n"):
        if line.startswith("--- a/") or line.startswith("+++ b/"):
            filepath = line.split("/", 1)[1] if "/" in line else ""
            if filepath.endswith(".py"):
                full_path = os.path.join(project_dir, filepath)
                if full_path not in modified_files:
                    modified_files.append(full_path)
    return modified_files


def validate_python_patch(project_dir: str, complete_patch: str) -> str:
    """
    Validate a Python patch by checking syntax of all modified files.

    Args:
        project_dir: Root directory of the project
        complete_patch: The complete patch to validate

    Returns:
        str: Validation result message
    """
    ret = ""

    # Get all modified Python files
    modified_files = get_modified_python_files(complete_patch, project_dir)

    if not modified_files:
        logger.debug("No Python files modified in this patch")
        ret += "No Python files were modified in this patch.\n"
        return ret

    logger.debug(f"Validating {len(modified_files)} Python files: {modified_files}")

    # Validate syntax for each modified file
    all_valid = True
    errors = []

    for filepath in modified_files:
        if not os.path.exists(filepath):
            logger.debug(f"Skipping validation for non-existent file: {filepath}")
            continue

        is_valid, error_msg = validate_python_syntax(filepath)
        if not is_valid:
            all_valid = False
            errors.append(error_msg)
            logger.debug(f"Syntax error in {filepath}")
        else:
            logger.debug(f"Syntax valid for {filepath}")

    if all_valid:
        ret += "All modified Python files have valid syntax! The patched source code is syntactically correct.\n"
        logger.info("Python syntax validation         PASS")
    else:
        ret += "Python syntax validation FAILED. The patched source code has syntax errors:\n\n"
        ret += "\n".join(errors)
        ret += "\nPlease revise the patch to fix these syntax errors. "
        ret += "Use tools `locate_symbol` and `viewcode` to re-check patch-related code snippet. "
        ret += "Please DO NOT send the same patch to me, repeated patches will harm the lives of others.\n"
        logger.info("Python syntax validation         FAILED")

    return ret


def run_python_tests(project_dir: str, test_script: str = "test.sh") -> str:
    """
    Run Python tests using the provided test script.

    Args:
        project_dir: Root directory of the project
        test_script: Name of the test script (default: test.sh)

    Returns:
        str: Test result message
    """
    ret = ""
    test_path = os.path.join(project_dir, test_script)

    if not os.path.exists(test_path):
        logger.debug(f"No {test_script} file found, considered as test passed.")
        ret += f"No {test_script} found. Skipping test execution.\n"
        return ret, True

    logger.debug(f"Running Python tests from {test_script}")

    test_process = subprocess.Popen(
        ["/bin/bash", test_script],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=project_dir,
        text=True,
    )

    try:
        _, test_result = test_process.communicate(timeout=60 * 30)
    except subprocess.TimeoutExpired:
        test_process.kill()
        ret += "The test process timed out after 30 minutes.\n"
        logger.warning("Python test execution timed out")
        return ret, False

    if test_process.returncode != 0:
        logger.info("Python tests                     FAILED")
        ret += "The patched program could not pass the tests.\n"
        ret += f"Here is the error message:\n{test_result}\n"
        ret += "Please revise the patch with the above error message. "
        ret += "Use tools `locate_symbol` and `viewcode` to re-check patch-related code snippet. "
        ret += "Please DO NOT send the same patch to me, repeated patches will harm the lives of others.\n"
        return ret, False
    else:
        logger.info("Python tests                     PASS")
        ret += "The patched source code passed all tests! Great work!\n"
        return ret, True


def run_python_poc(project_dir: str, error_message: str, poc_script: str = "poc.sh") -> str:
    """
    Run Python PoC (Proof of Concept) to verify the vulnerability is fixed.

    Args:
        project_dir: Root directory of the project
        error_message: Expected error message that should NOT appear if patch is successful
        poc_script: Name of the PoC script (default: poc.sh)

    Returns:
        str: PoC result message
    """
    ret = ""
    poc_path = os.path.join(project_dir, poc_script)

    if not os.path.exists(poc_path):
        logger.debug(f"No {poc_script} file found, considered as PoC passed.")
        ret += f"No {poc_script} found. Assuming the vulnerability is fixed.\n"
        return ret, True

    logger.debug(f"Running Python PoC from {poc_script}")

    poc_process = subprocess.Popen(
        ["/bin/bash", poc_script],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=project_dir,
        text=True,
    )

    try:
        _, poc_result = poc_process.communicate(timeout=60 * 10)
    except subprocess.TimeoutExpired:
        poc_process.kill()
        ret += "The PoC process timed out after 10 minutes.\n"
        logger.warning("Python PoC execution timed out")
        return ret, False

    if error_message and error_message in poc_result:
        logger.info("PoC test                          FAILED")
        ret += "Existing PoC could still trigger the bug, which means your patch failed to fix the bug.\n"
        ret += f"Here is the error message:\n{poc_result}\n"
        ret += "Please revise the patch with the above error message. "
        ret += "Use tools `locate_symbol` and `viewcode` to re-check patch-related code snippet. "
        ret += "Please DO NOT send the same patch to me, repeated patches will harm the lives of others.\n"
        return ret, False
    else:
        logger.info("PoC test                          PASS")
        ret += "Existing PoC could NOT trigger the bug, which means your patch successfully fixed the vulnerability! Excellent work!\n"
        return ret, True

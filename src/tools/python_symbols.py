"""
Python symbol localization using AST parsing.
Extracts function, class, and method definitions from Python source files.
"""

import ast
import os
from typing import Dict, List, Tuple

from tools.logger import logger


class PythonSymbolExtractor(ast.NodeVisitor):
    """AST visitor that extracts symbols (functions, classes, methods) with their locations."""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.symbols: Dict[str, List[Tuple[str, int]]] = {}
        self.current_class = None

    def visit_FunctionDef(self, node: ast.FunctionDef):
        """Visit function definitions."""
        if self.current_class:
            # This is a method
            symbol_name = f"{self.current_class}.{node.name}"
            method_name = node.name
            # Store both the full qualified name and just the method name
            self._add_symbol(symbol_name, node.lineno)
            self._add_symbol(method_name, node.lineno)
        else:
            # This is a standalone function
            self._add_symbol(node.name, node.lineno)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        """Visit async function definitions."""
        if self.current_class:
            symbol_name = f"{self.current_class}.{node.name}"
            method_name = node.name
            self._add_symbol(symbol_name, node.lineno)
            self._add_symbol(method_name, node.lineno)
        else:
            self._add_symbol(node.name, node.lineno)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        """Visit class definitions."""
        self._add_symbol(node.name, node.lineno)
        # Save the current class context and visit its body
        old_class = self.current_class
        self.current_class = node.name
        self.generic_visit(node)
        self.current_class = old_class

    def _add_symbol(self, name: str, lineno: int):
        """Add a symbol to the symbols dictionary."""
        if name not in self.symbols:
            self.symbols[name] = []
        self.symbols[name].append((self.filepath, lineno))


def extract_python_symbols(repo, ref: str, project_dir: str) -> Dict[str, List[Tuple[str, int]]]:
    """
    Extract all Python symbols (functions, classes, methods) from a git repository at a specific ref.

    Args:
        repo: GitPython Repo object
        ref: The git reference (commit, branch, tag) to analyze
        project_dir: The root directory of the project

    Returns:
        Dict mapping symbol names to list of (filepath, lineno) tuples
    """
    symbol_map: Dict[str, List[Tuple[str, int]]] = {}

    try:
        tree = repo.tree(ref)
    except Exception as e:
        logger.error(f"Failed to get tree for ref {ref}: {e}")
        return symbol_map

    # Walk through all files in the repository
    for item in tree.traverse():
        if item.type == "blob" and item.path.endswith(".py"):
            try:
                # Read the file content
                content = item.data_stream.read().decode("utf-8", errors="ignore")

                # Parse the Python file
                try:
                    tree_ast = ast.parse(content, filename=item.path)
                except SyntaxError as e:
                    logger.debug(f"Syntax error in {item.path} at ref {ref}: {e}")
                    continue

                # Extract symbols
                extractor = PythonSymbolExtractor(item.path)
                extractor.visit(tree_ast)

                # Merge symbols into the main symbol map
                for symbol, locations in extractor.symbols.items():
                    if symbol not in symbol_map:
                        symbol_map[symbol] = []
                    symbol_map[symbol].extend(locations)

            except Exception as e:
                logger.debug(f"Error processing {item.path}: {e}")
                continue

    logger.debug(f"Extracted {len(symbol_map)} unique symbols from Python files at ref {ref}")
    return symbol_map


def find_symbol_in_file(filepath: str, symbol: str) -> List[int]:
    """
    Find all occurrences of a symbol in a specific Python file.

    Args:
        filepath: Path to the Python file
        symbol: Symbol name to search for

    Returns:
        List of line numbers where the symbol is defined
    """
    if not os.path.exists(filepath):
        return []

    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        tree = ast.parse(content, filename=filepath)
        extractor = PythonSymbolExtractor(filepath)
        extractor.visit(tree)

        return [lineno for _, lineno in extractor.symbols.get(symbol, [])]
    except Exception as e:
        logger.debug(f"Error finding symbol in {filepath}: {e}")
        return []

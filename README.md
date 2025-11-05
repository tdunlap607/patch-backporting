# patch-backporting

The PDF version of our paper is located in the [docs/PortGPT.pdf](docs/PortGPT.pdf).

## Setup

```shell
curl -sSL https://pdm-project.org/install-pdm.py | python3 -
pdm install
source .venv/bin/activate
```

Or use a standard Python virtual environment:

```shell
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```shell
cd src
python backporting.py --config example.yml --debug # Remember fill out the config.
```

## Supported Languages

PortGPT supports multiple programming languages:
- **C/C++**: Uses ctags for symbol localization and compilation for validation
- **Python**: Uses AST parsing for symbol localization and syntax checking for validation

## Config structure

### C/C++ Project Example

```yml
project: libtiff
project_type: c  # Optional: defaults to "c" for backward compatibility
project_url: https://github.com/libsdl-org/libtiff
new_patch: 881a070194783561fd209b7c789a4e75566f7f37 # patch commit id in new version, Version A(Fixed)
new_patch_parent: 6bb0f1171adfcccde2cd7931e74317cccb7db845 # patch parent commit, Version A
target_release: 13f294c3d7837d630b3e9b08089752bc07b730e6 # commid id which need to be fixed, Version B
sanitizer: LeakSanitizer # sanitizer type for poc, could be empty
error_message: "ERROR: LeakSanitizer" # poc trigger message for poc, could be empty
tag: CVE-2023-3576
openai_key: # Your openai key
project_dir: dataset/libsdl-org/libtiff # path to your project
patch_dataset_dir: ~/backports/patch_dataset/libtiff/CVE-2023-3576/ # path to your patchset, include build.sh, test.sh ....

#                    Version A           Version A(Fixed)
#   ┌───┐            ┌───┐             ┌───┐
#   │   ├───────────►│   ├────────────►│   │
#   └─┬─┘            └───┘             └───┘
#     │
#     │
#     │
#     │              Version B
#     │              ┌───┐
#     └─────────────►│   ├────────────► ??
#                    └───┘
```

### Python Project Example

```yml
project: my-python-project
project_type: python  # Required for Python projects
project_url: https://github.com/example/my-python-project
new_patch: abc123def456789abc123def456789abc123def4
new_patch_parent: 789abc123def456789abc123def456789abc123d
target_release: 456789abc123def456789abc123def456789abc1
sanitizer: ""  # Optional for Python
error_message: "ValueError: invalid input"
tag: CVE-2024-XXXXX
openai_key: # Your openai key
project_dir: dataset/example/my-python-project
patch_dataset_dir: ~/backports/patch_dataset/my-python-project/CVE-2024-XXXXX/
```

See `src/example.yml` for C/C++ projects and `src/example_python.yml` for Python projects.

## Language-Specific Features

### Python Projects

When using PortGPT with Python projects (`project_type: python`):

1. **Symbol Localization**: Uses AST (Abstract Syntax Tree) parsing to extract:
   - Function definitions
   - Class definitions
   - Method definitions (both standalone and within classes)
   - Async function definitions

2. **Validation**: Instead of compilation, uses:
   - Python syntax validation via AST parsing
   - Identifies syntax errors with line numbers and helpful error messages
   - Validates all modified `.py` files in the patch

3. **Test Execution**: Same as C/C++ projects - runs `test.sh` script
   - Use pytest, unittest, or any test framework
   - Example `test.sh`:
     ```bash
     #!/bin/bash
     pytest tests/
     ```

4. **PoC Execution**: Same as C/C++ projects - runs `poc.sh` script
   - Example `poc.sh`:
     ```bash
     #!/bin/bash
     python poc.py
     ```

### C/C++ Projects

When using PortGPT with C/C++ projects (`project_type: c` or unspecified):

1. **Symbol Localization**: Uses ctags to extract symbols
2. **Validation**: Compiles the patched code using Docker
3. **Test/PoC Execution**: Same as Python projects

## Testing

Run the unit tests for Python support:

```shell
./run_tests.sh
```

Or run individual test files:

```shell
source .venv/bin/activate
cd test
python test_python_symbols.py
python test_python_validator.py
python test_python_project_integration.py
```

### Test Coverage

- **test_python_symbols.py**: Tests AST-based symbol extraction (15 tests)
- **test_python_validator.py**: Tests Python syntax validation (20 tests)
- **test_python_project_integration.py**: Tests Project class integration (11 tests)

Total: **46 unit tests** covering Python support functionality.

## How to judge results?

After going through the validation chain that exists, the results are analyzed for correctness manually(Compare to Ground Truth(GT)).

First judge whether the generated patch **matches the logical block of code** modified by GT.(It doesn't say hunk match because there are some cases of hunk merging.)

Secondly, check that the **location** of the code change is the same or equivalent to GT.

Finally, check that the **semantics** of the modified code is equivalent to GT.

## Citation

```
@inproceedings{portgpt,
  title={PORTGPT: Towards Automated Backporting Using Large Language Models},
  author={Zhaoyang Li and Zheng Yu and Jingyi Song and Meng Xu and Yuxuan Luo and Dongliang Mu},
  booktitle={Proceedings of the 47rd IEEE Symposium on Security and Privacy},
  year={2026}
}
```

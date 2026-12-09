# BitBully Databases — Opening Books for Connect-4

<p align="center">
  <img src="https://raw.githubusercontent.com/MarkusThill/bitbully-databases/master/bitbully-databases-logo.png" alt="BitBully Databases logo" width="400">
</p>

<p align="center">
  <a href="https://pypi.org/project/bitbully-databases/"><img src="https://img.shields.io/pypi/v/bitbully-databases" alt="PyPI"></a>
  <a href="https://pypi.org/project/bitbully-databases/"><img src="https://img.shields.io/pypi/pyversions/bitbully-databases.svg" alt="Python versions"></a>
  <img src="https://img.shields.io/pypi/dm/bitbully-databases" alt="PyPI downloads">
  <img src="https://img.shields.io/pypi/l/bitbully-databases" alt="License">
  <img src="https://github.com/MarkusThill/bitbully-databases/actions/workflows/wheels.yml/badge.svg" alt="Build">
  <img src="https://github.com/MarkusThill/bitbully-databases/actions/workflows/lint.yml/badge.svg" alt="Lint and type check">
</p>

**BitBully Databases** is a companion library to [BitBully](https://github.com/MarkusThill/BitBully) that provides precomputed **Connect-4 opening books** with millions of evaluated positions.
It includes a **pure-Python reference implementation** (no NumPy dependency) demonstrating how to read, search, and interpret these binary databases — ideal for educational use and exploration.
For high-performance inference, use the native **C++/pybind11 BitBully API** to access and query the databases.


## Install

Requires Python 3.11 or newer (CPython or PyPy). Install `bitbully-databases` via pip:

```bash
pip install bitbully-databases
# or, with uv:
uv add bitbully-databases          # in a uv project
uv pip install bitbully-databases  # in an existing virtual environment
```

## Usage

```python
import bitbully_databases as bbd

# Load the 12-ply book with distances (default)
db = bbd.BitBullyDatabases("12-ply-dist")

# Get the absolute file path of the packaged database
path = bbd.BitBullyDatabases.get_database_path("12-ply-dist")
print("Database path:", path)

# Check database metadata
print("Book size:", db.get_book_size())
print("Memory size (bytes):", db.get_book_memory_size())
print("Contains win distances:", db.has_win_distances())

# Example Connect-4 board (bottom → top)
# Player 1 (yellow, X) will eventually win
board = [
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 1, 0, 0, 0],
    [0, 1, 0, 2, 0, 0, 0],
    [0, 2, 0, 1, 0, 2, 0],
    [0, 1, 0, 2, 0, 1, 0],
    [0, 2, 0, 1, 0, 2, 0],
]

# Retrieve the evaluation score for the board
value = db.get_book_value(board)
print("Book value:", value)
if value is not None and db.has_win_distances():
    print(f"→ Player 1 wins in {100 - abs(value)} moves.")

# Display whether the database uses distances and the type of book
print("Has win distances:", db.has_win_distances())
```

## Further Usage Examples and API Reference

You will find further examples and the full API reference under [https://markusthill.github.io/bitbully-databases/](https://markusthill.github.io/bitbully-databases/)

## Contributing & Development

Contributions are welcome. The development guide covers the uv environment,
the prek hooks (Ruff, ty, Commitizen), tests, local builds, the documentation,
and the release workflow:

📘 https://markusthill.github.io/bitbully-databases/develop/

If you're contributing code, please:

1. Install and run the prek hooks before committing.
2. Write or update tests for all behavioral changes.
3. Use conventional commit messages (checked by Commitizen).

## License

This project is licensed under the [MIT license](LICENSE).

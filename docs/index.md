# 📚 BitBully Databases

<h1 align="center">
<img src="https://raw.githubusercontent.com/MarkusThill/bitbully-databases/master/bitbully-databases-logo.png" alt="bitbully-logo-full" width="400" >
</h1><br>

BitBully Databases provide precomputed **Connect-4 opening books** containing millions of evaluated positions and scores.
Each database stores Huffman-encoded board states with their corresponding **evaluation values** (win/loss or distance to win/loss).
They are packaged as binary assets and can be accessed directly through the `bitbully_databases` module.

This package includes a **pure-Python implementation** (no NumPy dependency) that demonstrates how to read, search, and interpret these databases.
For performance-critical applications, prefer the optimized [BitBully C++/pybind11 API](https://github.com/MarkusThill/BitBully).

---

## 🗂️ Available Databases

| Name | File | Ply Depth | Entries | Contains Win Distances | Disk Size | In-Memory Size (CPython 3.12) | Description |
|------|------|------------|----------|-------------------------|------------|--------------------------|--------------|
| **8-ply** | `book_8ply.dat` | 8 | 34 515 | ✗ | 102 KB | 3 176 596 B (~3.0 MB) | Smallest opening book, containing all unique positions up to 8 moves. Stores only win/loss outcomes without distances. |
| **12-ply** | `book_12ply.dat` | 12 | 1 735 945 | ✗ | 6.7 MB | 165 711 768 B (~158 MB) | Covers all positions up to 12 plies (≈ 1.7 M). Stores only win/loss outcomes (−1 = loss, 0 = draw, 1 = win). |
| **12-ply-dist** *(default)* | `book_12ply_distances.dat` | 12 | 4 200 899 | ✓ | 21 MB | 438 665 508 B (~418 MB) | The most detailed book. Extends 12-ply by including signed distance values indicating how many moves remain until a win or loss. Recommended for research and analysis. |

The in-memory sizes are those reported by `get_book_memory_size()` for the
pure-Python implementation on 64-bit CPython 3.12: the list, its
`(position, value)` tuples, and their integers. CPython 3.14 needs about 8%
more. PyPy stores the entries more compactly; its garbage collector reports
about 1.4 MB, 53 MB, and 130 MB.

All databases are **sorted by Huffman-encoded position keys** for efficient binary-search lookup.



---

## Pure-Python Implementation — Educational and Non-Performance Critical

The pure-Python interface provided in this package emphasizes clarity over speed and demonstrates the logic behind BitBully’s databases:

- Huffman encoding of Connect-4 positions
- Binary search over sorted position–score pairs
- Horizontal mirroring for symmetry
- Some other simple utility functions

For solvers, reinforcement-learning agents, or large-scale simulations, use the  [BitBully C++/pybind11 implementation](https://github.com/MarkusThill/BitBully) provided by the main BitBully package.

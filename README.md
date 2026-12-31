# imagemagick-mcp

[![ImageMagick MCP server](https://mcprush.com/badge/imagemagick-mcp/card.svg)](https://mcprush.com/to/imagemagick-mcp?ref=badge)

[![CI](https://github.com/YashkumarNavadiya/imagemagick-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/imagemagick-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

A token-efficient, zero-dependency **Model Context Protocol (MCP)** server for **ImageMagick** — batch resizing, cropping, thumbnails, watermarks, animated GIFs, sprite sheets, and color/filter effects.

## Highlights
- **6 Compact Grouped Tools:** `imagemagick_status`, `imagemagick_inspect`, `imagemagick_transform`, `imagemagick_compose`, `imagemagick_effect`, and `imagemagick_batch`.
- **MCP Prompts & Resources:** Exposes `imagemagick://capabilities` and prompts (`create_youtube_thumbnail`, `create_sprite_sheet`).
- **Optional Directory Sandboxing:** Restrict file access with `IMAGEMAGICK_MCP_ALLOWED_ROOTS`.

## Prerequisites
- **Python 3.10+**
- **ImageMagick 7 (`magick`) or ImageMagick 6 (`convert`/`identify`)**

## Installation & Quick Setup

### Option 1: Zero-Install with `uvx` (Recommended)
```json
{
  "mcpServers": {
    "imagemagick": {
      "command": "uvx",
      "args": ["imagemagick-mcp"]
    }
  }
}
```

### Option 2: Install with `pip`
```bash
pip install imagemagick-mcp
```

## Environment Variables
| Variable | Description |
| :--- | :--- |
| `IMAGEMAGICK_MCP_ALLOWED_ROOTS` | Optional `:` (or `;` on Windows) separated list of allowed directories |
| `IMAGEMAGICK_MCP_BIN` | Custom path to `magick` or `convert` binary |
| `LOG_LEVEL` | Diagnostic logging to `stderr` (`DEBUG`, `INFO`, `WARNING`) |

## License
MIT — see [LICENSE](LICENSE).

---

*Independent community MCP server; not affiliated with ImageMagick Studio LLC.*

<!-- mcp-name: io.github.YashkumarNavadiya/imagemagick-mcp -->

# imagemagick-mcp

[![Imagemagick MCP server](https://mcprush.com/badge/imagemagick-mcp/card.svg)](https://mcprush.com/to/imagemagick-mcp?ref=badge)

[![PyPI](https://img.shields.io/pypi/v/imagemagick-mcp.svg)](https://pypi.org/project/imagemagick-mcp/) [![CI](https://github.com/YashkumarNavadiya/imagemagick-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/imagemagick-mcp/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![MCP Registry](https://img.shields.io/badge/MCP_Registry-Published-38bdf8.svg)](https://registry.modelcontextprotocol.io/)

Token-efficient Model Context Protocol (MCP) server for ImageMagick image processing, thumbnails, GIFs, and batch compositing

## Highlights

- **Zero runtime dependencies** — pure Python standard library (`urllib`, `json`, `subprocess`, `ssl`), minimal supply-chain footprint.
- **Token-efficient output** — compact structured JSON responses designed to conserve LLM context.
- **Dual transport** — `stdio` (default for desktop clients) and `--http` (Streamable HTTP on `127.0.0.1:8000/mcp`).

## Quickstart & Client Configuration

### Claude Desktop / Cursor / VS Code (`uvx`)

```json
{
  "mcpServers": {
    "imagemagick": {
      "command": "uvx",
      "args": [
        "imagemagick-mcp"
      ],
      "env": {
        "IMAGEMAGICK_MCP_ALLOWED_ROOTS": "your-imagemagick-mcp-allowed-roots",
        "IMAGEMAGICK_MCP_BIN": "your-imagemagick-mcp-bin"
      }
    }
  }
}
```

### CLI Usage (`pip` / `pipx`)

```bash
pip install imagemagick-mcp
imagemagick-studio-mcp           # stdio (default)
imagemagick-studio-mcp --http    # Streamable HTTP on 127.0.0.1:8000/mcp
```

## Tools (6)

| Tool | Description | Parameters |
|---|---|---|
| `imagemagick_status` | Check ImageMagick (magick/convert/identify) availability and version | — |
| `imagemagick_inspect` | Inspect images: identify, compare, create_solid | `action`*, `params` |
| `imagemagick_transform` | Transform images: resize, crop, rotate, flip, strip_metadata, convert, thumbnail | `action`*, `params` |
| `imagemagick_compose` | Composite & build: watermark, montage, gif, annotate, border | `action`*, `params` |
| `imagemagick_effect` | Image filters: blur, sharpen, grayscale, brightness_contrast, sepia, negate, auto_level | `action`*, `params` |
| `imagemagick_batch` | Execute multiple imagemagick_inspect/transform/compose/effect steps in one MCP call | `steps`* |

*Parameters marked with `*` are required.*

## Environment Variables

| Variable | Required | Secret | Description |
|---|---|---|---|
| `IMAGEMAGICK_MCP_ALLOWED_ROOTS` | No | No | Configuration value for IMAGEMAGICK_MCP_ALLOWED_ROOTS |
| `IMAGEMAGICK_MCP_BIN` | No | No | Configuration value for IMAGEMAGICK_MCP_BIN |

## Security & License

- Scanned with `bandit` and tested with `pytest` on every commit via GitHub Actions CI.
- Dependabot vulnerability alerts and automated security updates enabled.
- **License:** MIT — see [LICENSE](LICENSE).

<!-- mcp-name: io.github.YashkumarNavadiya/imagemagick-mcp -->

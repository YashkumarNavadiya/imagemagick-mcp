from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from imagemagick_mcp.http_transport import serve_http

logger = logging.getLogger("imagemagick_mcp")


TOOLS: list[dict[str, Any]] = [
    {
        "name": "imagemagick_status",
        "description": "Check ImageMagick (magick/convert/identify) availability and version",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "imagemagick_inspect",
        "description": "Inspect images: identify, compare, create_solid",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "identify",
                        "compare",
                        "create_solid"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "imagemagick_transform",
        "description": "Transform images: resize, crop, rotate, flip, strip_metadata, convert, thumbnail",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "resize",
                        "crop",
                        "rotate",
                        "flip",
                        "strip_metadata",
                        "convert",
                        "thumbnail"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "imagemagick_compose",
        "description": "Composite & build: watermark, montage, gif, annotate, border",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "watermark",
                        "montage",
                        "gif",
                        "annotate",
                        "border"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "imagemagick_effect",
        "description": "Image filters: blur, sharpen, grayscale, brightness_contrast, sepia, negate, auto_level",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "blur",
                        "sharpen",
                        "grayscale",
                        "brightness_contrast",
                        "sepia",
                        "negate",
                        "auto_level"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "imagemagick_batch",
        "description": "Execute multiple imagemagick_inspect/transform/compose/effect steps in one MCP call",
        "inputSchema": {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object"
                    }
                }
            },
            "required": [
                "steps"
            ]
        }
    }
]

PROMPTS: list[dict[str, Any]] = [
    {
        "name": "create_youtube_thumbnail",
        "description": "Resize/crop an image to 1280x720, boost contrast, and add bold title text overlay",
        "arguments": [
            {"name": "input_path", "description": "Source image path", "required": True},
            {"name": "output_path", "description": "Output thumbnail path", "required": True},
            {"name": "title", "description": "Thumbnail text", "required": True},
        ],
    },
    {
        "name": "create_sprite_sheet",
        "description": "Combine multiple frames into a clean grid montage or animated GIF",
        "arguments": [{"name": "output_path", "description": "Output sprite sheet or GIF path", "required": True}],
    },
]

RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "imagemagick://capabilities",
        "name": "ImageMagick MCP Capabilities",
        "description": "Supported actions for inspect, transform, compose, and effect tools",
        "mimeType": "application/json",
    }
]


def _check_allowed_path(path: str) -> Path:
    resolved = Path(path).expanduser().resolve()
    roots_raw = os.environ.get("IMAGEMAGICK_MCP_ALLOWED_ROOTS", "").strip()
    if not roots_raw:
        return resolved
    roots = [Path(r).expanduser().resolve() for r in roots_raw.split(os.pathsep) if r.strip()]
    for root in roots:
        if resolved == root or root in resolved.parents:
            return resolved
    raise PermissionError(f"Path '{resolved}' is outside IMAGEMAGICK_MCP_ALLOWED_ROOTS")


def _magick_bin() -> str:
    override = os.environ.get("IMAGEMAGICK_MCP_BIN")
    if override and (Path(override).exists() or shutil.which(override)):
        return override
    for candidate in ("magick", "convert"):
        found = shutil.which(candidate)
        if found:
            return found
    raise RuntimeError("ImageMagick ('magick' or 'convert') not found in PATH")


def _run_cmd(cmd: list[str], timeout: int = 180) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)  # nosec B603 - validated command list without shell=True
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr.strip()}")
    return proc.stdout


def _handle_inspect(action: str, params: dict[str, Any]) -> dict[str, Any]:
    magick = _magick_bin()
    if action == "identify":
        inp = str(_check_allowed_path(params["input_path"]))
        if not Path(inp).is_file():
            raise FileNotFoundError(f"Image not found: {inp}")
        fmt = "%w|%h|%m|%[size]|%[colorspace]"
        out = _run_cmd([magick, "identify", "-format", fmt, inp]).strip().splitlines()[0]
        w, h, img_fmt, size_str, cs = out.split("|", 4)
        return {
            "path": inp,
            "width": int(w),
            "height": int(h),
            "format": img_fmt,
            "file_size": size_str,
            "colorspace": cs,
        }
    if action == "compare":
        a = str(_check_allowed_path(params["image_a"]))
        b = str(_check_allowed_path(params["image_b"]))
        metric = str(params.get("metric", "RMSE"))
        proc = subprocess.run([magick, "compare", "-metric", metric, a, b, "null:"], capture_output=True, text=True, check=False)  # nosec B603
        return {"metric": metric, "score": proc.stderr.strip(), "exit_code": proc.returncode}
    if action == "create_solid":
        out = str(_check_allowed_path(params["output_path"]))
        w = int(params.get("width", 512))
        h = int(params.get("height", 512))
        color = str(params.get("color", "#1e293b"))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        _run_cmd([magick, "-size", f"{w}x{h}", f"xc:{color}", out])
        return {"output_path": out, "width": w, "height": h, "color": color}
    raise ValueError(f"Unknown inspect action: {action}")


def _handle_transform(action: str, params: dict[str, Any]) -> dict[str, Any]:
    magick = _magick_bin()
    inp = str(_check_allowed_path(params["input_path"]))
    out = str(_check_allowed_path(params["output_path"]))
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    if action == "resize":
        geom = str(params.get("geometry") or f"{int(params['width'])}x{int(params['height'])}")
        _run_cmd([magick, inp, "-resize", geom, out])
        return {"output_path": out, "geometry": geom}
    if action == "crop":
        geom = f"{int(params['width'])}x{int(params['height'])}+{int(params.get('x', 0))}+{int(params.get('y', 0))}"
        _run_cmd([magick, inp, "-crop", geom, "+repage", out])
        return {"output_path": out, "geometry": geom}
    if action == "rotate":
        deg = float(params.get("degrees", 90.0))
        _run_cmd([magick, inp, "-rotate", str(deg), out])
        return {"output_path": out, "degrees": deg}
    if action == "flip":
        op = "-flop" if params.get("direction", "vertical") == "horizontal" else "-flip"
        _run_cmd([magick, inp, op, out])
        return {"output_path": out, "direction": params.get("direction", "vertical")}
    if action == "strip_metadata":
        _run_cmd([magick, inp, "-strip", out])
        return {"output_path": out, "stripped": True}
    if action == "convert":
        cmd = [magick, inp]
        if "quality" in params:
            cmd.extend(["-quality", str(int(params["quality"]))])
        cmd.append(out)
        _run_cmd(cmd)
        return {"output_path": out}
    if action == "thumbnail":
        w = int(params.get("width", 1280))
        h = int(params.get("height", 720))
        _run_cmd([magick, inp, "-resize", f"{w}x{h}^", "-gravity", "center", "-extent", f"{w}x{h}", out])
        return {"output_path": out, "width": w, "height": h}
    raise ValueError(f"Unknown transform action: {action}")


def _handle_compose(action: str, params: dict[str, Any]) -> dict[str, Any]:
    magick = _magick_bin()
    out = str(_check_allowed_path(params["output_path"]))
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    if action == "watermark":
        base = str(_check_allowed_path(params["base_path"]))
        mark = str(_check_allowed_path(params["watermark_path"]))
        gravity = str(params.get("gravity", "southeast"))
        dissolve = int(params.get("opacity", 50))
        _run_cmd([magick, "composite", "-dissolve", str(dissolve), "-gravity", gravity, mark, base, out])
        return {"output_path": out, "gravity": gravity, "opacity": dissolve}
    if action == "montage":
        inputs = [str(_check_allowed_path(p)) for p in params["input_paths"]]
        tile = str(params.get("tile", "2x2"))
        geom = str(params.get("geometry", "+4+4"))
        _run_cmd([magick, "montage", *inputs, "-tile", tile, "-geometry", geom, out])
        return {"output_path": out, "count": len(inputs), "tile": tile}
    if action == "gif":
        inputs = [str(_check_allowed_path(p)) for p in params["input_paths"]]
        delay = int(params.get("delay_cs", 20))
        loop = int(params.get("loop", 0))
        _run_cmd([magick, "-delay", str(delay), "-loop", str(loop), *inputs, out])
        return {"output_path": out, "frames": len(inputs), "delay_cs": delay}
    if action == "annotate":
        inp = str(_check_allowed_path(params["input_path"]))
        text = str(params["text"])
        pointsize = int(params.get("pointsize", 48))
        fill = str(params.get("fill", "white"))
        gravity = str(params.get("gravity", "south"))
        _run_cmd([magick, inp, "-gravity", gravity, "-pointsize", str(pointsize), "-fill", fill, "-annotate", "+0+20", text, out])
        return {"output_path": out, "text": text}
    if action == "border":
        inp = str(_check_allowed_path(params["input_path"]))
        size = int(params.get("size", 10))
        color = str(params.get("color", "white"))
        _run_cmd([magick, inp, "-bordercolor", color, "-border", str(size), out])
        return {"output_path": out, "size": size, "color": color}
    raise ValueError(f"Unknown compose action: {action}")


def _handle_effect(action: str, params: dict[str, Any]) -> dict[str, Any]:
    magick = _magick_bin()
    inp = str(_check_allowed_path(params["input_path"]))
    out = str(_check_allowed_path(params["output_path"]))
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    if action == "blur":
        radius = float(params.get("sigma", 3.0))
        _run_cmd([magick, inp, "-blur", f"0x{radius}", out])
        return {"output_path": out, "sigma": radius}
    if action == "sharpen":
        sigma = float(params.get("sigma", 1.5))
        _run_cmd([magick, inp, "-sharpen", f"0x{sigma}", out])
        return {"output_path": out, "sigma": sigma}
    if action == "grayscale":
        _run_cmd([magick, inp, "-colorspace", "Gray", out])
        return {"output_path": out}
    if action == "brightness_contrast":
        b = float(params.get("brightness", 0.0))
        c = float(params.get("contrast", 15.0))
        _run_cmd([magick, inp, "-brightness-contrast", f"{b}x{c}", out])
        return {"output_path": out, "brightness": b, "contrast": c}
    if action == "sepia":
        pct = float(params.get("threshold_pct", 80.0))
        _run_cmd([magick, inp, "-sepia-tone", f"{pct}%", out])
        return {"output_path": out, "threshold_pct": pct}
    if action == "negate":
        _run_cmd([magick, inp, "-negate", out])
        return {"output_path": out}
    if action == "auto_level":
        _run_cmd([magick, inp, "-auto-level", out])
        return {"output_path": out}
    raise ValueError(f"Unknown effect action: {action}")


def _dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "imagemagick_status":
        magick_path = shutil.which("magick") or shutil.which("convert")
        version = None
        if magick_path:
            version = _run_cmd([magick_path, "--version"]).splitlines()[0]
        return {"magick": magick_path, "identify": shutil.which("identify"), "version": version}
    if name == "imagemagick_inspect":
        return _handle_inspect(args["action"], args.get("params", {}))
    if name == "imagemagick_transform":
        return _handle_transform(args["action"], args.get("params", {}))
    if name == "imagemagick_compose":
        return _handle_compose(args["action"], args.get("params", {}))
    if name == "imagemagick_effect":
        return _handle_effect(args["action"], args.get("params", {}))
    if name == "imagemagick_batch":
        results = []
        for idx, step in enumerate(args.get("steps", [])):
            tname = step.get("tool", "")
            if tname == "imagemagick_batch":
                raise ValueError("Nested imagemagick_batch calls are not allowed")
            results.append({"step": idx, "tool": tname, "result": _dispatch_tool(tname, step.get("args", {}))})
        return {"completed": len(results), "results": results}
    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}, "prompts": {}, "resources": {}},
                "serverInfo": {"name": "imagemagick-mcp", "version": "0.2.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPTS}}
    if method == "prompts/get":
        params = req.get("params", {})
        pname = str(params.get("name") or "")
        pargs = params.get("arguments") or {}
        if pname == "create_youtube_thumbnail":
            msg = (
                f"Use imagemagick_batch on {pargs.get('input_path', 'raw.png')}: "
                f"thumbnail (1280x720) -> brightness_contrast -> annotate '{pargs.get('title', 'Title')}' -> {pargs.get('output_path', 'thumb.png')}."
            )
            return {"jsonrpc": "2.0", "id": req_id, "result": {"messages": [{"role": "user", "content": {"type": "text", "text": msg}}]}}
        if pname == "create_sprite_sheet":
            msg = f"Use imagemagick_compose (montage or gif) to build {pargs.get('output_path', 'sheet.png')}."
            return {"jsonrpc": "2.0", "id": req_id, "result": {"messages": [{"role": "user", "content": {"type": "text", "text": msg}}]}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown prompt: {pname}"}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = str((req.get("params") or {}).get("uri") or "")
        if uri == "imagemagick://capabilities":
            payload = {
                "inspect": ["identify", "compare", "create_solid"],
                "transform": ["resize", "crop", "rotate", "flip", "strip_metadata", "convert", "thumbnail"],
                "compose": ["watermark", "montage", "gif", "annotate", "border"],
                "effect": ["blur", "sharpen", "grayscale", "brightness_contrast", "sepia", "negate", "auto_level"],
            }
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(payload, indent=2)}]}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
    if method == "tools/call":
        params = req.get("params", {})
        name = params.get("name", "")
        args = params.get("arguments", {})
        try:
            res = _dispatch_tool(name, args)
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]}}
        except Exception as exc:
            logger.exception("Tool call failed: %s", name)
            return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--http", action="store_true", help="Run Streamable HTTP transport instead of stdio")
    parser.add_argument("--host", default=os.environ.get("MCP_HTTP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCP_HTTP_PORT", "8000")))
    args, _ = parser.parse_known_args()
    if args.http or os.environ.get("MCP_TRANSPORT", "").strip().lower() == "http":
        serve_http(server_name="imagemagick-mcp", tools_count=len(TOOLS), rpc_handler=handle_rpc_request, host=args.host, port=args.port)
        return
    level_name = os.environ.get("LOG_LEVEL", "WARNING").upper()
    if "--log-level" in sys.argv:
        idx = sys.argv.index("--log-level")
        if idx + 1 < len(sys.argv):
            level_name = sys.argv[idx + 1].upper()
    logging.basicConfig(stream=sys.stderr, level=getattr(logging, level_name, logging.WARNING), format="%(levelname)s:%(name)s:%(message)s")
    logger.info("Starting imagemagick-mcp stdio server")
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

import json
import os
from pathlib import Path
from imagemagick_mcp.server import TOOLS, handle_rpc_request


def _call(name: str, arguments: dict) -> dict:
    resp = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
    assert resp is not None
    res = resp["result"]
    assert not res.get("isError"), res["content"][0]["text"]
    return json.loads(res["content"][0]["text"])


def test_initialize_tools_prompts_resources():
    init = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init["result"]["serverInfo"]["name"] == "imagemagick-mcp"
    tl = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(tl["result"]["tools"]) == len(TOOLS) == 6
    pl = handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "prompts/list"})
    assert len(pl["result"]["prompts"]) == 2
    rr = handle_rpc_request({"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "imagemagick://capabilities"}})
    assert "thumbnail" in rr["result"]["contents"][0]["text"]


def test_image_pipeline_and_allowed_roots(tmp_path: Path):
    status = _call("imagemagick_status", {})
    assert status["magick"] is not None

    base = str(tmp_path / "base.png")
    thumb = str(tmp_path / "thumb.png")
    effect = str(tmp_path / "effect.png")
    gif = str(tmp_path / "anim.gif")

    batch = _call("imagemagick_batch", {
        "steps": [
            {"tool": "imagemagick_inspect", "args": {"action": "create_solid", "params": {"output_path": base, "width": 640, "height": 480, "color": "#2563eb"}}},
            {"tool": "imagemagick_transform", "args": {"action": "thumbnail", "params": {"input_path": base, "output_path": thumb, "width": 320, "height": 180}}},
            {"tool": "imagemagick_effect", "args": {"action": "brightness_contrast", "params": {"input_path": thumb, "output_path": effect, "brightness": 5, "contrast": 10}}},
            {"tool": "imagemagick_compose", "args": {"action": "gif", "params": {"input_paths": [thumb, effect], "output_path": gif, "delay_cs": 25}}},
        ]
    })
    assert batch["completed"] == 4
    info = _call("imagemagick_inspect", {"action": "identify", "params": {"input_path": thumb}})
    assert info["width"] == 320 and info["height"] == 180

    old = os.environ.get("IMAGEMAGICK_MCP_ALLOWED_ROOTS")
    try:
        os.environ["IMAGEMAGICK_MCP_ALLOWED_ROOTS"] = str(tmp_path)
        blocked = handle_rpc_request({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "imagemagick_inspect", "arguments": {"action": "identify", "params": {"input_path": "/etc/passwd"}}}})
        assert blocked["result"]["isError"] is True
        assert "PermissionError" in blocked["result"]["content"][0]["text"]
    finally:
        if old is None:
            os.environ.pop("IMAGEMAGICK_MCP_ALLOWED_ROOTS", None)
        else:
            os.environ["IMAGEMAGICK_MCP_ALLOWED_ROOTS"] = old

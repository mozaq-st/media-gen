#!/usr/bin/env python3
"""Make dist/media-gen.zip: only the files listed here, with blank settings. python tools/build_zip.py

A listed set, not an exclude list, so a new private file can never slip in. The build stops if anything personal is found."""
import json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "media-gen"
FILES = ["README.md", "LICENSE", "SETUP.md", "CLAUDE.md", ".mcp.json", ".gitignore", "Setup.bat", "Setup.command", "config.json",
         ".claude/skills/flow/SKILL.md", "example/prompt.txt", "example/batch.json",
         *[f"docs/images/{i}" for i in ("sample-still.jpg", "sample-clip.gif", "setup-service.png", "setup-files.png", "vizcom-image-file.png", "vizcom-video-file.png")],
         *[f"tests/{t}.py" for t in ("__init__", "helpers", "test_flow_map", "test_flowgen", "test_mcp_server", "test_provider", "test_vizgen")]]
IMAGES = (".png", ".jpg", ".gif")
SKILLS = {"image-director": ["cheat-sheets", "colour-and-material", "foundations", "lens-and-composition", "lighting", "prompting-rules", "realism", "reference-fidelity", "review", "series-and-consistency", "stills-to-motion", "templates", "vizcom-media-gen"],
          "shot-director": ["cheat-sheets", "depth-renderer", "foundations", "instructions", "moves", "review", "templates", "time-and-space", "vizcom-media-gen"]}
FILES += [f".claude/skills/{k}/{f}.md" for k, refs in SKILLS.items() for f in ["SKILL"] + [f"references/{r}" for r in refs]]
TOOLS = ["build_zip.py", "flow.py", "flow_bh.py", "flow_map.py", "flowchrome.py", "flowgen.py", "flowguard.py", "mcp_server.py", "mcp_tools.py",
         "nowindow.py", "provider.py", "setup_page.html", "setup_server.py", "setup_steps.py", "vizcom_bh.py", "vizgen.py"]
PERSONAL = {"a Vizcom or account ID": r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "an email address": r"[\w.+-]+@[\w-]+\.(?:com|net|org|edu|pk)\b",
            "a home folder path": r"(?i)[a-z]:\\+users\\+\w+|/(?:Users|home)/\w+", "a leftover": r"(?i)veox" + "flow"}


def content(rel):
    """The bytes that ship for rel; the two settings files go out blank."""
    if rel == "config.json":
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            cfg = json.load(f)
        viz = {k: v for k, v in (cfg.get("vizcom") or {}).items() if k in ("mode", "resolution")}
        new = {**cfg, "flow": {**cfg["flow"], "allow_extensions": False, "chrome_path": ""}, "vizcom": viz}
        return json.dumps(new, indent=1).encode()
    if rel == ".mcp.json":
        return json.dumps({"mcpServers": {"media-gen": {"command": "python3", "args": ["tools/mcp_server.py"]}}}, indent=2).encode()
    with open(os.path.join(ROOT, rel), "rb") as f:
        data = f.read()
    if rel.endswith(IMAGES):
        return data
    data = data.replace(b"\r\n", b"\n")
    return data.replace(b"\n", b"\r\n") if rel.endswith(".bat") else data  # cmd misreads a .bat without CRLF; sh, a .command with it


def main():
    parts = {rel: content(rel) for rel in FILES + [f"tools/{t}" for t in TOOLS]}
    bad = [f"{rel}: {what}" for rel, data in parts.items() if not rel.endswith(IMAGES) for what, rx in PERSONAL.items() if re.search(rx, data.decode("utf-8", "replace"))]
    if bad:
        sys.exit("build_zip: nothing written, personal data found:\n  " + "\n  ".join(bad))
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", NAME + ".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in parts.items():
            info = zipfile.ZipInfo(f"{NAME}/{rel}", (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.create_system = zipfile.ZIP_DEFLATED, 3
            info.external_attr = (0o100755 if rel.endswith(".command") else 0o100644) << 16
            z.writestr(info, data)
    print(f"{out}: {len(parts)} files, {os.path.getsize(out) // 1024} KB")


if __name__ == "__main__":
    main()

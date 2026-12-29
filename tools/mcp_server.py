#!/usr/bin/env python3
"""Zero-dependency stdio MCP server: images and clips from the user's own signed-in Google Flow or Vizcom account.

The user picks the service (setup, or the set_provider tool). Tool names never change; their wording
(tools/mcp_tools.py) follows the active service. A Vizcom job always costs credits, so it runs only when the call carries
the cost the user approved (approved_credits); without it the call returns the price and nothing is submitted."""
import json, os, re, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import provider
from mcp_tools import tools

FLOW_CLI = os.path.join(HERE, "flow.py")
VIZ_CLI = os.path.join(HERE, "vizgen.py")
JOB_TIMEOUT = 2400  # a job may wait 17 min for the browser and then run 18: stopping it sooner would leave a paid job unattended
SERVER_INFO = {"name": "media-gen", "title": "Image & Video Generator", "version": "1.2.0"}
# versions that start with the initialize handshake, newest first. 2025-03-26 is left out: it allows batch arrays, which this server does not take
PROTOCOLS = ("2025-11-25", "2025-06-18", "2024-11-05")


def run_cli(args, cwd=None, timeout=900, cli=FLOW_CLI):
    # stdin must not be the client pipe: on Windows the child would stall at startup while the main thread reads it
    try:
        r = subprocess.run([sys.executable, cli] + args, cwd=cwd or os.getcwd(), stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"}, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"No answer after {timeout // 60} minutes. If this was a generation, do not submit it again: call it with recover=true."
    text = "\n".join(x for x in ((r.stdout or "").strip(), (r.stderr or "").strip()) if x) or f"exit {r.returncode}"
    return r.returncode == 0, text


def vizcom_jobs(jobs, approved, cwd):
    """Price every job with --dry-run, then run them only if approved covers exactly that total."""
    total = 0
    for cmd in jobs:
        ok, text = run_cli(cmd + ["--dry-run"], cwd=cwd, timeout=60, cli=VIZ_CLI)
        m = re.search(r'"vizcom_credits": (\d+)', text)
        if not ok or not m:
            return False, text
        total += int(m.group(1))
    if total and approved != total:
        said = f" (approved_credits was {approved})" if approved is not None else ""
        return False, (f"Nothing was generated or charged{said}. This costs {total} Vizcom credits. Ask the user; "
                       f"after their yes, call again with approved_credits={total}.")
    results = []
    for cmd in jobs:
        ok, text = run_cli(cmd, cwd=cwd, timeout=JOB_TIMEOUT, cli=VIZ_CLI)
        results.append((ok, text))
        if not ok:
            break  # what stopped this one would stop the next, or it left a paid job to recover
    left = len(jobs) - len(results)
    return all(ok for ok, _ in results), "\n".join(t for _, t in results) + (f"\nstopped: {left} not submitted" if left else "")


def with_prompts(prompts, fn):
    """Call fn(paths) with each prompt written to a temporary file."""
    tmpd = tempfile.mkdtemp(prefix="mediagen_")
    try:
        paths = []
        for i, text in enumerate(prompts):
            path = os.path.join(tmpd, f"p{i}.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.strip() + "\n")
            paths.append(path)
        return fn(paths)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def image_cmd(verb, j, prompt_file, viz):
    cmd = [verb, j["out_path"], "--prompt-file", prompt_file, "--aspect", j.get("aspect") or "9:16", "--resolution", j.get("resolution") or "1K"]
    if viz:
        cmd += ["--mode", j["model"]] if j.get("model") else []
    else:
        cmd += ["--model", j.get("model") or "Nano Banana 3"]
    for im in j.get("images") or []:
        cmd += ["--image", im]
    return cmd


def recover_image(args, p, cwd):
    """Fetch a paid Vizcom still that did not arrive. Google Flow stills are free: making one again is the recovery."""
    if p != "vizcom":
        return False, "Google Flow images cost 0 credits: generate it again instead."
    return vizcom_jobs([["image", args["out_path"], "--aspect", args.get("aspect") or "9:16", "--recover"]], None, cwd)


def generate_images(jobs, args, p, cwd):
    if any(not j.get("prompt") for j in jobs):
        return False, "prompt is required (unless recover is true). Nothing was submitted."
    prompts = [j["prompt"] for j in jobs]
    if p == "vizcom":
        return with_prompts(prompts, lambda fs: vizcom_jobs([image_cmd("image", j, f, True) for j, f in zip(jobs, fs)], args.get("approved_credits"), cwd))
    if len(jobs) == 1:
        return with_prompts(prompts, lambda fs: run_cli(image_cmd("flow-image", jobs[0], fs[0], False), cwd=cwd, timeout=JOB_TIMEOUT))

    there = [j["out_path"] for j in jobs if os.path.exists(os.path.join(cwd, j["out_path"]))]
    if there:  # the batch would skip these and look finished
        return False, f"Nothing was submitted: {', '.join(there)} already exists. Use a new out_path for each image."

    def batch(fs):
        spec = {"parallel": 4, "jobs": [
            {"out": j["out_path"], "prompt_file": f, "images": j.get("images") or [], "aspect": j.get("aspect") or "9:16",
             "resolution": j.get("resolution") or "1K", "model": j.get("model") or "Nano Banana 3"} for j, f in zip(jobs, fs)]}
        jf = os.path.join(os.path.dirname(fs[0]), "batch.json")
        with open(jf, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, indent=2)
        return run_cli(["flow-images", jf], cwd=cwd, timeout=JOB_TIMEOUT)
    return with_prompts(prompts, batch)


def generate_video(args, p, cwd):
    viz = p == "vizcom"
    if not args.get("prompt") and not args.get("recover"):
        return False, "prompt is required (unless recover is true). Nothing was submitted."
    if not viz and args.get("approved_credits"):  # a Vizcom price was approved, then the service was switched
        return False, "Nothing was submitted: the active service is Google Flow, but approved_credits is a Vizcom price. Tell the user the Google Flow cost and ask again, then call without approved_credits."
    if args.get("audio") is not None and not (viz and isinstance(args["audio"], bool)):
        return False, "Nothing was submitted: " + ("audio must be true or false." if viz else "the audio option is for Vizcom clips only.")
    refs = args.get("reference_images") or []
    cmd = ["video" if viz else "flow-omni", args["out_path"], "--aspect", args.get("aspect") or "9:16",
           "--duration", str(int(args.get("duration") or (5 if viz else 8)))]
    if args.get("model"):
        cmd += ["--model", args["model"]]
    if args.get("audio") is not None:
        cmd += ["--audio", "on" if args["audio"] else "off"]
    if args.get("recover"):
        cmd += ["--recover"]
    if refs and not viz:
        cmd += ["--ingredients"]
    for im in refs or ([args["start_image"]] if args.get("start_image") else []):
        cmd += ["--image", im]
    if args.get("end_image"):
        cmd += ["--end-image", args["end_image"]]

    def go(fs):
        full = cmd + (["--prompt-file", fs[0]] if fs else [])
        if not viz:
            return run_cli(full, cwd=cwd, timeout=JOB_TIMEOUT)
        known = (args.get("model") or "Fast") == "Fast" and int(args.get("duration") or 5) == 5
        if not known and not args.get("recover"):  # the kit has no price for this pair: the approved cost is the one read in Vizcom
            if not args.get("approved_credits"):
                return False, "Nothing was generated or charged. The price of this model and length is only shown in Vizcom's Animate block: ask the user to read it there and approve it, then pass it as approved_credits."
            full = full + ["--cost", str(int(args["approved_credits"]))]
        return vizcom_jobs([full], args.get("approved_credits"), cwd)
    return with_prompts([args["prompt"]] if args.get("prompt") else [], go)


def describe_provider(p):
    missing = provider.missing_setup(p)
    todo = f"\nNot set up yet: open setup to connect your Vizcom files ({', '.join(missing)})." if missing else ""
    cost = "every job costs Vizcom credits" if p == "vizcom" else "stills cost 0 credits, clips cost Google Flow credits"
    return f"Active service: {provider.NAMES[p]} ({cost}).{todo}"


def call_tool(name, args):
    args = args or {}
    cwd = args.get("workdir") or os.getcwd()
    if name == "set_provider":
        provider.switch(args.get("provider"))
        send({"jsonrpc": "2.0", "method": "notifications/tools/list_changed"})
        return True, describe_provider(provider.active())
    p = provider.active()
    if name == "get_provider":
        return True, describe_provider(p)
    if name == "check_setup":
        ok, text = run_cli(["check"], cwd=cwd, timeout=60)
        return ok, f"{describe_provider(p)}\n{text}"
    if name == "get_credits":
        return run_cli(["credits"], cwd=cwd, timeout=180, cli=VIZ_CLI) if p == "vizcom" else run_cli(["flow-credits"], cwd=cwd, timeout=180)
    if name == "usage_status":
        ok1, t1 = run_cli(["guard", "status"], cwd=cwd, timeout=30)
        ok2, t2 = run_cli(["guard", "log", str(int(args.get("log_lines") or 5))], cwd=cwd, timeout=30)
        return ok1 and ok2, f"{t1}\n\nRecent log:\n{t2}"
    if name == "generate_image" and args.get("recover"):
        return recover_image(args, p, cwd)
    if name == "generate_image":
        return generate_images([args], args, p, cwd)
    if name == "generate_images_batch":
        return generate_images(args["jobs"], args, p, cwd) if args.get("jobs") else (False, "jobs is empty")
    if name == "generate_video":
        return generate_video(args, p, cwd)
    return False, f"Unknown tool: {name}"


SEND_LOCK = threading.Lock()


def send(msg):
    with SEND_LOCK:
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()


def answer_call(mid, params):
    """Run one tool and send its result. Browser jobs still take turns through the kit's own lock (flowgen.lock)."""
    try:
        ok, txt = call_tool(params.get("name"), params.get("arguments"))
    except KeyError as e:
        ok, txt = False, f"Error: {e} is required"
    except Exception as e:
        ok, txt = False, f"Error: {e}"
    send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": txt}], "isError": not ok}})


def negotiate(requested):
    """The client's protocol version when this server knows it, else the newest one it knows."""
    return requested if requested in PROTOCOLS else PROTOCOLS[0]


def main():
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")  # Windows would read the pipe as cp1252 and stop at a curly quote
    for raw in sys.stdin:
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(req, dict):
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: one JSON object per line"}})
            continue
        mid, method = req.get("id"), req.get("method")
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": negotiate((req.get("params") or {}).get("protocolVersion")),
                  "capabilities": {"tools": {"listChanged": True}}, "serverInfo": SERVER_INFO}})
        elif method == "tools/list":
            try:
                send({"jsonrpc": "2.0", "id": mid, "result": {"tools": tools(provider.active())}})
            except (OSError, ValueError) as e:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": f"config.json: {e}"}})
        elif method == "tools/call":
            # its own thread: a clip takes minutes, and usage status or a ping must not wait behind it
            threading.Thread(target=answer_call, args=(mid, req.get("params") or {})).start()
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif mid is not None:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}})


if __name__ == "__main__":
    main()

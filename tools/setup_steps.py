"""What the setup page can do: look at this computer, sign in, find the Vizcom IDs, write the agent config. Never generates."""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import flowchrome
import flowgen as G
import provider
import vizgen as V

SERVER = os.path.join(HERE, "mcp_server.py")
DRIVER = "browser-harness==0.1.16"  # pinned: the drivers here rely on its helper functions (browser-use 1.x no longer includes it)
VIZ_LINK = re.compile(r"^https://app\.vizcom\.com/workbench/[0-9a-f-]{36}")
SIGNIN = {"flow": "https://accounts.google.com/ServiceLogin?continue=https://flow.google.com/", "vizcom": "https://app.vizcom.com/auth"}


class SetupError(Exception):
    """A problem the person can fix; the message is shown on the page."""


def harness_path():
    names = ("~/.local/bin/browser-harness.exe", "~/.local/bin/browser-harness")
    return shutil.which("browser-harness") or next((p for p in map(os.path.expanduser, names) if os.path.exists(p)), None)


def uv_path():
    names = ("~/.local/bin/uv.exe", "~/.local/bin/uv")
    return shutil.which("uv") or next((p for p in map(os.path.expanduser, names) if os.path.exists(p)), None)


def state():
    """Everything the page draws, read fresh each time."""
    try:
        browser = flowchrome.chrome()
    except SystemExit:
        browser = None
    p = provider.active()
    viz = provider.load().get("vizcom") or {}
    return {"python": sys.version.split()[0], "python_ok": sys.version_info >= (3, 10), "browser": bool(browser),
            "uv": bool(uv_path()), "harness": bool(harness_path()), "windows": os.name == "nt",
            "provider": p, "picked": bool(provider.load_local().get("backend")), "missing": provider.missing_setup(p),
            "links": {"image": viz.get("file_url") or "", "video": viz.get("video_url") or ""},
            "agent": {"python": sys.executable, "server": SERVER}}


def install():
    """Install the browser driver with uv."""
    uv = uv_path()
    if not uv:
        raise SetupError("uv is not installed yet. Install it with the command shown, then press Check again.")
    r = subprocess.run([uv, "tool", "install", "--python", "3.12", DRIVER], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    if r.returncode or not harness_path():
        raise SetupError("The install did not finish: " + ((r.stderr or r.stdout).strip()[-300:] or "no output"))


def drive(script, timeout):
    """Run a read-only script in the kit's browser, under the same lock as jobs."""
    if flowchrome.procs() and not flowchrome.up():
        raise SetupError("The sign-in window is still open. Close it completely, then try again.")
    G.driver_code = V.driver_code
    try:
        G.lock(30)
        try:
            rc, out, err = G.run_bh_raw(script, timeout, name="vizbg")
        finally:
            G.unlock()
    except SystemExit as e:
        raise SetupError(str(e))
    line = next((l for l in reversed(out.splitlines()) if l.startswith("SETUP ")), None)
    if rc or not line:
        raise SetupError("The page did not answer in time. Try again." if rc is None else G.bh_error(out, err))
    return json.loads(line[6:])


def open_signin(p):
    """Open the kit's own browser window on the sign-in page. The password is typed there, never here."""
    if os.path.isdir(G.lock_path()) and G._alive(G.lock_path()):
        raise SetupError("A job is running. Wait for it to finish, then sign in.")
    if flowchrome.up():
        flowchrome.stop()
    r = subprocess.run([sys.executable, os.path.join(HERE, "flowchrome.py"), "signin", SIGNIN[p]], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise SetupError((r.stderr or r.stdout).strip()[-300:])


def check_signin(p):
    """True when the kit's browser is signed in to service p."""
    if p == "vizcom":  # vz_tab raises on the sign-in page: read that as an answer, not an error
        return drive('try:\n vz_tab(VZ_APP); time.sleep(3); r="/auth" not in (page_info().get("url") or "")\n'
                     'except RuntimeError as e:\n if "not signed in" not in str(e): raise\n r=False\n'
                     'print("SETUP " + json.dumps(r))', 60)
    return drive('tabs=[t for t in list_tabs() if "flow.google.com" in t["url"]]\n'
                 'switch_tab(tabs[0]["targetId"]) if tabs else new_tab("https://flow.google.com/")\n'
                 'wait_for_load(); time.sleep(3)\n'
                 't=js("document.body.innerText") or ""; ax=str(cdp("Accessibility.getFullAXTree"))\n'
                 'print("SETUP " + json.dumps(("New project" in t or "Google Account:" in ax) and "Sign in" not in t[:400]))', 60)


READ_FILE = '''
def _read(u):
    vz_tab(u); body = vz_file_data() or vz_file_data()
    if not body: raise RuntimeError("this file did not open")
    w = json.loads(body)["data"]["workbench"]
    return {"name": w["name"], "org": w["folder"]["organization"]["id"],
            "drawings": [[d["id"], d["name"], d.get("createdAt") or ""] for d in w["drawings"]["nodes"]],
            "custom": any(n.get("workflow") == "custom" for n in w["animates"]["nodes"]), "animate": bool(w["animates"]["nodes"])}
a = _read(%s); a["modify"] = bool(vz_button(lambda s: bool(re.search(VZ_RATIO + "$", s)), 10))
b = _read(%s)
print("SETUP " + json.dumps([a, b]))
'''


def pick_settings(image_link, video_link, image, video):
    """The four Vizcom settings from the two files' data, or a SetupError saying what to change in Vizcom."""
    if not image["drawings"]:
        raise SetupError(f'"{image["name"]}" has no image in it. Add a blank image and connect a Modify block to it.')
    if not image["modify"]:
        raise SetupError(f'"{image["name"]}" has no Modify block. Connect one to the blank image.')
    if not video["animate"]:
        raise SetupError(f'"{video["name"]}" has no Animate block. Add one and set it to Custom.')
    if not video["custom"]:
        raise SetupError(f'The Animate block in "{video["name"]}" is not in Custom mode. Switch it to Custom.')
    base = next((d for d in image["drawings"] if d[1] == "Image 1"), None) or min(image["drawings"], key=lambda d: d[2])
    img, vid = VIZ_LINK.match(image_link).group(0), VIZ_LINK.match(video_link).group(0)
    return {"org_id": image["org"], "file_url": img, "studio_url": f"{img}/drawing/{base[0]}", "video_url": vid}


def find_vizcom(image_link, video_link):
    """Read both Vizcom files and save the settings the kit needs."""
    for label, link in (("image", image_link), ("video", video_link)):
        if not VIZ_LINK.match(link or ""):
            raise SetupError(f"The {label} link should look like https://app.vizcom.com/workbench/...")
    a, b = VIZ_LINK.match(image_link).group(0), VIZ_LINK.match(video_link).group(0)
    image, video = drive(READ_FILE % (json.dumps(a), json.dumps(b)), 90)
    provider.save_vizcom(pick_settings(image_link, video_link, image, video))
    return {"image": image["name"], "video": video["name"]}


def write_project_config():
    """Point this folder's .mcp.json at the Python that runs setup, so Claude Code finds it when the folder is opened."""
    path = os.path.join(provider.ROOT, ".mcp.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"mcpServers": {"media-gen": {"command": sys.executable, "args": [SERVER]}}}, f, indent=2)


def credits(p):
    cli = [os.path.join(HERE, "vizgen.py"), "credits"] if p == "vizcom" else [os.path.join(HERE, "flow.py"), "flow-credits"]
    r = subprocess.run([sys.executable] + cli, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
    if r.returncode:
        raise SetupError((r.stderr or r.stdout).strip()[-300:])
    return r.stdout.strip()

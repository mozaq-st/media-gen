#!/usr/bin/env python3
"""Image and video CLI (Google Flow or Vizcom): one entry point for check, signin, status, credits, image, images, omni, guard, stop.

Usage:
  python3 tools/flow.py check
  python3 tools/flow.py provider [flow|vizcom]      show or switch the service
  python3 tools/flow.py signin                      sign in to the active service (or name it: flow-signin, viz-signin)
  python3 tools/flow.py status
  python3 tools/flow.py credits
  python3 tools/flow.py image out/still.png --prompt-file example/prompt.txt [--model "Nano Banana 3"] [--aspect 9:16] [--resolution 1K] [--image ref.png]
  python3 tools/flow.py images example/batch.json [--dry-run]
  python3 tools/flow.py omni out/clip.mp4 --prompt-file prompt.txt --image start.png [--end-image end.png] [--duration 8] [--aspect 9:16] [--recover]
  python3 tools/flow.py guard [status|resume|log 15]
  python3 tools/flow.py stop
"""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import provider


VIZ_ROUTES = {"image": "image", "images": "images", "credits": "credits", "omni": "video"}


def backend():
    """The active service: "flow" (Google Flow) or "vizcom"."""
    try:
        return provider.active()
    except (OSError, ValueError) as e:
        sys.exit(f"settings: {e}")


def check():
    ok = True; p = backend(); signin = "signin"
    print(f"Service:         {provider.NAMES[p]}")
    missing = provider.missing_setup(p)
    if missing:
        print(f"  ! Vizcom files not connected yet: open setup (missing {', '.join(missing)})")
        ok = False
    print(f"Python:          {sys.version.split()[0]} ({sys.executable})")
    if sys.version_info < (3, 10):
        print("  ! Need Python 3.10+ (3.12 recommended)")
        ok = False

    # browser-harness
    bh = shutil.which("browser-harness") or next(
        (p for p in (os.path.expanduser("~/.local/bin/browser-harness"), os.path.expanduser("~/.local/bin/browser-harness.exe")) if os.path.exists(p)),
        None,
    )
    if bh:
        print(f"browser-harness: OK ({bh})")
    else:
        print("browser-harness: MISSING -> install with: uv tool install --python 3.12 browser-harness==0.1.16")
        ok = False

    # Pillow (optional, needed for JPG->PNG conversion when saving .png)
    try:
        import PIL  # noqa: F401
        print("Pillow:          OK")
    except ImportError:
        print("Pillow:          optional (needed only if saving .png from .jpg; pip install pillow)")

    # Browser binary
    import flowchrome
    try:
        b = flowchrome.chrome()
        print(f"Browser:         OK ({b})")
    except SystemExit as e:
        print(f"Browser:         MISSING ({e})")
        ok = False

    # Profile + sign-in state
    prof = flowchrome.PROFILE
    signed_hint = os.path.exists(os.path.join(prof, "Default", "Cookies")) or os.path.exists(os.path.join(prof, "Default", "Network", "Cookies"))
    print(f"Profile:         {prof} ({'cookies present' if signed_hint else 'not signed in yet -> run: python3 tools/flow.py ' + signin})")

    # Guard status
    import flowguard as FG
    print(FG.guard_line())

    if ok and signed_hint:
        print("\nREADY")
    elif ok:
        print(f"\nALMOST READY: run `python3 tools/flow.py {signin}` once to sign in to {provider.NAMES[p]}.")
    else:
        print("\nNOT READY: fix the items above, then run `python3 tools/flow.py check` again.")
        sys.exit(1)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmd, rest = args[0], args[1:]
    if cmd == "signin" and backend() == "vizcom":
        cmd = "viz-signin"
    if cmd.startswith("flow-"):  # flow-signin, flow-image, flow-images, flow-omni, flow-credits: Google Flow, whatever the backend
        cmd = cmd[5:]
    elif backend() == "vizcom" and cmd in VIZ_ROUTES:
        r = subprocess.run([sys.executable, os.path.join(HERE, "vizgen.py"), VIZ_ROUTES[cmd]] + rest)
        sys.exit(r.returncode)
    if cmd == "provider":
        if rest:
            try:
                provider.switch(rest[0])
            except ValueError as e:
                sys.exit(str(e))
        print(f"Service: {provider.NAMES[backend()]}")
    elif cmd == "check":
        check()
    elif cmd in ("signin", "start", "stop", "status", "show", "hide"):
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "flowchrome.py"), cmd] + rest).returncode)
    elif cmd == "guard":
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "flowguard.py")] + (rest or ["status"])).returncode)
    elif cmd == "resume":
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "flowguard.py"), "resume"]).returncode)
    elif cmd in ("viz", "viz-credits"):  # Vizcom backend: python tools/flow.py viz <out.png> --prompt-file F [--aspect 9:16]
        r = subprocess.run([sys.executable, os.path.join(HERE, "vizgen.py")] + (["credits"] if cmd == "viz-credits" else ["image"] + rest))
        sys.exit(r.returncode)
    elif cmd == "viz-signin":
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "flowchrome.py"), "signin", "https://app.vizcom.com/auth"]).returncode)
    elif cmd in ("image", "images", "omni", "videos", "credits", "omni-scan"):
        r = subprocess.run([sys.executable, os.path.join(HERE, "flowgen.py"), cmd] + rest)
        sys.exit(r.returncode)
    else:
        print(f"Unknown command: {cmd}\n")
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()

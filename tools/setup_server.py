#!/usr/bin/env python3
"""The setup page: python tools/setup_server.py opens it in the browser. Local only (127.0.0.1), with a one-time key in
the address, so no other computer or website can use it. Ctrl+C, or Finish on the page, stops it."""
import http.server, json, os, secrets, sys, threading, urllib.parse, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import provider
import setup_steps as S

KEY = secrets.token_urlsafe(24)
BUSY = threading.Lock()


def act(name, a):
    """Run one button of the page; returns what it shows."""
    p = provider.active()
    if name == "provider":
        provider.switch(a.get("provider"))
    elif name == "install":
        S.install()
    elif name == "signin":
        S.open_signin(p)
    elif name == "check_signin":
        return {"signed_in": S.check_signin(p)}
    elif name == "links":
        return {"found": S.find_vizcom((a.get("image") or "").strip(), (a.get("video") or "").strip())}
    elif name == "finish":
        S.write_project_config()
        return {"credits": S.credits(p)}
    elif name != "state":
        raise S.SetupError(f"unknown action {name}")
    return {}


class Page(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # the address holds the key: keep it out of the terminal

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                     ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        key = urllib.parse.parse_qs(url.query).get("key", [""])[0]
        if not self.local() or url.path != "/" or not secrets.compare_digest(key, KEY):
            return self.reply(403, b"Open setup with the start file again.", "text/plain")
        with open(os.path.join(HERE, "setup_page.html"), "rb") as f:
            self.reply(200, f.read(), "text/html")

    def do_POST(self):
        if not self.local() or not secrets.compare_digest(self.headers.get("X-Setup-Key") or "", KEY):
            return self.reply(403, {"error": "Open setup with the start file again."})
        size = int(self.headers.get("Content-Length") or 0)
        if size > 10000:
            return self.reply(413, {"error": "too large"})
        raw, name = self.rfile.read(size), self.path.strip("/")
        if name == "quit":
            self.reply(200, {})
            threading.Thread(target=self.server.shutdown).start()
            return
        if not BUSY.acquire(blocking=False):
            return self.reply(200, {"error": "Still working on the last step."})
        try:
            body = json.loads(raw or b"{}")
            result = act(name, body if isinstance(body, dict) else {})
            self.reply(200, {**result, "state": S.state()})
        except (S.SetupError, OSError, ValueError) as e:
            self.reply(200, {"error": str(e)})
        except Exception as e:
            print(f"setup: {name}: {type(e).__name__}: {e}", file=sys.stderr)
            self.reply(200, {"error": f"Something went wrong: {type(e).__name__}. Details are in the setup window."})
        finally:
            BUSY.release()


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
    url = f"http://127.0.0.1:{server.server_port}/?key={KEY}"
    print(f"Setup is open in your browser. If it is not, open:\n{url}\n\nKeep this window open until setup is finished.", flush=True)
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    print("Setup closed.")


if __name__ == "__main__":
    main()

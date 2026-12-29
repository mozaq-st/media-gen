"""Vizcom (app.vizcom.com) driver. Runs INSIDE browser-harness after flowguard.py and flow_bh.py (tools/vizgen.py
prepends them), so the fx_* input helpers and guard_* functions are already defined.

Learned Dec 28 2026 from the live app:
  file      a Workbench file holds one blank image with a Modify block connected to it. The block is plain DOM and
            survives a reload: prompt box (Lexical, .editor-content-editable), buttons "Generate", aspect ("9:16" or
            "Original, matches image 1, 9:16"), mode ("Standard" | "Pro"), resolution ("1K" | "2K" | "4K").
  result    arrives over a websocket; the page then fetches https://prod.assets.vizcom.com/customPrompt/<uuid>,
            which shows up in performance.getEntriesByType('resource'). That URL needs no signature.
  cost      Standard 1K = 4 credits (measured). Credits are text on Settings > Plans & billing ("14,682 / 15,000")."""
VZ_APP = "https://app.vizcom.com"
VZ_ASSETS = "https://prod.assets.vizcom.com/"
VZ_RATIO = r"\d+:\d+"


def vz_accept_prompt():
    """Answer an open "Leave site?" prompt. A block edited by the last job raises one, nobody can see it, and it freezes the tab."""
    if "dialog" not in page_info(): return False
    cdp("Page.handleJavaScriptDialog", accept=True); time.sleep(0.3); return True


def vz_go(url=None, timeout=20.0):
    """Load url (or reload) from inside the page, so this call never blocks on the prompt; returns once the old page is gone."""
    vz_accept_prompt()
    js("window.__vzold=1;setTimeout(()=>{%s},50);1" % (f"location.href={json.dumps(url)}" if url else "location.reload()"))
    time.sleep(0.4); t0 = time.time()
    while time.time() - t0 < timeout:
        if not vz_accept_prompt() and not js("window.__vzold||0"): return
        time.sleep(0.15)
    raise RuntimeError("vizcom: the page did not load: nothing submitted")


def vz_tab(url):
    """Our own Vizcom tab, loaded at url. Reuses an open app.vizcom.com tab, never the tab the daemon happened to be on."""
    tabs = [t for t in list_tabs() if "app.vizcom.com" in (t.get("url") or "")]
    if tabs: switch_tab(tabs[0]["targetId"]); vz_go(url)
    else: new_tab(url)
    wait_for_load(); fx_front(); fx_hpause('page_settle_s')
    if "/auth" in (page_info().get("url") or ""):
        raise RuntimeError("vizcom: not signed in (run: python tools/flow.py viz-signin, sign in, close the window)")


def vz_buttons():
    """{accessible name: AX node} of every named button on the page."""
    return {fx_name(n): n for n in fx_ax() if fx_role(n) == "button" and fx_name(n) and n.get("backendDOMNodeId")}


def vz_button(test, timeout=0.0):
    """The first button whose name passes test(name), waiting up to timeout seconds; None if there is none."""
    t0 = time.time()
    while True:
        for name, n in vz_buttons().items():
            if test(name): return n
        if time.time() - t0 >= timeout: return None
        time.sleep(0.4)


def vz_pick(current, want, role="menuitemradio"):
    """Open the menu behind the button `current` (an AX node) and choose the item named `want`."""
    fx_click_node(current, 0.6)
    item = fx_wait(want, role=role, timeout=4) or fx_wait(want, role="option", timeout=1) or fx_wait(want, role="menuitem", timeout=1)
    if not item:  # the live app labels items with suffixes, e.g. "Pro Advanced image adherence"
        item = [n for n in fx_ax() if fx_role(n) == role and (fx_name(n) or "").startswith(want)] or None
    if not item:
        fx_key("Escape"); raise RuntimeError(f"vizcom: the menu has no {want!r}")
    fx_click_node(item[0], 0.6)


VZ_EDITOR = "document.querySelector('.editor-content-editable')"


def vz_editor(which=None):
    """JS expression for the prompt box of one block: 'modify' picks the Modify block's, 'animate' the Animate
    block's, None the first on the page. A file holding both blocks needs this, or the prompt lands in the wrong one."""
    if not which:
        return VZ_EDITOR
    marker = "AnimatePromptComposer" if which == "animate" else "MagicPromptCustomPrompt"
    return ("(()=>{const e=[...document.querySelectorAll('.editor-content-editable')].find(e=>{let el=e;"
            "while(el){if((el.className||'').toString().indexOf('%s')>=0)return true;el=el.parentElement;}return false;});"
            "return e||null;})()" % marker)


def vz_prompt_text(which=None): return (js(f"({vz_editor(which)}||{{}}).innerText||''") or "").strip()


def vz_set_prompt(text, which=None):
    """Click into the block's prompt box, replace what it holds, and check the text landed there."""
    for _ in range(3):
        js(f"(()=>{{const e={vz_editor(which)};if(e)e.scrollIntoView({{block:'center'}});}})()")
        time.sleep(0.4)
        # a point click can land on an overlay that covers the box; focusing the element directly works
        js(f"(()=>{{const e={vz_editor(which)};if(!e)return;e.focus();const r=document.createRange();r.selectNodeContents(e);const s=getSelection();s.removeAllRanges();s.addRange(r);}})()")
        if vz_prompt_text(which): fx_key("Delete")
        fx_hpause('prompt_focus_s'); fx_type_text(text); time.sleep(0.3)
        if vz_prompt_text(which).split() == text.split(): return
    raise RuntimeError(f"vizcom: the prompt did not land in the {which or 'first'} block's box (it holds {vz_prompt_text(which)[:60]!r})")


def vz_settings(aspect, mode, resolution):
    """Set the block's aspect ratio, mode and resolution, changing only what differs."""
    b = vz_button(lambda s: bool(re.search(VZ_RATIO + "$", s)), 15)
    if not b: raise RuntimeError("vizcom: no Modify block in the image file: add one in Vizcom, then open setup again")
    if aspect and not fx_name(b).endswith(aspect): vz_pick(b, aspect)
    for want, names in ((mode, ("Standard", "Pro")), (resolution, ("1K", "2K", "4K", "Match source"))):
        if not want: continue
        b = vz_button(lambda s: s in names or s.startswith(want + " "))
        if b and not (fx_name(b) == want or fx_name(b).startswith(want + " ")): vz_pick(b, want)


def vz_check_settings(mode, resolution=None, aspect=None):
    """Last look before a paid click: the block must show exactly what was priced. Missing counts as wrong."""
    wants = [(mode, lambda s: s in ("Standard", "Pro")), (resolution, lambda s: s in ("1K", "2K", "4K", "Match source")),
             (aspect, lambda s: bool(re.search(VZ_RATIO + "$", s)))]
    for want, test in wants:
        if not want: continue
        b = vz_button(test, 3); shown = fx_name(b) if b else None
        if not shown or not (shown == want or shown.startswith(want + " ") or (want == aspect and shown.endswith(want))):
            raise RuntimeError(f"vizcom: the block shows {shown!r}, wanted {want!r}: nothing submitted")


def vz_assets():
    """Every result image URL the page has fetched so far (uploads are inputs, not results)."""
    return js("performance.getEntriesByType('resource').map(r=>r.name).filter(u=>u.startsWith('%s')&&!u.includes('/uploads/'))" % VZ_ASSETS) or []


def vz_settled_new(before, timeout=20.0, quiet=3.0):
    """Results not in `before`, once the freshly loaded page has stopped fetching more: images arrive some seconds after the
    page does, so a single look can miss a paid result."""
    new, t0, changed = [], time.time(), time.time()
    while time.time() - t0 < timeout:
        seen = [u for u in vz_assets() if u not in before]
        if seen != new: new, changed = seen, time.time()
        if new and time.time() - changed >= quiet: break
        time.sleep(0.5)
    return new


def vz_center(node):
    """Centre (x, y) of an AX node in viewport pixels."""
    q = cdp("DOM.getBoxModel", backendNodeId=node["backendDOMNodeId"])["model"]["content"]
    return sum(q[0::2]) / 4, sum(q[1::2]) / 4


VZ_TOP, VZ_BOTTOM = 80, 40  # px kept clear: the toolbar covers the top of the canvas


def vz_into_view(locate, what):
    """Pan the canvas until locate() -> (x, y) is clickable, and return that point. The prompt box grows with its text and
    pushes the controls under it off screen; the canvas is not a scroll container, so scrollIntoView cannot bring them back."""
    for _ in range(12):
        xy = locate()
        if not xy: raise RuntimeError(f"vizcom: no {what}")
        h = js("innerHeight") or 800
        if VZ_TOP <= xy[1] <= h - VZ_BOTTOM: return xy
        step = max(-400, min(400, xy[1] - h * 0.6))
        cdp("Input.dispatchMouseEvent", type="mouseWheel", x=20, y=h / 2, deltaX=0, deltaY=step); time.sleep(0.4)
    raise RuntimeError(f"vizcom: {what} stays off screen: nothing submitted")


def vz_generate(task_file, timeout, out=None, button="Generate", kind="vizcom_image", assets=None, every=1.0, before=None, submitted=None, prompt=None):
    """Click Generate and wait for the new result URL. The .task file is written first, so a crash never hides a paid job."""
    assets = assets or vz_assets; before = set(assets() if before is None else before)
    gen = vz_button(lambda s: s == button)
    if not gen: raise RuntimeError(f"vizcom: no {button} button")
    if js("[...document.querySelectorAll('button')].filter(b=>(b.getAttribute('aria-label')||b.innerText.trim())===%s)[0].disabled" % json.dumps(button)):
        raise RuntimeError(f"vizcom: {button} is disabled (an empty prompt, or the block lost its image)")
    guard_gate()
    if task_file:
        with open(task_file, "w", encoding="utf-8") as f: json.dump({"state": "submitting", "before": sorted(before), "url": page_info().get("url"), "prompt": prompt}, f)
    fx_click_node(gen, 1.0)
    if submitted and not submitted():
        if task_file and os.path.exists(task_file): os.remove(task_file)  # no request left the page: there is no job to recover
        raise RuntimeError(f"vizcom: the {button} click sent no job: nothing submitted, nothing charged")
    guard_note_submit(kind, out=out); t0 = time.time()
    while time.time() - t0 < timeout:
        new = [u for u in assets() if u not in before]
        if new: return new[-1], round(time.time() - t0, 1)
        msg = js("[...document.querySelectorAll('[role=status],[role=alert]')].map(e=>e.innerText).join(' ').trim()") or ""
        if re.search(r"(?i)failed|error|limit|not enough|out of credits|try again|unusual|blocked|policy", msg):
            guard_note_failure(msg, out=out); raise RuntimeError(f"vizcom: generation failed: {msg[:200]}")
        guard_beat("generating", out, throttle=5); time.sleep(every)
    raise RuntimeError(f"vizcom: no result after {timeout}s (the .task file stays: check the file in Vizcom)")


def vz_download(url, path):
    """Save a result: through the page, which usually holds its own copy already (4 MB in 0.1 s), else directly (the asset URL
    needs no signature, but Vizcom can serve it at 10-200 KB/s)."""
    if not url.startswith(VZ_ASSETS): raise RuntimeError(f"vizcom: refusing to fetch {url[:60]}")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try: return vz_download_page(url, path)
    except Exception as e: why = str(e)[:120]
    try: return vz_download_direct(url, path)
    except Exception as e: raise RuntimeError(f"vizcom: download failed (page: {why}; direct: {str(e)[:120]}). The .task file stays: run with --recover")


def vz_download_page(url, path, stall=20.0):
    """The page streams the file into memory in the background while we poll, so no single evaluate call runs long; then the
    bytes come over in base64 slices. Gives up when nothing new arrives for `stall` seconds."""
    import base64
    js("(()=>{const S=window.__vzdl={n:0,done:false,err:'',c:[]};(async()=>{try{const r=await fetch(%s);if(!r.ok)throw new Error('HTTP '+r.status);"
       "S.len=+(r.headers.get('content-length')||0);const d=r.body.getReader();for(;;){const x=await d.read();if(x.done)break;S.c.push(x.value);S.n+=x.value.length;}"
       "const a=new Uint8Array(S.n);let o=0;for(const c of S.c){a.set(c,o);o+=c.length;}S.a=a;S.c=[];S.done=true;}catch(e){S.err=String(e)||'failed';}})();return 1;})()" % json.dumps(url))
    try:
        seen, t0 = -1, time.time()
        while True:
            n, done, err, want = js("(()=>{const S=window.__vzdl;return [S.n,S.done,S.err,S.len||0];})()")
            if err: raise RuntimeError(err)
            if done: break
            if n > seen: seen, t0 = n, time.time()
            elif time.time() - t0 > stall: raise RuntimeError(f"stalled at {n} of {want} bytes")
            time.sleep(0.2)
        if not n or (want and n != want): raise RuntimeError(f"got {n} of {want} bytes")
        step = 450000  # a multiple of 3, so every slice is whole base64
        with open(path, "wb") as f:
            for i in range(0, int(n), step):
                f.write(base64.b64decode(js(f"(()=>{{const a=window.__vzdl.a.subarray({i},{i + step});let s='';for(let k=0;k<a.length;k+=32768)"
                                            "s+=String.fromCharCode.apply(null,a.subarray(k,k+32768));return btoa(s);})()")))
        if os.path.getsize(path) != n: raise RuntimeError(f"wrote {os.path.getsize(path)} of {n} bytes")
        return int(n)
    finally: js("delete window.__vzdl")


def vz_download_direct(url, path):
    """Fallback: a plain download that goes on from the bytes already here when the connection drops or stalls."""
    import shutil, urllib.request
    why = None; have = 0
    open(path, "wb").close()
    for _ in range(6):
        try:
            head = {"User-Agent": "Mozilla/5.0", **({"Range": f"bytes={have}-"} if have else {})}
            with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as resp:
                if have and resp.status != 206: have = 0  # the server ignored the range: start over
                want = have + int(resp.headers.get("Content-Length") or 0)
                with open(path, "r+b") as f:
                    f.seek(have); f.truncate(); shutil.copyfileobj(resp, f, 65536)
            have = os.path.getsize(path)
            if have and have >= want: return have
            why = f"got {have} of {want} bytes"
        except OSError as e: why = str(e); have = os.path.getsize(path)
        time.sleep(1)
    raise RuntimeError(why)


def vz_credits(org):
    """{'left', 'total'} read from Settings > Plans & billing, or {} when the page shows no balance."""
    vz_tab(f"{VZ_APP}/settings/organization/{org}/subscription"); time.sleep(3)
    m = re.search(r"([\d,]+)\s*/\s*([\d,]+)", js("document.body.innerText") or "")
    return {"left": int(m.group(1).replace(",", "")), "total": int(m.group(2).replace(",", ""))} if m else {}


def vz_job(j):
    """One still: open the file, set the prompt and settings, generate, download. Returns what tools/vizgen.py records."""
    vz_tab(j["file_url"])
    if j.get("recover"):
        new = vz_settled_new(set(j.get("before") or []))
        if len(new) != 1: raise RuntimeError(f"vizcom: recover found {len(new)} new results, expected 1: nothing downloaded")
        url, secs = new[0], 0
    elif j.get("refs"):  # references attach in Studio only; it has no aspect or resolution menu (priced by canvas size)
        for _ in range(8):  # chips left by an earlier job; remove all of them before attaching
            old = vz_button(lambda s: bool(re.match(r"Remove image \d+$", s)))
            if not old: break
            fx_click_node(old, 0.5)
        for p in j["refs"]: vz_add_ref(p)
        b = vz_button(lambda s: s in ("Standard", "Pro"))
        if b and j.get("mode") and fx_name(b) != j["mode"]: vz_pick(b, j["mode"])
        vz_set_prompt(j["prompt"], which="modify")
        vz_check_settings(j.get("mode"))
        url, secs = vz_generate(j.get("task_file"), int(j.get("timeout", 300)), j.get("out"))
    else:
        vz_settings(j.get("aspect"), j.get("mode"), j.get("resolution"))
        vz_set_prompt(j["prompt"], which="modify")
        vz_check_settings(j.get("mode"), j.get("resolution"), j.get("aspect"))
        url, secs = vz_generate(j.get("task_file"), int(j.get("timeout", 300)), j.get("out"))
    size = vz_download(url, j["save_as"])
    return {"file": j["save_as"], "key": url, "secs": secs, "bytes": size, "file_url": j["file_url"]}


def vz_add_ref(path, opener="Add image", upload="Upload", role="button"):
    """Studio only: Modify panel > "Add image" > "Upload…", answering the file chooser with `path` (no OS dialog opens)."""
    n0 = js("document.querySelectorAll('button[aria-label^=\"Remove\"]').length") or 0
    cdp("Page.setInterceptFileChooserDialog", enabled=True); drain_events()
    try:
        fx_click(opener, role="button", pause=0.8)
        up = fx_wait(upload, sub=True, role=role, timeout=5)
        if not up: raise RuntimeError(f"vizcom: {opener} has no {upload} button")
        fx_click_node(up[0], 0.8); t0 = time.time(); node = None
        while node is None and time.time() - t0 < 8:
            for e in drain_events():
                if e.get("method") == "Page.fileChooserOpened": node = (e.get("params") or {}).get("backendNodeId")
            time.sleep(0.2)
        if node is None: raise RuntimeError("vizcom: the upload file chooser did not open")
        cdp("DOM.setFileInputFiles", files=[path], backendNodeId=node)
    finally:
        cdp("Page.setInterceptFileChooserDialog", enabled=False)
    t0 = time.time()
    while time.time() - t0 < 60:  # the chip appears once the upload has finished
        if (js("document.querySelectorAll('button[aria-label^=\"Remove\"]').length") or 0) > n0: break
        time.sleep(0.5)
    else: raise RuntimeError(f"vizcom: {os.path.basename(path)} did not attach to the prompt")
    fx_key("Escape"); time.sleep(0.4)


# ------------------------------------------------------------------ video (Animate block, "Custom" mode)
def vz_text_button(text):
    """Centre [x, y] of the visible button whose own text starts with `text` (the Animate dropdowns have no AX name)."""
    return js("(()=>{const e=[...document.querySelectorAll('button,span,div')].filter(e=>e.offsetParent&&(e.innerText||'').trim()===%s).pop();"
              "if(!e)return null;const r=(e.closest('[aria-haspopup],button')||e).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];})()" % json.dumps(text))


def vz_dropdown(options, want):
    """Set the dropdown currently showing one of `options` to `want`."""
    t0 = time.time()
    while not any(vz_text_button(o) for o in options) and time.time() - t0 < 6: time.sleep(0.5)  # the block renders late
    for cur in options:
        xy = vz_text_button(cur)
        if not xy: continue
        if cur == want: return
        xy = vz_into_view(lambda: vz_text_button(cur), f"{cur} dropdown")
        fx_click_point(*xy); time.sleep(0.7)
        item = [n for n in fx_ax() if fx_role(n) == "menuitemradio" and fx_name(n).split()[0:1] == [want] and n.get("backendDOMNodeId")]
        if not item: fx_key("Escape"); raise RuntimeError(f"vizcom: the menu has no {want!r}")
        fx_click_node(item[0], 0.6); return
    raise RuntimeError(f"vizcom: no dropdown showing any of {options}")


def vz_duration(secs):
    """Move the Duration slider (5-15 s) with the arrow keys, one second per press, and check where it landed."""
    R = "document.querySelector('input[type=range]')"
    cur = js(f"(()=>{{const r={R};if(!r)return null;r.focus();return +r.value;}})()")
    if cur is None: raise RuntimeError("vizcom: no Duration slider (is the Animate block in Custom mode?)")
    key, vk = ("ArrowRight", 39) if secs > cur else ("ArrowLeft", 37)
    for _ in range(abs(int(secs) - int(cur))):
        cdp("Input.dispatchKeyEvent", type="keyDown", key=key, code=key, windowsVirtualKeyCode=vk)
        cdp("Input.dispatchKeyEvent", type="keyUp", key=key, code=key, windowsVirtualKeyCode=vk); fx_hpause('key_hold_s')
    now = js(f"+{R}.value")
    if int(now) != int(secs): raise RuntimeError(f"vizcom: Duration is {now}s, wanted {secs}s: nothing submitted")


VZ_AUDIO = ("(()=>{const i=document.querySelector('svg.lucide-audio-lines'),w=i&&i.closest('div');"
            "return w&&w.lastElementChild!==i.parentElement?w.lastElementChild:null;})()")


def vz_audio_state():
    """True or False as the Animate block's sound checkbox shows it, None when the block has none. It has no name or role:
    it is the box beside the waveform icon, and holds a check mark when sound is on (Dec 29 2026)."""
    return js("(()=>{const b=%s;return b?!!b.querySelector('svg.lucide-check'):null;})()" % VZ_AUDIO)


def vz_audio(want):
    """Switch the block's sound on or off, and check that it took."""
    now = vz_audio_state()
    if now is None: raise RuntimeError("vizcom: no sound checkbox in the Animate block: nothing submitted")
    if now == want: return
    xy = vz_into_view(lambda: js("(()=>{const b=%s;if(!b)return null;const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];})()" % VZ_AUDIO), "sound checkbox")
    fx_click_point(*xy); t0 = time.time()
    while vz_audio_state() != want:
        if time.time() - t0 > 4: raise RuntimeError(f"vizcom: sound did not switch {'on' if want else 'off'}: nothing submitted")
        time.sleep(0.2)


def vz_has_sound(path):
    """Whether an mp4 holds a sound track (a track handler of type "soun")."""
    with open(path, "rb") as f: return bool(re.search(rb"hdlr.{8}soun", f.read(), re.S))


def vz_file_data(timeout=12.0):
    """Reload the open file and return its data (the workbenchContent response) as soon as it has arrived whole; '' if it did not."""
    vz_accept_prompt(); cdp("Network.enable"); drain_events(); vz_go(); ids = set(); t0 = time.time()
    while time.time() - t0 < timeout:
        for e in drain_events():
            m, q = e.get("method"), e.get("params") or {}
            if m == "Network.responseReceived" and "graphql" in q["response"]["url"]: ids.add(q["requestId"])
            elif m == "Network.loadingFinished" and q.get("requestId") in ids:
                try: body = cdp("Network.getResponseBody", requestId=q["requestId"]).get("body", "")
                except Exception: continue  # a response of the page before the reload
                if '"workbench":{' in body and '"videos":{' in body: return body
        time.sleep(0.15)
    return ""


def vz_clips(text):
    """[(url, prompt or None)] of every clip in a response or websocket frame, also in JSON packed inside a string."""
    found = []
    def walk(x):
        if isinstance(x, dict):
            u = x.get("videoPath")
            if isinstance(u, str) and u.startswith("https:"): found.append((u, x.get("prompt")))
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
        elif isinstance(x, str) and "videoPath" in x and x[:1] in "{[":
            try: walk(json.loads(x))
            except ValueError: pass
    if "videoPath" in (text or ""):
        try: walk(json.loads(text))
        except ValueError: found += [(u, None) for u in re.findall(r'\\?"videoPath\\?":\\?"(https:[^"\\]+)', text)]
    return found


def vz_new_clips(text, before, prompt):
    """Clips not in `before`, leaving out one made from another prompt (an earlier job that landed late)."""
    same = lambda p: not p or not prompt or p.split() == prompt.split()
    return list(dict.fromkeys(u for u, p in vz_clips(text) if u not in before and same(p)))


def vz_videos(strict=False):
    """Every finished clip's URL in the open file. The canvas shows only a poster, so read videoPath from the file's data."""
    body = vz_file_data() or vz_file_data()
    if strict and not body: raise RuntimeError("vizcom: the file's data did not load: nothing submitted")
    return list(dict.fromkeys(re.findall(r'"videoPath":"([^"]+)"', body))), body.count('"__typename":"WorkbenchElementAnimateSource"')


def vz_ref_count(): return js("document.querySelectorAll('button[aria-label^=\"Remove\"]').length") or 0


def vz_block_ready(refs, timeout=15.0):
    """Wait until the reloaded Animate block shows its prompt box and the `refs` references the file's data says it holds."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if js(f"!!{vz_editor('animate')}") and vz_ref_count() >= refs and vz_button(lambda s: s == "Animate"): return
        time.sleep(0.2)
    raise RuntimeError("vizcom: the Animate block did not finish loading: nothing submitted")


class VzClipWatch:
    """Follow one clip job from the page's own traffic. Reloading right after the click can drop the job, so the page is left
    alone and reloaded only as a fallback, RELOAD_S apart."""
    SUBMIT_S, RELOAD_S = 25, 90
    # requests the page makes without a job; the job itself is TriggerWorkbenchElementAnimate (seen Dec 28 2026). Any unknown
    # request counts as a submit, so a renamed one can never make a paid job look unpaid.
    IDLE_OPS = {"UpdateWorkbenchElementAnimate", "organizationCreditsUsage", "ClaimVideoPosterExtraction"}

    def __init__(self, before, prompt=None):
        self.prompt = prompt; self.before, self.ops, self.found, self.pending = set(before), [], [], {}
        cdp("Network.enable"); drain_events(); self.last = time.time()

    def _scan(self, text):
        self.found += [u for u in vz_new_clips(text, self.before, self.prompt) if u not in self.found]

    def poll(self):
        """Read the traffic since the last call: requests sent, and any new clip URL in a response or websocket frame."""
        for e in drain_events():
            m, p = e.get("method"), e.get("params") or {}
            if m == "Network.requestWillBeSent" and p["request"].get("method") == "POST" and "app.vizcom.com/api" in p["request"]["url"]:
                self.ops += re.findall(r'"operationName":"(\w+)"', p["request"].get("postData") or "") or [p["request"]["url"].split("?")[0]]; self.pending[p["requestId"]] = 1
            elif m == "Network.loadingFinished" and self.pending.pop(p.get("requestId"), None):
                try: self._scan(cdp("Network.getResponseBody", requestId=p["requestId"]).get("body"))
                except Exception: continue  # the browser dropped the body: the fallback reload reads the file again
            elif m == "Network.webSocketFrameReceived": self._scan((p.get("response") or {}).get("payloadData"))

    def submitted(self):
        """True once the page sent something other than an edit of the block itself."""
        t0 = time.time()
        while time.time() - t0 < self.SUBMIT_S:
            self.poll()
            if self.found or any(o not in self.IDLE_OPS for o in self.ops): self.last = time.time(); return True
            time.sleep(0.5)
        return False

    def assets(self):
        self.poll()
        if not self.found and time.time() - self.last > self.RELOAD_S:
            self._scan(vz_file_data()); self.last = time.time()
        return self.found


def vz_video(j):
    """One clip from the Animate block in Custom mode: references, prompt, aspect, model, sound, duration, Animate, download."""
    vz_tab(j["file_url"])
    if j.get("recover"):
        data = vz_file_data() or vz_file_data()
        if not data: raise RuntimeError("vizcom: the file's data did not load: nothing downloaded")
        new = vz_new_clips(data, set(j.get("before") or []), j.get("prompt"))
        if len(new) != 1: raise RuntimeError(f"vizcom: recover found {len(new)} new results, expected 1: nothing downloaded")
        url, secs = new[0], 0
    else:
        if not fx_wait("Animate", role="button", timeout=15): raise RuntimeError("vizcom: no Animate block in this file")
        before, old_refs = vz_videos(strict=True)  # read before the setup (a reload could drop it)
        vz_block_ready(old_refs)
        for _ in range(8):  # references left by an earlier clip
            old = vz_button(lambda s: s.startswith("Remove"))
            if not old: break
            fx_click_node(old, 0.5)
        for p in j.get("refs") or []: vz_add_ref(p, "Add reference", "Upload image", role="menuitem")
        vz_set_prompt(j["prompt"], which="animate")
        vz_dropdown(["Auto", "1:1", "21:9", "16:9", "4:3", "9:16", "3:4"], j.get("aspect") or "Auto")
        vz_dropdown(["Fast", "Pro"], j.get("model") or "Fast")
        if j.get("audio") is not None: vz_audio(j["audio"])
        vz_duration(int(j["duration"]))
        def animate_xy():
            b = vz_button(lambda s: s == "Animate", 3)
            return vz_center(b) if b else None
        vz_into_view(animate_xy, "Animate button")
        n = len(j.get("refs") or [])  # last look before paying
        if vz_ref_count() != n: raise RuntimeError(f"vizcom: the block holds {vz_ref_count()} references, wanted {n}: nothing submitted")
        if vz_prompt_text("animate").split() != j["prompt"].split(): raise RuntimeError("vizcom: the prompt changed before the click: nothing submitted")
        for want in (j.get("model") or "Fast", j.get("aspect") or "Auto"):
            if not vz_text_button(want): raise RuntimeError(f"vizcom: the Animate block does not show {want!r}: nothing submitted")
        if j.get("audio") is not None and vz_audio_state() != j["audio"]: raise RuntimeError("vizcom: the sound setting changed before the click: nothing submitted")
        now = js("+(document.querySelector('input[type=range]')||{}).value")
        if now != int(j["duration"]): raise RuntimeError(f"vizcom: Duration is {now}s, wanted {j['duration']}s: nothing submitted")
        watch = VzClipWatch(before, j["prompt"])
        url, secs = vz_generate(j.get("task_file"), int(j.get("timeout", 900)), j.get("out"), button="Animate", kind="vizcom_video",
                                assets=watch.assets, before=before, submitted=watch.submitted, prompt=j["prompt"])
    size = vz_download(url, j["save_as"])
    with open(j["save_as"], "rb") as f: head = f.read(12)
    if head[4:8] != b"ftyp": raise RuntimeError("vizcom: the download is not an mp4 (the .task file stays: run with --recover)")
    return {"file": j["save_as"], "key": url, "secs": secs, "bytes": size, "file_url": j["file_url"], "sound": vz_has_sound(j["save_as"])}

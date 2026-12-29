# Setup, for the AI agent

When the user says "set me up", use the setup page. Keep replies short, one step at a time. Never ask for a password, cookie or token.

1. Start it in the background and leave it running: `python3 tools/setup_server.py` (`python` on Windows). It opens in the user's browser. If it does not, give them the address it prints.
2. Tell them to follow the page and come back when it says **Ready**.
3. If they get stuck, the message on the page says what to fix. Two common ones:
   - **"The sign-in window is still open"**: that browser window has to be closed completely.
   - **No Modify or Animate block**: they add it in Vizcom (README, "Prepare Vizcom"), then press Check and save again.
4. When it is done, ask them to restart you, then call `check_setup` and `get_credits`. Both are free.

Do not generate a test image unless the user asks. On Vizcom it costs credits.

Without a browser page: `python3 tools/flow.py check` lists what is missing, `provider flow|vizcom` picks the service, and `signin` opens the sign-in window of the chosen service.

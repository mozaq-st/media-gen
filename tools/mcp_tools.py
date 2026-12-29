"""The MCP tool list. Names stay the same for every provider; titles and descriptions follow the active one."""
from provider import NAMES

VIZCOM_COSTS = "stills: Standard 1K/2K/4K = 4/24/32, Pro = 30/30/60, with reference images = 24 (Pro 30); clip: Fast 5 s = 55"
WORKDIR = {"type": "string", "description": "Folder that relative paths start from (default: the server's folder)"}
APPROVED = {"type": "integer", "description": "Vizcom only: the credit cost the user agreed to. Leave it out to get the price without generating anything."}


READS = {"readOnlyHint": True, "openWorldHint": True}
SETS = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
MAKES = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True}  # writes out_path and can spend credits
HINTS = {"set_provider": SETS, "generate_image": MAKES, "generate_images_batch": MAKES, "generate_video": MAKES}


def _tool(name, title, description, properties=None, required=()):
    schema = {"type": "object", "properties": properties or {}, "additionalProperties": False}
    if required:
        schema["required"] = list(required)
    return {"name": name, "title": title, "description": description, "inputSchema": schema,
            "annotations": {"title": title, **HINTS.get(name, READS)}}


def tools(p):
    """Tool definitions worded for provider p ("flow" or "vizcom")."""
    name, viz = NAMES[p], p == "vizcom"
    pay = (f"Costs Vizcom credits ({VIZCOM_COSTS}): tell the user the price, wait for their yes, then pass it as approved_credits."
           if viz else "Stills cost 0 Google Flow credits.")
    image = {
        "prompt": {"type": "string", "description": "Full image prompt (required unless recover is true)"},
        "out_path": {"type": "string", "description": "Output image path, e.g. out/still_01.png"},
        "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1", "4:3", "3:4"], "description": "Aspect ratio (default 9:16)" + (". Ignored with reference images: the result has the shape of the blank image in the Vizcom image file" if viz else "")},
        "resolution": {"type": "string", "enum": ["1K", "2K", "4K"] if viz else ["1K", "2K"], "description": "Resolution (default 1K)"},
        "images": {"type": "array", "items": {"type": "string"}, "description": "Optional reference image paths"},
        "model": {"type": "string", "description": "Standard (default) or Pro" if viz else "Google Flow image model (default Nano Banana 3)"},
    }
    video_pay = (f"Costs Vizcom credits (Fast 5 s = 55): tell the user the price, wait for their yes, then pass it as approved_credits. "
                 "For any other model or length, ask the user to read the price in Vizcom's Animate block."
                 if viz else "Costs Google Flow credits: always tell the user the model, length and cost, and wait for their yes, first.")
    return [
        _tool("get_provider", "Show active service", f"Show which service generates (now: {name}) and whether it is set up."),
        _tool("set_provider", "Switch service",
              "Switch between Google Flow and Vizcom. Only when the user asks for it: Vizcom charges for every job, Google Flow stills are free.",
              {"provider": {"type": "string", "enum": list(NAMES)}}, ["provider"]),
        _tool("check_setup", f"Check {name} setup", f"Check that the browser, the sign-in and the usage guard are ready for {name}."),
        _tool("get_credits", f"{name} credits", f"Read the signed-in account's {name} credit balance."),
        _tool("usage_status", "Usage guard status", "Show how many jobs ran this hour and today, any pause, and the recent log.",
              {"log_lines": {"type": "integer", "description": "Recent log entries to include (default 5)"}}),
        _tool("generate_image", f"Generate image with {name}", f"Generate one still with {name} and save it to out_path. {pay}",
              {**image, "approved_credits": APPROVED, "workdir": WORKDIR,
               "recover": {"type": "boolean", "description": "Vizcom: fetch a still that was submitted before and did not arrive, at the same out_path. Never charges again."}}, ["out_path"]),
        _tool("generate_images_batch", f"Generate images with {name}",
              f"Generate several stills with {name}, {'one after another' if viz else 'up to 4 side by side'}. {pay}",
              {"jobs": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["prompt", "out_path"], "properties": image}},
               "approved_credits": {**APPROVED, "description": APPROVED["description"] + " For a batch this is the total."}, "workdir": WORKDIR}, ["jobs"]),
        _tool("generate_video", f"Generate video with {name}", f"Generate one clip with {name} and save it to out_path. {video_pay}",
              {"prompt": {"type": "string", "description": "Video prompt (required unless recover is true)"},
               "out_path": {"type": "string", "description": "Output mp4 path, e.g. out/clip_01.mp4"},
               "start_image": {"type": "string", "description": "Reference image path" if viz else "Start frame path"},
               "end_image": {"type": "string", "description": "End frame path (Google Flow only)"},
               "reference_images": {"type": "array", "items": {"type": "string"}, "description": "Reference images, instead of start_image"},
               "duration": {"type": "integer", "description": "Seconds: 5-15, default 5" if viz else "Seconds: 4, 6, 8 or 10, default 8"},
               "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1"], "description": "Aspect ratio (default 9:16)"},
               "model": {"type": "string", "description": "Fast (default) or Pro" if viz else "Google Flow clip model (default: the kit's choice)"},
               **({"audio": {"type": "boolean", "description": "Sound on (true) or off (false): ask the user. Left out, Vizcom's Animate block keeps its current setting. The result says whether the clip really has a sound track."}} if viz else {}),
               "recover": {"type": "boolean", "description": "Fetch a clip that was submitted before and did not arrive. Never charges again."},
               "approved_credits": APPROVED, "workdir": WORKDIR}, ["out_path"]),
    ]

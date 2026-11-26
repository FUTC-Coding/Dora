"""Reads the exit node's byte counters (exitnode/dora.nft) once a second and writes them to
/run/dora-counters/counters.json for dora_server.py. Separate, because reading nftables needs
CAP_NET_ADMIN and the server that faces the internet shouldn't have it."""

import json
import subprocess
import time
from pathlib import Path

OUT = Path("/run/dora-counters/counters.json")

while True:
    try:
        out = subprocess.run(["/usr/sbin/nft", "-j", "list", "counters", "table", "inet", "dora"],
                             capture_output=True, text=True, check=True, timeout=5).stdout
        data = {o["counter"]["name"]: o["counter"]["bytes"] for o in json.loads(out)["nftables"] if "counter" in o}
        data["t"] = time.time()
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        tmp.replace(OUT)
    except (subprocess.SubprocessError, ValueError, OSError) as e:
        print(e, flush=True)
        time.sleep(5)
    time.sleep(1 - time.time() % 1)

"""Comprueba la aplicación local con un corte poblado. No navega a proveedores."""

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

out = Path(os.getenv("QL_HOME", "var"))
out.mkdir(parents=True, exist_ok=True)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
url = f"http://127.0.0.1:{port}"
cmd = [
    sys.executable,
    "-m",
    "streamlit",
    "run",
    "dashboard.py",
    "--server.address=127.0.0.1",
    f"--server.port={port}",
]
p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL)
try:
    for _ in range(30):
        if p.poll() is not None:
            raise RuntimeError("Servidor interrumpido")
        try:
            with urllib.request.urlopen(url + "/_stcore/health", timeout=2) as response:
                if response.read() == b"ok":
                    break
        except OSError:
            time.sleep(0.5)
    else:
        raise TimeoutError("Streamlit")
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=shutil.which("chromium"), args=["--disable-dev-shm-usage"]
        )
        page = b.new_page(viewport={"width": 1420, "height": 1020})
        page.goto(url)
        page.get_by_text("Puntos por partido", exact=True).first.wait_for(timeout=30000)
        page.locator(".js-plotly-plot").nth(1).wait_for(timeout=30000)
        page.screenshot(path=out / "dashboard.png")
        for tab in ["Cobertura", "Jugadores", "Precios", "Validación", "Operación", "Partidos"]:
            control = page.get_by_role("tab", name=tab, exact=True)
            control.click()
            expect(control).to_have_attribute("aria-selected", "true")
            expect(page.locator('[data-testid="stException"]')).to_have_count(0)
            print(tab, "OK")
        b.close()
finally:
    p.terminate()
    p.wait(timeout=12)

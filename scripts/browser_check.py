"""Exercise the real app in Chromium. Optional --screenshots saves home/research captures."""
import argparse, os, socket, subprocess, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def set_hour(page, h):
    slider=page.locator("#hour");slider.focus();slider.press("Home")
    for _ in range(h):slider.press("ArrowRight")

def run(screenshots=False):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0)); port=sock.getsockname()[1]
    url=f"http://127.0.0.1:{port}/"
    server=subprocess.Popen([str(ROOT/"run.sh")],env={**os.environ,"PORT":str(port)},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(url,timeout=1):break
            except OSError:time.sleep(.1)
        with sync_playwright() as pw:
            args={"headless":True}
            if os.environ.get("CHROMIUM_BIN"):args["executable_path"]=os.environ["CHROMIUM_BIN"]
            browser=pw.chromium.launch(**args)
            page=browser.new_page(viewport={"width":1360,"height":860},device_scale_factor=1)
            errors=[];outgoing=[]
            page.on("pageerror",lambda exc:errors.append(str(exc)))
            page.on("request",lambda r:outgoing.append(r.url) if not (r.url.startswith(url) or r.url.startswith("data:")) else None)
            page.goto(url);page.wait_for_selector("body[data-ready=true]")
            assert page.locator("#station option").count()==24
            assert "Synthetic" in page.locator("#layer").inner_text()
            if screenshots:page.screenshot(path=str(ROOT/"docs/offline-tour.png"),full_page=True)
            page.select_option("#day","5");assert page.locator("#chartday").inner_text()=="Saturday"
            set_hour(page,18);assert page.locator("#clock").inner_text()=="18:00"
            page.select_option("#station","SIM-01");assert "SIM-01" in page.locator("#identity").inner_text()
            if page.locator("#map svg path").count()<=24:raise AssertionError("Missing geography")
            # Select a different station through the map instead of the accessible select.
            visible=page.locator("path.leaflet-interactive[stroke='#ffffff'],path.leaflet-interactive[stroke='#fff']").first
            visible.dispatch_event("click");assert page.locator("#station").input_value()!="SIM-01"
            page.set_viewport_size({"width":390,"height":844});page.reload();page.wait_for_selector("body[data-ready=true]")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if screenshots and (ROOT/"web/local-atlas.json").exists():
                page.set_viewport_size({"width":1360,"height":860});page.goto(url+"?layer=research");page.wait_for_selector("body[data-ready=true]")
                assert page.locator("#station option").count()==83
                page.select_option("#station","HB102");page.select_option("#day","1");set_hour(page,17)
                page.screenshot(path=str(ROOT/"docs/research-map.png"),full_page=True)
            browser.close()
            assert not errors,errors
            assert not outgoing,outgoing
    finally:
        server.terminate();server.wait(timeout=10)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--screenshots",action="store_true");run(p.parse_args().screenshots);print("PASS: real browser, map interaction, mobile fit, zero external requests")

"""Check the private viewer with software WebGL and save matched on/off frames."""
import json
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from serve import DATA,Handler


def main():
    errors=[]
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        with sync_playwright() as play:
            browser=play.chromium.launch(channel="chrome",args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-dev-shm-usage"])
            try:
                page=browser.new_page(viewport={"width":1100,"height":750},device_scale_factor=1)
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:print(m.type,m.text[:500],flush=True) if m.type in ("error","warning") else None)
                page.goto(f"http://127.0.0.1:{server.server_port}/",wait_until="domcontentloaded",timeout=90000)
                page.wait_for_selector("body[data-ready=true]",timeout=90000,state="attached")
                audit={"loaded_splats":page.locator("body").get_attribute("data-splats")}
                for s in ("desk","shelf"):
                    page.locator("#"+s).click()
                    page.wait_for_selector(f"body[data-focus={s}]",state="attached",timeout=3000)
                    for on in (True,False):
                        page.locator("#toggle").set_checked(on)
                        page.wait_for_timeout(2000)
                        page.screenshot(path=DATA/f"{s}-{'on' if on else 'off'}.jpg",quality=92)
                    page.locator("#toggle").check()
                audit["page_errors"]=errors
                (DATA/"browser.json").write_text(json.dumps(audit,indent=2))
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()

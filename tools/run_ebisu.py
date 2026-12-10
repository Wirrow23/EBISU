"""エビスを画面なしで動かし、画像を変換して JWW を書き出す。
使い方: python3 run_ebisu.py 画像 出力.jww [ページ内で実行するJS]
"""
import pathlib, sys, base64, time
from playwright.sync_api import sync_playwright

img, out = sys.argv[1], sys.argv[2]
extra = sys.argv[3] if len(sys.argv) > 3 else ""
here = pathlib.Path(__file__).resolve().parent
html = (here.parent / "index.html").read_text()
page = here / "page.html"
page.write_text("<!doctype html><html><head><meta charset=utf-8><style>[hidden]{display:none!important}</style></head><body>" + html + "</body></html>")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--js-flags=--max-old-space-size=8000"])
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
    pg.goto(page.as_uri())
    pg.wait_for_function("document.getElementById('stats').textContent.includes('円')")
    if extra:
        pg.evaluate(extra)
    t = time.time()
    pg.set_input_files('#file', img)
    pg.wait_for_function("document.getElementById('sampleTag').hidden && result && !document.getElementById('status').textContent.includes('中…')", timeout=900000)
    pg.wait_for_timeout(500)
    print("変換", round(time.time() - t, 1), "秒 |", pg.inner_text('#stats').replace('\n', ' '), "|", pg.inner_text('#skewNote'))
    j = pg.evaluate("(()=>{const j=buildJWW();let s='';for(let i=0;i<j.bytes.length;i+=8192)s+=String.fromCharCode.apply(null,j.bytes.subarray(i,i+8192));return btoa(s)})()")
    pathlib.Path(out).write_bytes(base64.b64decode(j))
    if errs:
        print("エラー:", errs[:5])
    b.close()

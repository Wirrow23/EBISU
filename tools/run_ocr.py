"""エビスで画像を変換し、ブラウザ内OCRを実行して結果をJSONで保存する。
使い方: python3 run_ocr.py 画像 出力.json [ページ内で実行するJS] [出力.jww] [画面.png]"""
import pathlib, sys, json, time
from playwright.sync_api import sync_playwright
img,out=sys.argv[1],sys.argv[2]; extra=sys.argv[3] if len(sys.argv)>3 else ""
here=pathlib.Path(__file__).resolve().parent
html=(here.parent/"index.html").read_text()
page=here/"page_ocr.html"
page.write_text("<!doctype html><html><head><meta charset=utf-8><style>[hidden]{display:none!important}</style></head><body>"+html+"</body></html>")
with sync_playwright() as p:
    b=p.chromium.launch(args=["--js-flags=--max-old-space-size=8000"])
    pg=b.new_page(viewport={"width":1280,"height":900});errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.on("console",lambda m:print("console:",m.text) if m.type in("error","warning") else None)
    pg.route("**/*",lambda r:r.abort() if r.request.url.startswith("http") else r.continue_())
    pg.goto(page.as_uri());pg.wait_for_function("document.getElementById('stats').textContent.includes('円')")
    if extra: pg.evaluate(extra)
    pg.set_input_files('#file',img)
    pg.wait_for_function("document.getElementById('sampleTag').hidden && result && !document.getElementById('status').textContent.includes('中…')",timeout=900000)
    pg.wait_for_timeout(500);t=time.time()
    pg.evaluate("runOCR()")
    pg.wait_for_function("!document.getElementById('b-ocr').disabled",timeout=1800000)
    print("OCR",round(time.time()-t,1),"秒 |",pg.inner_text('#status'))
    data=pg.evaluate("({texts,raw:window.__ocrRaw||[],dpi:(+$('dpi').value||300)*src.shrink,w:src.w,h:src.h,hidden:result.hidden?Array.from(result.hidden).reduce((a,b)=>a+b,0):0,items:result.items.length})")
    pathlib.Path(out).write_text(json.dumps(data,ensure_ascii=False))
    if len(sys.argv)>4:
        j=pg.evaluate("(()=>{const j=buildJWW();let s='';for(let i=0;i<j.bytes.length;i+=8192)s+=String.fromCharCode.apply(null,j.bytes.subarray(i,i+8192));return btoa(s)})()")
        import base64;pathlib.Path(sys.argv[4]).write_bytes(base64.b64decode(j))
    if len(sys.argv)>5:
        u=pg.evaluate("(()=>{$('showImg').checked=false;draw();return $('cv').toDataURL()})()")
        import base64;pathlib.Path(sys.argv[5]).write_bytes(base64.b64decode(u.split(',')[1]))
    if errs: print("エラー:",errs[:5])
    b.close()

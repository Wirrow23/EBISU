"""OCR結果（run_ocr.py の JSON）を正解と比べる
使い方: python3 ocr_eval.py 結果.json 正解.json [-v]"""
import json,sys,unicodedata,re
def norm(s):
    s=unicodedata.normalize("NFKC",s).replace("㎥","m3").replace("³","3")
    s=re.sub(r"[\s<>〈〉《》「」()（）]","",s)
    return s.replace("ー","ー").replace("—","-").replace("−","-").replace("－","-").replace("x","×").replace("X","×")
def lcs(a,b):
    if not a or not b:return 0
    p=[0]*(len(b)+1)
    for ca in a:
        q=[0]
        for j,cb in enumerate(b):q.append(p[j]+1 if ca==cb else max(p[j+1],q[j]))
        p=q
    return p[-1]
d=json.load(open(sys.argv[1]));g=json.load(open(sys.argv[2]));k=g.get("k",1)
tot_r=0;tot_n=0;junk=0;ndet=0
for R in g["regions"]:
    x0,y0,x1,y1=[v*k for v in R["box"]]
    dets=[norm(t["text"]) for t in d["texts"] if x0<=(t["x0"]+t["x1"])/2<=x1 and y0<=(t["y0"]+t["y1"])/2<=y1]
    alltext="".join(dets);gts=[norm(s) for s in R["t"]]
    used=set();rs=[]
    for s in gts:
        best=0
        for i,dt in enumerate(dets):best=max(best,lcs(s,dt)/len(s))
        rs.append(best)
    gall="".join(gts);j=[dt for dt in dets if lcs(dt,gall)/max(1,len(dt))<0.5]
    tot_r+=sum(rs);tot_n+=len(rs);junk+=len(j);ndet+=len(dets)
    print(f"領域{R['box']}: 読めた率 {sum(rs)/len(rs):.0%}  検出 {len(dets)} うち無関係 {len(j)}")
    if "-v" in sys.argv:
        for s,r in zip(gts,rs):print(f"   {r:.2f} {s}")
        print("   検出:", " | ".join(dets))
print(f"合計: 読めた率 {tot_r/tot_n:.1%}  検出 {ndet} 無関係 {junk}  全体の件数 {len(d['texts'])}")

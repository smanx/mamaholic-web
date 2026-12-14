"""Compare missing referenced paths: optimized JSON vs original .bak JSON."""
import json, os
GAME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work", "project", "game")
DATA = os.path.join(GAME, "data")

def missing_from(d, name):
    vals=[]
    if name=="resources.json":
        vals=[v["path"] for v in d.values() if isinstance(v,dict) and "path" in v]
    else:
        vals=[v for v in d.values() if isinstance(v,str) and "/" in v]
    miss=[v for v in vals if not os.path.exists(os.path.join(GAME, v.replace("/",os.sep)))]
    return set(miss), len(vals)

for name in ("resources.json","localized.json"):
    cur=os.path.join(DATA,name); bak=cur+".png2webp.bak"
    if not os.path.exists(bak):
        print(name,"no backup"); continue
    d_cur=json.load(open(cur,encoding="utf-8"))
    d_bak=json.load(open(bak,encoding="utf-8"))
    m_cur,n_cur=missing_from(d_cur,name)
    m_bak,n_bak=missing_from(d_bak,name)
    # normalize .webp -> .png for bak comparison
    m_cur_norm={p.replace(".webp",".png") for p in m_cur}
    print(f"=== {name} ===")
    print(f"  refs: optimized={n_cur} original={n_bak}")
    print(f"  missing: optimized={len(m_cur)} original={len(m_bak)}")
    print(f"  new missing introduced by optimization: {len(m_cur_norm - m_bak)}")
    for p in list(m_cur_norm-m_bak)[:10]:
        print("    NEW:",p)
    print(f"  (original already missing, sample): {list(m_bak)[:3]}")

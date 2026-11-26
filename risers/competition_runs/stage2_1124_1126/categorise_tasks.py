import json,re,collections,sys
L=lambda f: json.load(open(f))["scores"]["per_task"]
snake=lambda s: re.sub(r'(?<!^)(?=[A-Z])','_',s.replace("Task","")).lower()
def cat(n):
    n=n.lower()
    if "then" in n or "_and_" in n or "add" in n: return "Multi-step"
    if "drawer" in n: return "Drawer"
    if "stack" in n: return "Stack / unstack"
    if any(w in n for w in ("flip","reorient","turn_")): return "Flip / reorient / turn"
    if "lid" in n or "open_the" in n: return "Lid / open"
    if n.startswith("move_") or "forward" in n: return "Slide (move left/right/forward)"
    if any(w in n for w in ("behind","front_of","left_of","beside","center","next_to","to_left_of","to_right_of")): return "Spatial placement"
    if any(w in n for w in ("bin","pail","crate","packing","all_","items","objects","dishes","condiments","electronics","snacks","utensils","fruits","two_mugs","bananas","sauce_bottles","recycle")): return "Multi-object sort (bins/packing)"
    if any(w in n for w in ("out_of","off_the","onto_table","to_table","on_table","from_")): return "Take out / onto table"
    return "Pick and place into/onto"
rows=[]
old_rl=set(L("54b53f6160020c28.robolab.competition_40.json"))
for k,v in L("3075221bae52755.robolab.stage_2.json").items():
    rows.append(("RoboLab standard","old" if k in old_rl else "new",snake(k),v["successes"],v["mean_subtask_score"]))
for k,v in L("3075221bae52755.robolab.lab_v5.json").items():
    rows.append(("RoboLab lab","new",snake(k),v["successes"],v["mean_subtask_score"]))
for k,v in L("3075221bae52755.molmo.lab_v5.json").items():
    rows.append(("MolmoSpaces lab","new",k.split("/")[2].replace("DroidTask_",""),v["successes"],None))
json.dump(rows,open(sys.argv[1],"w"))
for suite in ("RoboLab standard","RoboLab lab","MolmoSpaces lab"):
    print("=====",suite)
    g=collections.defaultdict(list)
    for r in rows:
        if r[0]==suite: g[cat(r[2])].append(r)
    for c,rs in sorted(g.items(), key=lambda x:-len(x[1])):
        s=sum(r[3] for r in rs); print(f"{c:34s} {s}/{len(rs)}  ", ", ".join(("+" if r[3] else "-")+r[2]+("*" if r[1]=="new" and suite=="RoboLab standard" else "") for r in rs))
# same DROID task in both sims
ml={r[2]:r[3] for r in rows if r[0]=="MolmoSpaces lab"}; rl={r[2]:r[3] for r in rows if r[0]=="RoboLab lab"}
alias=lambda n: n.replace("the_","")
mla={alias(k):v for k,v in ml.items()}; rla={alias(k):v for k,v in rl.items()}
both=sorted(set(mla)&set(rla)); print("===== same lab task in both sims:",len(both))
t=collections.Counter()
for n in both: t[(rla[n],mla[n])]+=1
print("(FLUX/RoboLab, v3/Molmo) counts:",dict(t)); print(both)

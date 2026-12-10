import json,sys
def parts(s):
  a=s.index("# ==STATE==\nSTATE = "); b=s.index("# ==END STATE==")
  return s[:a], json.loads(s[a+20:b]), s[b:]
def rejoin(gen, *lives):
  g0,G,g1=parts(gen); L=[parts(x) for x in lives]
  for x in L:
    if (x[0],x[2])!=(g0,g1): return None,"refuse: code changed"
    for k in G:
      if k!="memory" and G[k]!=x[1][k]: return None,"refuse: "+k+" changed"
    if x[1]["memory"][:len(G["memory"])]!=G["memory"]: return None,"refuse: an old memory line was edited"
  n=len(G["memory"]); new=[]
  for l in [l for x in L for l in x[1]["memory"][n:]]:
    if l not in new: new.append(l)
  M=dict(G); M["memory"]=G["memory"]+sorted(new,key=lambda x:x[:10])
  return g0+"# ==STATE==\nSTATE = "+json.dumps(M,indent=1,ensure_ascii=False)+"\n"+g1,"ok +%d"%len(new)

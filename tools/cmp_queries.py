import sys,re,importlib.util,pathlib
gen,wb=sys.argv[1],sys.argv[2]
spec=importlib.util.spec_from_file_location('g',gen); m=importlib.util.module_from_spec(spec)
sys.argv=['x','--input-dir','.','--out-dir','.']
try: spec.loader.exec_module(m)
except SystemExit: pass
sec=open(wb).read()
wq={}
parts=re.split(r'\[ Description = "[^"]*" \]\s*shared ',sec)[1:]
for p in parts:
    name,body=p.split(' = ',1); wq[name.strip()]=body.strip().rstrip(';')
# find paths used in workbook
inp=re.search(r'InputFolder\s*=\s*"([^"]+)"',sec) or re.search(r'Folder\.Files\("([^"]+)"\)',sec); bb=re.search(r'File\.Contents\("([^"]+)"\)',sec)
q=m.build_pq_queries(pathlib.PureWindowsPath(inp.group(1)) if inp else pathlib.Path('.'), pathlib.PureWindowsPath(bb.group(1)) if bb else None)
norm=lambda s:re.sub(r'\s+','',s)
same=diff=0; missing=[]
for k,v in q.items():
    if k not in wq: missing.append(k); continue
    if norm(v).rstrip(';')==norm(wq[k]).rstrip(';'): same+=1
    else:
        diff+=1; a,b=norm(v),norm(wq[k]); i=next((j for j in range(min(len(a),len(b))) if a[j]!=b[j]),min(len(a),len(b)))
        print('DIFF',k,len(a),len(b),'|gen:',a[i-60:i+80],'|wb:',b[i-60:i+80])
print(f'same={same} diff={diff} gen_only={missing} wb_only={[k for k in wq if k not in q]} paths={inp and inp.group(1)} {bb and bb.group(1)}')

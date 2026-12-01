"""Print all accepted relation bodies and linked excerpt indices for independent review."""
import sys
from audit import graph
for p in sys.argv[1:]:
    print(p)
    excerpts={}
    for item in graph(p):
        frames=item['frames'];links=[]
        for f in frames:
            q=f['excerpt']
            if q and q not in excerpts:excerpts[q]=len(excerpts)+1
            links.append((f['head'],excerpts.get(q)))
        print(item['id'], item['body'], links)
    for q,n in excerpts.items():print(n,q)

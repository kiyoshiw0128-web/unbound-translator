import json,collections
m=json.load(open('work/gym3/mapscan.json'))
HUB={k for k,v in m.items() if len(set(v['warps']+v['script_warps']))>=8}
print('hubs',HUB)
def nb(k): 
    v=m[k]; return [x for x in set(v['warps']+v['connections']+v['script_warps']) if x in m and x not in HUB]
start=['map_000_005','map_031_005']
dist={s:0 for s in start}; q=collections.deque(start)
while q:
    k=q.popleft()
    for x in nb(k):
        if x not in dist: dist[x]=dist[k]+1; q.append(x)
reg=collections.defaultdict(lambda:[999,0])
for k,d in dist.items():
    r=reg[m[k]['name']]; r[0]=min(r[0],d); r[1]+=1
for n,(d,c) in sorted(reg.items(), key=lambda x:x[1][0]): print(d,n,c)
print(len(dist),'reachable')

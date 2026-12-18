import json,re,sys,hashlib
raw=json.load(open(sys.argv[1]))
txt=''.join(x.get('text','') for x in raw if isinstance(x,dict))
h=re.search(r'časť (\d+) z (\d+) · dĺžka (\d+) znakov · sha256 ([0-9a-f]{64})',txt)
m=re.search(r'===ZALOHA-ZACIATOK (\d+)/(\d+)===\n(.*?)\n===ZALOHA-KONIEC',txt,re.S)
assert h and m, 'značky zálohy sa nenašli'
t=m.group(3)
ok_len=len(t)==int(h.group(3)); ok_sha=hashlib.sha256(t.encode()).hexdigest()==h.group(4)
d=json.loads(t)
print('casti',h.group(2),'dlzka',len(t),'ok_len',ok_len,'ok_sha',ok_sha,{k:len(v) for k,v in d['kolekcie'].items()})
if not (ok_len and ok_sha): sys.exit(2)
open(sys.argv[2],'w',encoding='utf8').write(t)

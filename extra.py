"""Find compact skeptical lines elsewhere in the same monthly archive."""
from extract import DATA, clean, deny, sharp
import re,duckdb,numpy as np,orjson,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pyarrow.parquet as pq
EXTRA=DATA/'additional'
joke=r"""(what could possibly|what could go wrong|no thanks|please (don.t|stop)|oh (great|good|god|boy)|just what (we|i|the)|the (last|only) thing .*need|(?:finally|great|wonderful)[!,] |can.t wait|my favorite part|my favourite part|where do i sign|take my money|hold my beer|nothing says|/s\b|i.m sure (that|this)|welcome to|congratulations|congrats.{1,25}(invent|discover)|literally just|step [123]:|but with|extra steps|glorified|reinvent|glad (we|someone)|now we (can|need)|a fancy|sounds like .{2,30}(nightmare|hell|scam)|let me guess|what a time to|except (now|you|that)|we used to call|we (already|used to) have|used to be called|we call (that|this)|wait (until|till)|instead of just|a solution (in|looking)|but have you tried|all fun and games|what.s next|ah yes|more like |just another|yet another|\b(lol|lmao|haha|hilarious|absurd|ridiculous|gimmick|worthless|pointless|useless|stupidity|overkill|overrated|overpriced|over.engineered|rebranded|buzzwords?|nightmare|garbage|stupidest|dumbest|boondoggle|vaporware|snake oil|parody|satire|punchline|insane)\b|great way to|just use|i.d rather|i hate|i would never|will never|a (bad|terrible|horrible|stupid|dumb) idea|who (needs|wants|asked|would)|why (would|on earth|not just)|i don.t (need|want|trust)|nobody (needs|wants|asked)|waste of|sick of|no one (wants|needs)|better off|cannot imagine|the irony|is a joke|if only (we|there)|imagine (paying|being|having)|what.s the point|faster to just|can.t even|as if (we|i)|problem (that|which|does)|no (way|chance) i|please tell me|i miss (when|the)|like uber for|isn.t (that|this) just|that.s like|this is like|a world where)"""
rx=re.compile(joke,re.I)
ban=re.compile(r"\b(slavery|assault|islam|gaza|holocaust|abuse|miscarriage|abortion|died|funeral|slur|racist|cunt|rapist|genocide|raped|fascis\w*|nude|nsfw|bastard|tits|penis|pedo|prison|violence|nazi|slave|political|president|guns?|killing|retarded|jewish|fired|murder|dumbass|rape|ass|shooting|porn)\b|\[deleted\]|\[flagged\]|[<>]|&#|\.\.\.$",re.I)
cut=re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9])|<p>')
def allowed(line):
 return len(line.split())>=5 and not line.startswith(('>','[','|','-','~','#','(','EDIT','Edit','*','"','“','http')) and not line.endswith((':',';',',')) and not (deny.search(line) or ban.search(line))
def one(f):
 out=EXTRA/(f.stem+'.rows')
 if out.exists():return
 con=duckdb.connect(config={'threads':1})
 con.execute(f"create temp view p as select * from read_parquet('{f}') where dead is not true and deleted is not true")
 a=con.execute("select id::integer i,parent::integer p from p where type='comment' and parent is not null").fetchnumpy()
 np.save(out.with_suffix('.npy'),np.column_stack([a['i'],a['p']]))
 out.with_suffix('.titles').write_bytes(orjson.dumps(con.execute("select id,title from p where type='story' and title is not null").fetchall()))
 rows=con.execute("""select id, strftime(time-interval '7 hours','%Y-%m-%d'),text from p where type='comment' and length(text) between 22 and 3200 and regexp_matches(text,?,'i')""",[joke]).fetchall()
 with out.with_suffix('.tmp').open('wb') as o:
  for i,date,txt in rows:
   if not date:continue
   for line in cut.split(txt):
    if not 24<=len(line)<=210 or not rx.search(line):continue
    l=clean(line)
    if len(l)>184 or not allowed(l):continue
    o.write(orjson.dumps([i,date,l,2+int(len(l)<110)+int('?' in l)])+b'\n');break
 out.with_suffix('.tmp').rename(out)
 print(out.stem,len(rows),flush=True)
def merge():
 existing=set()
 with open(DATA/'corpus','rb') as old:
  for b in old:existing.add(orjson.loads(b)[0])
 p=np.zeros(60000000,np.int32)
 titles={}
 fs=sorted(EXTRA.glob('*.rows'))
 for f in fs:
  a=np.load(f.with_suffix('.npy'));p[a[:,0]]=a[:,1]
  titles.update(orjson.loads(f.with_suffix('.titles').read_bytes()))
 for _ in range(8):
  a=p[p];np.copyto(p,a,where=a!=0)
 n=0
 with (DATA/'bonus').open('wb') as w:
  for f in fs:
   for b in f.open('rb'):
    i,day,line,q=orjson.loads(b)
    if i in existing:continue
    root=int(p[i]);title=titles.get(root)
    if not title or len(title)>180 or ban.search(title) or deny.search(title):continue
    w.write(orjson.dumps([i,day,line,q,root,clean(title),int(bool(sharp.search(line)))])+b'\n');n+=1
 print(n,flush=True)
if __name__=='__main__':
 EXTRA.mkdir(exist_ok=True)
 with ProcessPoolExecutor(6) as ex:
  while True:
   todo=[f for f in sorted((DATA/'raw').glob('*.parquet')) if not (EXTRA/(f.stem+'.rows')).exists()]
   list(ex.map(one,todo))
   if len(list(EXTRA.glob('*.rows')))>=237:break
   time.sleep(2)
 merge()

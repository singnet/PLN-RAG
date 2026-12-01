"""Blinded source adjudications. Numbers index literal expressions in terms/PMID.json, never arms."""
from collections import defaultdict
from blind import D,read,save
import json

source={r["pmid"]:r["text"] for r in map(json.loads,(D/"fresh.jsonl").read_text().splitlines())}
inventory=read(D/"inventory.json")
annotations=defaultdict(lambda:defaultdict(list))

def target(p,n):
    return inventory[p][n-1]

def put(p, numbers, claim):
    for i in numbers:
        annotations[p][str(i)].append(claim)

def yes(p,n,numbers):
    t=target(p,n)
    put(p,numbers,dict(key=t["id"],owner=t["owner"],covariate=t["covariate"],kind=t["kind"],status="supported",
                       flags=[],quotes=t["quotes"],reason="Expression identifies this owner and adjustment at the quoted specificity."))

def extra(p,numbers,key,owner,cov,kind,quotes,reason,flags=()):
    put(p,numbers,dict(key=key,owner=owner,covariate=cov,kind=kind,quotes=quotes,reason=reason,
                       status="unsupported" if flags else "supported",flags=list(flags)))

p="39284225"
yes(p,1,[1,2,3])
extra(p,[4,5],"U-study-relevant-confounders","whole study","relevant confounders","class",target(p,1)["quotes"],
      "The methods assign the class specifically to multinomial logistic regression.","broader_owner".split())

p="37644416"
for n,indices in [(1,[2,12]),(2,[1,11]),(3,[3,13]),(4,[5,15]),(5,[4,14]),(6,[6,16,31])]:yes(p,n,indices)
result=source[p].split("Adjusted for parental education,")[1].split(" The adjustment for parental education")[0]
quote="Adjusted for parental education,"+result
for i,owner in [(7,"Africa overweight/obesity PR"),(8,"Asia excluding South Asia overweight/obesity PR"),(9,"Asia excluding South Asia WHtR PR"),(10,"Southern/Eastern Europe overweight/obesity PR")]:
    extra(p,[i],f"PR-{i}",owner,"unspecified","unspecified",[quote],
          "The result-specific predicate states adjustment without identifying a covariate. The results passage supports the adjusted estimate.")

p="39198601"
for n,indices in [(1,[11,16,31,40,43,49,60,66,77]),(2,[14,19]),(3,[15,20]),(4,[13,18]),(5,[12,17]),
                  (6,[1,2,28,34,35,46,57,63,71,72]),(7,[3,7]),(8,[5,9]),(9,[6,10]),(10,[4,8])]:yes(p,n,indices)
for nums,key,n in [([29,36,37,47,58,64,73,74],"cancer",10),([32,41,44,50,61,67,69,70],"cardiovascular",5)]:
    extra(p,nums,key+"-fully-adjusted",key+" mortality fully adjusted model","unspecified","unspecified",target(p,n)["quotes"],
          "The model label preserves adjustment status but does not name a member of its set.")
p="38394287"
yes(p,1,[1,3,5])
yes(p,2,[2,4,6])
yes(p,3,[49])
p="40059996"
yes(p,18,[1])
by_member={
    1:[26],2:[24],3:[28],4:[14,32,46],5:[8,23,40],6:[7,22,39],7:[9,25],8:[4,19,37],9:[13,31,44],
    10:[12,30,43],11:[5,21,38],12:[16,34,48],13:[11,29,42],14:[15,33,47],15:[10,27,41],
    16:[3,18,36],17:[2,17,35],18:[45],19:[6,49]}
for n,indices in by_member.items():
    t=target(p,n)
    cov="confounders (unqualified)" if n==19 else "air pollution" if n==17 else t["covariate"]
    flags=["broader_owner"]+(["qualifier_loss"] if n==19 else [])
    extra(p,indices,"study|"+cov,"paper",cov,t["kind"],t["quotes"],
          "The paper is explicitly the filler. The passage assigns this adjustment to a relationship or sensitivity analysis. A study identifier does not resolve which analysis.",flags)
extra(p,[20],"study|built environment","paper","built environment (unspecified)","member",target(p,17)["quotes"],
      "The study filler is broader than the TTS association and the unqualified built-environment symbol omits the air-pollution specification.",["broader_owner","qualifier_loss"])
p="39433104"
for n in range(1,6):yes(p,n,[n])
yes(p,7,[6,7,21,22])

"""Instrument and independently reduce the exact 2026-12-10 locked HGAT run."""
import argparse
import collections as c
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import torch


PINS = {
    "l01-actual-hgat-20261210.py": "9a23118d261aa37846391e256f3f5f2e96601603590489d3b6dfbeb7c4a2eff2",
    "l01-actual-hgat-locked.json": "feee01158589e7c275e5e2f34f4f26ec1b1f8c4b7ad08cb4dbad7c1ce420647a",
    "l01-actual-hgat-result.json": "2de96c73c1b7e8ed92b6277df1dbc35b80ae72de3c1460a04ab8915393797212",
    "l01-native-sr-chem-frame.json": "82f2a97f1b4b230a26a5d0ed1c7222ca2a1e64b7e309ae09e67ea140bc539da0",
    "l01-expand-chem-frame.json": "b4e795befd6da27ba1232e8b137968050a96503e16e8509fdeb423b9e708f0ca",
    "l01-fresh-hgat-feasibility-frame.json": "a2c9e6fb6cd62f977c7c210bd29a714de0422ab0082fd622dc09845764d02ea9",
    "l01-sr-exploratory-manifest.json": "2fe603f043f5e3dc5fc98bb67cdceede7d9ec24e3e1bbe6e222bf5557546c363",
}
SCOPES = ("strict", "sensitivity")
ARMS = ("gating", "concat", "semantic")
SEEDS = (31, 67, 101)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def instrument(source, private, pin):
    code = source.read_text(encoding="utf-8")
    marker = "                    vals[g].append([rank<=1,rank<=5,rank<=10,1/rank])"
    assert code.count(marker) == 1
    patched = code.replace(marker, """                    rank_log.write(json.dumps([name,mode,seed,*g,keys[a],keys[b],size-1,rank])+"\\n")
"""+marker)
    end = 'RES=ROOT/"l01-actual-hgat-result.json"'
    assert patched.count(end) == 1
    # Preserve the original source path/hash check, but never overwrite its result.
    patched = patched.replace(end, 'RES=replay_result')
    assert patched.count('if sys.argv[1:]==["freeze"]: freeze()') == 1
    patched = patched[:patched.index('if sys.argv[1:]==["freeze"]: freeze()')]
    with (private/"ranks.jsonl").open("x", encoding="utf-8") as log:
        ns = dict(__file__=str(source), rank_log=log, replay_result=private/"replay-result.json")
        exec(compile(patched, str(source), "exec"), ns)
        ns["execute"](pin)


def reduce(private, manifest, original):
    ranks = {}
    with (private/"ranks.jsonl").open(encoding="utf-8") as log:
        for line in log:
            scope,arm,seed,a,b,u,v,n,rank=json.loads(line)
            k=(scope,arm,seed,u,v)
            assert k not in ranks and (a,b)==tuple(sorted((u,v)))
            assert n==len(manifest["scopes"][scope]["features"])-1 and 1<=rank<=n
            ranks[k]=rank
    expected={(s,a,z,u,v) for s in SCOPES for a in ARMS for z in SEEDS for u,v in manifest["scopes"][s]["parts"]["test"]}
    assert set(ranks)==expected
    weights = {}
    unordered={}
    metrics={}
    max_error=0.
    for s in SCOPES:
        unordered[s]=c.defaultdict(list)
        for u,v in manifest["scopes"][s]["parts"]["test"]:
            unordered[s][tuple(sorted((u,v)))].append((u,v))
        matrix={}
        for arm in ARMS:
            values=[]
            for ds in (unordered[s][p] for p in sorted(unordered[s])):
                block=[ranks[s,arm,z,u,v] for z in SEEDS for u,v in ds]
                values.append(np.mean([(r<=1,r<=5,r<=10,1/r) for r in block],axis=0))
            matrix[arm]=np.asarray(values)*100
        observed=original["result"][s]
        rng=np.random.default_rng(4009)
        draws=rng.integers(len(unordered[s]),size=(5000,len(unordered[s])))
        for arm,data in matrix.items():
            max_error=max(max_error,float(np.max(np.abs(data.mean(0)-observed["metrics"][arm]))))
            if arm!="gating":
                delta=matrix["gating"]-data
                max_error=max(max_error,float(np.max(np.abs(delta.mean(0)-observed["deltas"][arm]["points"]))),
                    float(np.max(np.abs(np.quantile(delta[draws].mean(1),[.025,.975],axis=0).T-observed["deltas"][arm]["interval"]))))
    assert max_error<1e-10, max_error
    shared=set(unordered["strict"]) & set(unordered["sensitivity"])
    extra=set(unordered["sensitivity"])-shared
    assert set(unordered["strict"])==shared
    assert all(unordered["strict"][p]==unordered["sensitivity"][p] for p in shared)
    def partition(s,pairs):
        sums={}
        hits={}
        crossings={}
        for a in ("gating","semantic"):
            sums[a]=sum(Fraction(ranks[s,a,z,u,v]<=10,len(SEEDS)*len(unordered[s][p]))
                        for p in pairs for u,v in unordered[s][p] for z in SEEDS)
            hits[a]=[sum(ranks[s,a,z,u,v]<=10 for p in pairs for u,v in unordered[s][p]) for z in SEEDS]
        for z in SEEDS:
            flags=[(ranks[s,"gating",z,u,v]<=10,ranks[s,"semantic",z,u,v]<=10)
                   for p in pairs for u,v in unordered[s][p]]
            crossings[z]=[flags.count((True,False)),flags.count((False,True))]
        return dict(groups=len(pairs),sums={a:str(v) for a,v in sums.items()},hits=hits,
                    gating_only_semantic_only=crossings,delta=(sums["gating"]-sums["semantic"])/len(pairs))
    A=partition("strict",shared); B=partition("sensitivity",shared); X=partition("sensitivity",extra)
    w=Fraction(len(shared),len(shared)+len(extra))
    terms=[w*(B["delta"]-A["delta"]),(1-w)*(X["delta"]-A["delta"])]
    transitions={}
    for a in ("gating","semantic"):
        transitions[a]=[]
        for z in SEEDS:
            flags=[(ranks["strict",a,z,u,v]<=10,ranks["sensitivity",a,z,u,v]<=10)
                   for p in shared for u,v in unordered["strict"][p]]
            transitions[a].append([flags.count((False,True)),flags.count((True,False))])
    return dict(rows=len(ranks),max_error=max_error,partitions=[dict(x,delta_pp=float(x["delta"]*100),delta=str(x["delta"])) for x in (A,B,X)],
                shared_change_then_mix_pp=[float(x*100) for x in terms],total_shift_pp=float(sum(terms)*100),
                arm_threshold_gains_losses_by_seed=transitions)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("private_output",type=Path,help="existing owner-restricted directory, outside Git")
    p.add_argument("--reduce-only",action="store_true")
    args=p.parse_args()
    assert torch.__version__=="2.9.0+cpu" and np.__version__=="2.2.6" and sys.version_info[:3]==(3,10,11)
    inputs=args.inputs.resolve(strict=True)
    private=args.private_output.resolve(strict=True)
    assert private.is_dir() and all(not (parent/".git").exists() for parent in (private,*private.parents))
    for k,v in PINS.items():
        assert digest((inputs/k).read_bytes())==v,k
    manifest=json.loads((inputs/"l01-actual-hgat-locked.json").read_bytes())
    assert manifest["program"]==PINS["l01-actual-hgat-20261210.py"]
    original=json.loads((inputs/"l01-actual-hgat-result.json").read_bytes())
    assert original["manifest"]==PINS["l01-actual-hgat-locked.json"]
    if not args.reduce_only:
        instrument(inputs/"l01-actual-hgat-20261210.py",private,original["manifest"])
    assert digest((private/"replay-result.json").read_bytes())==PINS["l01-actual-hgat-result.json"]
    summary=reduce(private,manifest,original)
    summary["rank_sha256"]=digest((private/"ranks.jsonl").read_bytes())
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()

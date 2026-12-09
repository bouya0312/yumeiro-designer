"""Append validated clothing to a disposable staging copy, never the live checkout."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from batch_gate import inspect_batch, safe_file

PREFIX = "const clothingCatalog = "
SUFFIX = ";\nfunction buildCatalog("

def read_catalog(script):
    before, sep, rest = script.partition(PREFIX)
    if not sep or rest.count(SUFFIX)!=1:
        raise ValueError("catalog anchors missing")
    raw, after = rest.split(SUFFIX,1)
    return before,json.loads(raw),after

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fingerprint(root,item):
    paths=[*item["sources"],item["thumbnail"]]
    for l in item["layers"]:
        paths.append(l["art"])
        if l.get("mask"): paths.append(l["mask"])
    return {p:digest(safe_file(root,p)) for p in sorted(set(paths))}

def metadata_hash(item):
    return hashlib.sha256(json.dumps(item,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

CHECKS={"style","fit","layering","fixed_colors","thumbnail"}

def review_valid(root,item,verdict,engine):
    try:
        if verdict.get("verdict")!="pass" or verdict.get("files")!=fingerprint(root,item):
            return False
        if verdict.get("metadata")!=metadata_hash(item) or verdict.get("engine")!=engine:
            return False
        if set(verdict.get("checks",{}))!=CHECKS or any(v!="pass" for v in verdict["checks"].values()):
            return False
        if not str(verdict.get("reviewer","")).strip() or not str(verdict.get("notes","")).strip():
            return False
        attempt = verdict.get("attempt")
        if type(attempt) is not int or attempt < 1:
            return False
        if attempt > 3:
            history_path = (root / "history.json").resolve()
            if not history_path.is_relative_to(root.resolve()):
                return False
            history = json.loads(history_path.read_text(encoding="utf-8"))[item["id"]]
            if [row["revision"] for row in history] != list(range(attempt)):
                return False
            if history[-1]["verdict"] != "pass" or any(
                not row.get("extra_revision_reason", "").strip() for row in history[3:]
            ):
                return False
        evidence=verdict.get("evidence",{})
        required={"original.png","light.png","dark.png",*[f"pattern-{i}.png" for i in range(1,6)],
                  *["sheet-"+bg+".png" for bg in ("ffffff","382c45","c9e9f4")],
                  *["detail-"+r+".png" for r in ("neck-shoulders","sleeves","waist","hem","feet","hair")]}
        if not isinstance(evidence,dict) or not required.issubset({Path(p).name for p in evidence}):
            return False
        return all(Path(p).parent.name==item["id"] and digest(safe_file(root,p))==h for p,h in evidence.items())
    except (ValueError,TypeError,KeyError,OSError,AttributeError):
        return False

def prepare(dev,manifest_path,output,review_path=None):
    dev=dev.resolve();output=output.resolve()
    if output.exists() or output.is_relative_to(dev.parent):
        raise ValueError("output must be a new directory outside source checkout")
    root=manifest_path.resolve().parent
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    report=inspect_batch(root,manifest)
    before,catalog,after=read_catalog((dev/"js/game.js").read_text(encoding="utf-8"))
    if catalog["schema"]!=1: raise ValueError("unsupported catalog")
    known={i["id"] for items in catalog["categories"].values() for i in items}
    if known.intersection(i["id"] for i in manifest["items"]):
        raise ValueError("candidate ID already registered")
    engine=digest(dev/"js/game.js")
    reviews=json.loads(review_path.read_text(encoding="utf-8")) if review_path else {}
    files={}
    registered=[]
    for item,result in zip(manifest["items"],report["items"]):
        ident=item["id"];category=item["category"]
        verdict = reviews.get(ident, {})
        if review_path and verdict.get("verdict") == "pass":
            if result["errors"] or not review_valid(root,item,verdict,engine):
                raise ValueError(f"Approved candidate did not pass the evidence gate: {ident}")
        elif review_path or result["errors"]:
            continue
        items=catalog["categories"][category]
        index=len(items)
        entry={"id":ident,"label":item["label"],"layers":[]}
        for l in item["layers"]:
            art=ident.lower()+"_"+l["role"]+".png"
            tint=bool(l.get("mask"))
            entry["layers"].append({"role":l["role"],"art":art,"origin":l["origin"],"tint":tint})
            files["assets/layers/"+art]=safe_file(root,l["art"])
            if tint: files["assets/layers/"+art[:-4]+"_tintmask.png"]=safe_file(root,l["mask"])
        files[f"assets/thumbnails/{category}{index}.png"]=safe_file(root,item["thumbnail"])
        items.append(entry)
        registered.append({"id":ident,"category":category,"index":index,"files":fingerprint(root,item),"metadata":metadata_hash(item),"engine":engine})
    if not registered: raise ValueError("no eligible candidates")
    available = {item["category"]: set() for item in registered}
    for item in registered:
        available[item["category"]].add(item["id"])
    coordinates = []
    for preset in manifest.get("coordinates", []):
        items = preset["items"]
        if set(items) not in ({"top", "bottom"}, {"dress"}) or not preset["label"].strip():
            raise ValueError("invalid coordinate")
        if all(ident in available.get(category, ()) for category, ident in items.items()):
            coordinates.append(preset)
    if coordinates:
        catalog.setdefault("coordinates", []).extend(coordinates)

    for name in files:
        if (dev/name).exists(): raise ValueError("existing asset collision: "+name)
    try:
        output.mkdir(parents=True,exist_ok=False)
        for directory in ("assets","css","js"): shutil.copytree(dev/directory,output/directory)
        shutil.copy2(dev/"index.html",output/"index.html")
        for name,src in files.items(): shutil.copy2(src,output/name)
        script=before+PREFIX+json.dumps(catalog,ensure_ascii=False,indent=2)+SUFFIX+after
        # Isolate localStorage from formal and public preview.
        script=script.replace("const key='mira-v120';","const key='mira-batch-local';")
        (output/"js/game.js").write_text(script,encoding="utf-8")
        (output/"batch-registration.json").write_text(json.dumps({"mode":"reviewed-staging" if review_path else "unreviewed-local-only","registered":registered,"preflight":report},ensure_ascii=False,indent=2),encoding="utf-8")
    except Exception:
        shutil.rmtree(output,ignore_errors=True)
        raise
    return registered

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--dev",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--review",type=Path)
    a=p.parse_args()
    print(json.dumps(prepare(a.dev,a.manifest,a.output,a.review),ensure_ascii=False))

if __name__=="__main__": main()

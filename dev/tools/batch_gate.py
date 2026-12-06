"""Preflight exactly three logical clothing candidates; never copy into live assets."""
import argparse
import json
import re
from pathlib import Path
from PIL import Image
import numpy as np

CATEGORIES = {"top": "T", "bottom": "B", "dress": "D", "shoes": "S", "wrist": "W", "hair": "H"}
SIZE = (1200, 2400)

def safe_file(root, value):
    if not isinstance(value, str) or not value:
        raise ValueError("missing file path")
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file() or path.suffix.lower() != ".png":
        raise ValueError(f"invalid candidate PNG path: {value}")
    with Image.open(path) as im:
        if im.format != "PNG":
            raise ValueError("PNG required")
        im.verify()
    return path

def rgba(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGBA"))

def inspect_item(root, item):
    errors = []
    try:
        category = item["category"]
        ident = item["id"]
        if category not in CATEGORIES or not re.fullmatch(CATEGORIES[category] + r"[0-9]{2,}", ident):
            raise ValueError("invalid category/ID")
        if not isinstance(item["label"], str) or not item["label"].strip():
            raise ValueError("empty label")
        sources = item["sources"]
        if not isinstance(sources, list) or not sources:
            raise ValueError("source originals required")
        for source in sources:
            safe_file(root, source)
        thumb = rgba(safe_file(root, item["thumbnail"]))
        if not thumb[:,:,3].any():
            raise ValueError("empty thumbnail")
        layers = item["layers"]
        if not isinstance(layers, list) or not layers:
            raise ValueError("missing layers")
        roles = [layer["role"] for layer in layers]
        expected = {"top":{"front"}, "bottom":{"front"}, "dress":{"front"}, "shoes":{"left","right"}, "wrist":{"left","right"}, "hair":{"front"}}[category]
        allowed = expected | ({"rear"} if category=="dress" else set())
        if not expected.issubset(roles) or not set(roles).issubset(allowed) or len(roles)!=len(set(roles)):
            raise ValueError("invalid layer roles")
        for layer in layers:
            art = rgba(safe_file(root, layer["art"]))
            h,w = art.shape[:2]
            origin = layer["origin"]
            if not isinstance(origin,list) or len(origin)!=2 or any(type(v)!=int for v in origin):
                raise ValueError("integer origin required")
            x,y = origin
            if not (0<=x<=SIZE[0]-w and 0<=y<=SIZE[1]-h):
                raise ValueError("layer outside canvas")
            alpha = art[:,:,3]
            if not alpha.any() or not (alpha==0).any():
                raise ValueError("art must contain visible and transparent pixels")
            mask_file = layer.get("mask")
            if category!="hair" and layer["role"]!="rear" and not mask_file:
                raise ValueError("tint mask required")
            if mask_file and (category=="hair" or layer["role"]=="rear"):
                raise ValueError("fixed-color layer must not have a mask")
            if mask_file:
                mask = rgba(safe_file(root, mask_file))
                if mask.shape!=art.shape:
                    raise ValueError("mask size differs")
                if not np.array_equal(mask[:,:,0],mask[:,:,1]) or not np.array_equal(mask[:,:,0],mask[:,:,2]):
                    raise ValueError("grayscale mask required")
                coverage = np.where(mask[:,:,3]>0,mask[:,:,0],0)
                if not coverage.any() or not (coverage==0).any() or ((coverage>0)&(alpha==0)).any():
                    raise ValueError("invalid tint coverage")
    except (KeyError, ValueError, TypeError, OSError, AttributeError) as exc:
        errors.append(str(exc))
    return errors

def inspect_batch(root, manifest):
    items=manifest.get("items")
    if not isinstance(items,list) or len(items)!=3 or any(not isinstance(i,dict) for i in items):
        raise ValueError("batch must contain exactly three logical items")
    ids=[i.get("id") for i in items]
    if any(not isinstance(i,str) for i in ids) or len(set(ids))!=3:
        raise ValueError("three unique item IDs required")
    result=[]
    for item in items:
        errors=inspect_item(root,item)
        result.append({"id":item["id"],"status":"quarantine" if errors else "preflight_pass","errors":errors,"visual_review":"pending","registration_allowed":False})
    return {"items":result,"all_preflight_pass":all(not i["errors"] for i in result)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    report=inspect_batch(a.manifest.parent,json.loads(a.manifest.read_text(encoding="utf-8")))
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
    raise SystemExit(0 if report["all_preflight_pass"] else 1)

if __name__=="__main__":
    main()

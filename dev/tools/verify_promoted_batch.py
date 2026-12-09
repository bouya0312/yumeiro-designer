"""Verify promoted BATCH-001 assets and exercise the released catalog."""
import json
import sys
from pathlib import Path
from batch_publish import verify
from batch_register import read_catalog,digest

stage=Path(sys.argv[1])
dev=Path(__file__).resolve().parents[1]
root=dev/"batches/BATCH-001"
manifest=json.loads((root/"manifest.json").read_text())
review=json.loads((root/"review-06/review-approved.json").read_text())
catalog=read_catalog((stage/"js/game.js").read_text())[1]
registered=[]
for item in manifest["items"]:
    ident,k=item["id"],item["category"]
    assert review[ident]["verdict"]=="pass"
    index=next(i for i,v in enumerate(catalog["categories"][k]) if v["id"]==ident)
    entry=catalog["categories"][k][index]
    for layer,actual in zip(item["layers"],entry["layers"],strict=True):
        assert layer["origin"]==actual["origin"] and layer["role"]==actual["role"]
        for src,dst in [(layer["art"],actual["art"]),(layer["mask"],actual["art"][:-4]+"_tintmask.png")]:
            assert digest(stage/"assets/layers"/dst)==review[ident]["files"][src]==digest(root/src)
    assert digest(stage/"assets/thumbnails"/f"{k}{index}.png")==review[ident]["files"][item["thumbnail"]]
    registered.append({"id":ident,"category":k,"index":index})
assert len(registered)==3
verify(stage,registered)

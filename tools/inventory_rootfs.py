#!/usr/bin/env python3
"""Produce a safe, deterministic inventory of an extracted router root filesystem."""
import os,sys,stat,json,hashlib
from pathlib import Path
root=Path(sys.argv[1])
rows=[]
for p in sorted(root.rglob("*")):
    try:
        s=p.lstat()
        rel="/"+str(p.relative_to(root))
        row={"path":rel,"mode":oct(stat.S_IMODE(s.st_mode)),"uid":s.st_uid,"gid":s.st_gid}
        if p.is_symlink():
            row["type"]="symlink"; row["target"]=os.readlink(p)
        elif p.is_dir(): row["type"]="directory"
        elif p.is_file():
            row["type"]="file"; row["bytes"]=s.st_size
            if s.st_size <= 64*1024*1024:
                h=hashlib.sha256()
                with p.open("rb") as f:
                    for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
                row["sha256"]=h.hexdigest()
        else: row["type"]="special"
        rows.append(row)
    except (OSError,PermissionError) as e:
        rows.append({"path":str(p),"error":str(e)})
for row in rows: print(json.dumps(row,ensure_ascii=False,sort_keys=True))

"""Offline pinned Comfy-style graph proposal; not a rendering adapter or approval.

The trusted runner must independently authenticate the template, actual node code,
model hashes, permissions, resource limits, network isolation and job scope.
No API request, model download, custom node installation, or external service.
"""
import hashlib
import re
from factory.quality.stream_replay import canonical, decode

NODE_ID=re.compile(r"[0-9]{1,9}\Z")
CLASS=re.compile(r"[A-Za-z0-9_ .:-]{1,120}\Z")
SHA=re.compile(r"[a-f0-9]{64}\Z")
MAX_NODES=64
# Narrow v1: only these integer settings may be changed; no arbitrary strings,
# filenames, URLs, model paths, prompts, custom classes or links.
BOUNDS={"seed":(0,2**53-1),"steps":(1,50),"width":(64,2048),"height":(64,2048),"batch_size":(1,4)}


def need(ok):
    if not ok:
        raise ValueError("invalid graph contract")


def graph_check(graph, allowed_classes):
    need(isinstance(graph,dict) and 0<len(graph)<=MAX_NODES)
    links={}
    for key,node in graph.items():
        need(isinstance(key,str) and NODE_ID.fullmatch(key) and isinstance(node,dict)
             and set(node)=={"class_type","inputs"})
        cls=node["class_type"]
        need(isinstance(cls,str) and CLASS.fullmatch(cls) and cls in allowed_classes)
        inputs=node["inputs"]
        need(isinstance(inputs,dict) and len(inputs)<=64)
        dependencies=set()
        for name,value in inputs.items():
            need(isinstance(name,str) and 0<len(name)<=120)
            if isinstance(value,list):
                need(len(value)==2 and isinstance(value[0],str) and value[0] in graph
                     and type(value[1]) is int and 0<=value[1]<=31)
                dependencies.add(value[0])
            else:
                need(type(value) in (str,int,float,bool) and
                     (not isinstance(value,str) or len(value)<=4096))
        links[key]=dependencies
    remaining=dict(links)
    while remaining:
        ready={k for k,v in remaining.items() if not(v & remaining.keys())}
        need(bool(ready))
        for key in ready:
            del remaining[key]


def prepare(raw, trusted_policy, edits):
    """Compare exact bytes with separately trusted policy, patch bounded integer slots.
    Return candidate graph bytes only. Not a full ComfyUI schema/type validator.
    """
    try:
        need(isinstance(trusted_policy,dict) and set(trusted_policy)=={"template_sha256","classes","editable"})
        digest=trusted_policy["template_sha256"]
        need(isinstance(digest,str) and SHA.fullmatch(digest)
             and isinstance(raw,bytes) and hashlib.sha256(raw).hexdigest()==digest)
        classes=trusted_policy["classes"]
        need(isinstance(classes,list) and 0<len(classes)<=MAX_NODES and
             all(isinstance(x,str) and CLASS.fullmatch(x) for x in classes) and len(set(classes))==len(classes))
        graph=decode(raw)
        graph_check(graph,set(classes))
        editable=trusted_policy["editable"]
        need(isinstance(editable,dict) and len(editable)<=MAX_NODES)
        for node,fields in editable.items():
            need(node in graph and isinstance(fields,list) and len(set(fields))==len(fields)
                 and all(isinstance(f,str) and f in BOUNDS and f in graph[node]["inputs"]
                         and type(graph[node]["inputs"][f]) is int for f in fields))
        need(isinstance(edits,list) and len(edits)<=16)
        seen=set()
        for edit in edits:
            need(isinstance(edit,dict) and set(edit)=={"node","field","value"})
            node,field,value=edit["node"],edit["field"],edit["value"]
            need(isinstance(node,str) and isinstance(field,str) and field in editable.get(node,[])
                 and (node,field) not in seen and type(value) is int)
            low,high=BOUNDS[field]
            need(low<=value<=high)
            seen.add((node,field))
            graph[node]["inputs"][field]=value
        # Bound every recognized sizing setting after applying edits, including
        # untouched settings. Render node behavior and actual VRAM are independent.
        for node in graph.values():
            values=node["inputs"]
            for field,(low,high) in BOUNDS.items():
                if field in values:
                    v=values[field]
                    need(type(v) is int and low<=v<=high)
            if "width" in values and "height" in values:
                need(values["width"]*values["height"]*values.get("batch_size",1)<=4_194_304)
        graph_check(graph,set(classes))
        result=canonical(graph)
        need(len(result)<=65536)
        return {"status":"CANDIDATE GRAPH","graph":result,"template_sha256":digest,
                "graph_sha256":hashlib.sha256(result).hexdigest(),"release_authorized":False,
                "execution_authorized":False,"actual_node_model_identity":"NOT CHECKED"}
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        return {"status":"BLOCK","release_authorized":False,"execution_authorized":False}

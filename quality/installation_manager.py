"""Read-only exact-lock planner. No package solving, execution, or authorization.
Inventory and lock must come from independently authenticated evidence. Every
application gets a new immutable environment; existing environments are never
mutated. Shared native/system resources are treated as protected.
"""
import hashlib
import json
import re

ID = re.compile(r'[a-z0-9][a-z0-9_.-]{0,99}\Z')
VER = re.compile(r'[0-9][A-Za-z0-9.+:_~-]{0,79}\Z')
SHA = re.compile(r'[a-f0-9]{64}\Z')
MAX = 256


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def identity(value):
    require(isinstance(value, str) and ID.fullmatch(value), 'invalid identity')
    return value


def version(value):
    require(isinstance(value, str) and VER.fullmatch(value), 'invalid version')
    return value


def plan(lock, inventory, target):
    """Build plans only for a complete exact dependency graph. No action is run.

    Each lock row: id/version/scope/platform/sha256/requires. Each requires item
    names a locked id. scope is isolated or shared. 'shared' requires a matching
    installed and independently runtime-verified host dependency; no global
    installs or upgrades are scheduled. No arbitrary command or file path fields.
    """
    try:
        identity(target)
        require(isinstance(inventory, dict) and set(inventory) == {'platform','environments','shared'}, 'inventory schema')
        host = identity(inventory['platform'])
        envs, shared = inventory['environments'], inventory['shared']
        require(isinstance(envs, dict) and len(envs)<=MAX and isinstance(shared,dict) and len(shared)<=MAX, 'inventory bounds')
        for name, deps in envs.items():
            identity(name)
            require(isinstance(deps,dict) and len(deps)<=MAX, 'environment schema')
            for dep, actual in deps.items(): identity(dep); version(actual)
        for dep, evidence in shared.items():
            identity(dep)
            require(isinstance(evidence,dict) and set(evidence)=={'manager_version','runtime_version','runtime_verified'}, 'shared evidence schema')
            for field in ('manager_version','runtime_version'):
                if evidence[field] is not None: version(evidence[field])
            require(type(evidence['runtime_verified']) is bool,'runtime flag')
        require(target not in envs, 'target environment already exists')
        require(isinstance(lock,list) and 0<len(lock)<=MAX,'lock bounds')
        rows={}
        for row in lock:
            require(isinstance(row,dict) and set(row)=={'id','version','scope','platform','sha256','requires'},'lock schema')
            key=identity(row['id']);version(row['version']);identity(row['platform'])
            require(key not in rows,'duplicate locked identity')
            require(row['scope'] in ('isolated','shared'),'unknown scope')
            require(row['platform'] in ('any',host),'platform mismatch: '+key)
            require(isinstance(row['sha256'],str) and SHA.fullmatch(row['sha256']),'missing artifact hash')
            req=row['requires'];require(isinstance(req,list) and len(req)<=MAX,'dependency bounds')
            for d in req: identity(d)
            require(len(req)==len(set(req)),'duplicate edge')
            rows[key]=row
        for k,r in rows.items():
            require(all(x in rows for x in r['requires']),'unresolved dependency: '+k)
        # A shared package cannot rely on a newly isolated dependency.
        for k,r in rows.items():
            if r['scope']=='shared': require(all(rows[x]['scope']=='shared' for x in r['requires']),'shared depends on isolated: '+k)
        order=[]; pending=set(rows)
        while pending:
            ready=sorted(k for k in pending if all(d not in pending for d in rows[k]['requires']))
            require(bool(ready),'dependency cycle')
            order.extend(ready);pending.difference_update(ready)
        actions=[]; blockers=[]; coexist=[]
        for key in order:
            row=rows[key];want=row['version']
            if row['scope']=='shared':
                e=shared.get(key)
                if not e or not e['runtime_verified'] or e['runtime_version']!=want or e['manager_version']!=want:
                    blockers.append({'id':key,'reason':'shared dependency absent, different or unverified; no host changes'})
                else: actions.append({'id':key,'version':want,'action':'reuse_verified_shared'})
            else:
                actions.append({'id':key,'version':want,'sha256':row['sha256'],'action':'stage_in_new_environment'})
                for name,deps in sorted(envs.items()):
                    if key in deps and deps[key]!=want: coexist.append({'id':key,'existing_environment':name,'existing_version':deps[key],'new_version':want})
        return {'status':'BLOCK' if blockers else 'PLAN_ONLY','release_authorized':False,'execution_authorized':False,
                'target':target,'inventory_sha256':digest(inventory),'lock_sha256':digest(sorted(lock,key=lambda x:x['id'])),
                'actions':[] if blockers else actions,'blockers':blockers,'coexisting_versions':coexist,
                'existing_environments_unchanged':True,'next_checks':['verify artifact bytes and provenance','stage offline in fresh environment','test target and protected programs','independent review before activation'],
                'rollback':'discard only the newly staged environment; never roll back shared packages automatically'}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError) as exc:
        return {'status':'BLOCK','reason':str(exc)[:200],'execution_authorized':False,'release_authorized':False,'actions':[]}

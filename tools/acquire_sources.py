"""Clone candidates on explicit opt-in; record commits and license hashes. No build."""
import argparse, hashlib, json, pathlib, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def git(*args, cwd=None):
    return subprocess.check_output(['git',*args],cwd=cwd,text=True,timeout=900).strip()
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--list',action='store_true'); ap.add_argument('--execute',action='store_true'); ap.add_argument('--tier',type=int,choices=[1,2,3],default=1); ap.add_argument('--lock',type=pathlib.Path); a=ap.parse_args()
    sources=json.loads((ROOT/'docs/MANIFESTO_FONTES.json').read_text())['sources']
    selected=[s for s in sources if s['tier']<=a.tier and s['git']]
    if a.list or not a.execute:
        for s in selected: print(s['tier'],s['name'],s['git'],s['license'])
        return
    previous=json.loads(a.lock.read_text()) if a.lock else {}; out=ROOT/'vendor'; out.mkdir(exist_ok=True); result=dict(previous); failed=False
    for s in selected:
        name=s['name']; repo=out/name
        try:
            if not repo.exists(): git('clone','--no-checkout',s['git'],str(repo))
            if git('remote','get-url','origin',cwd=repo)!=s['git']: raise ValueError('remote mismatch')
            if git('status','--porcelain',cwd=repo) and (repo/'README.md').exists(): raise ValueError('worktree has changes')
            revision=previous.get(name,{}).get('commit') or git('rev-parse','HEAD',cwd=repo)
            git('checkout','--detach',revision,cwd=repo)
            files={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.iterdir() if x.is_file() and x.name.upper().startswith(('LICENSE','COPYING','NOTICE'))}
            result[name]={'url':s['git'],'commit':git('rev-parse','HEAD',cwd=repo),'license_sha256':files,'license_review':'pending'}
        except (OSError,subprocess.SubprocessError,ValueError) as e:
            failed=True; print(f'{name}: {e}',file=sys.stderr)
        finally: (out/'source-lock.json').write_text(json.dumps(result,indent=2)+'\n')
    if failed: sys.exit(1)
if __name__=='__main__': main()

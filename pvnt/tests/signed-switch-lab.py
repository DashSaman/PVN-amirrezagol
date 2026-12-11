#!/usr/bin/env python3
"""Exercise two distinct trusted local builds with ephemeral staging-only signatures."""
import hashlib,importlib.util,pathlib,re,subprocess,tempfile,sys,platform
p=pathlib.Path(__file__).resolve().parent
def load(n):
 s=importlib.util.spec_from_file_location(n,p/(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
sw=load('release-switch');sign=load('sign-release')
old,new=map(pathlib.Path,sys.argv[1:3])
def declared(source):
 """The version constant of a source tree: the label its binary must print."""
 m=re.search(r'const\s+version\s*=\s*"([^"]+)"',(pathlib.Path(source)/'main.go').read_text())
 assert m,'no version constant in '+str(source)
 return m.group(1)
expected={}  # staging label -> the version its binary must print
arch={'x86_64':'amd64','aarch64':'arm64'}[platform.machine()]
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d);stage=root/'stage';stage.mkdir(mode=0o700);key=root/'test.pem'
 subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',key],check=True);key.chmod(0o600)
 digests={}
 for binary,want,suffix in [(old,declared(sys.argv[3]),'baseline'),(new,declared(p.parent),'candidate')]:
  label=want+'.'+suffix  # a version-shaped label: the signer accepts no other form
  out=root/label;doc=sign.sign(binary,key,out,label,arch);pub=out/'public.pem';fp=doc['public_key_sha256']
  sw.signed.signed_stage(binary,stage,out/'manifest.json',out/'manifest.sig',pub,fp);digests[label]=doc['sha256'];expected[label]=want
 assert len(set(digests.values()))==2
 def op(action,label=None):return sw.operate(stage,action,label,pub,fp)
 def verify(label):
  with (stage/'current').open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digests[label]
  assert subprocess.check_output([stage/'current','version'],text=True,timeout=5).strip()==expected[label]
 a,b=digests;op('begin',a);verify(a);op('commit');op('begin',b);verify(b);op('recover');verify(a)
 op('begin',b);verify(b);op('commit');op('rollback');verify(a);op('commit')
 print('PASS actual distinct builds (baseline %s, candidate %s), ephemeral Ed25519, digest and execution after recover/rollback; staging only'%(expected[a],expected[b]))

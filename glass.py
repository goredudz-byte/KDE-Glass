# SPDX-License-Identifier: LGPL-2.0-only
# Copyright (c) 2026 KDE Glass contributors
"""Private Arch migration kit. Run through install.sh."""
import sys, os, subprocess as sp, shutil, tempfile, re, hashlib, json, time
from pathlib import Path as P
from urllib.parse import unquote
H=P.home()
R=P(__file__).resolve().parent
B=R/'payload'
editions={'modern':'plasma-modern','glassx':'kde-glassx'}
sources=['plasma-dashboard-modern','plasma-glassx-src','plasma-workspace-modern','discover-modern','plasma-lamp-modern','appgrid-modern']
base="""base-devel git cmake ninja extra-cmake-modules python rsync qt6-tools qt6-shadertools qt6-declarative qt6-svg qt6-webview kdoctools plasma-meta plasma5support plasma-wayland-protocols wayland-protocols aurorae oxygen oxygen-icons oxygen-cursors inter-font ttf-liberation konsole zsh dolphin firefox gtk3 xdg-utils discover flatpak imagemagick jq playerctl kdeconnect sddm""".split()
apps="thunderbird neochat kaddressbook korganizer gwenview elisa vlc marknote".split()
extras="marble zanshin rnote akregator libreoffice-fresh".split()
def run(*a,**kw):
 print('+',*a,flush=True)
 sp.run(a,check=True,**kw)
def out(*a):return sp.check_output(a,text=True).strip()
def need(test,msg):
 if not test:raise SystemExit(msg)
def copy(a,b):
 b.parent.mkdir(parents=True,exist_ok=True)
 if a.is_dir():
  patterns=shutil.ignore_patterns('*.before-*','*.backup*','*.bak','__pycache__','.git','*.so','*.so.*','*~','icon-theme.cache')
  def ignore(folder,names):
   skip=set(patterns(folder,names))
   for name in names:
    path=P(folder)/name
    if name in skip or not path.is_symlink():continue
    if not path.exists() and ('icons' in path.parts or 'custom-icons' in path.parts):
     print('Skipping broken icon link',path)
     skip.add(name)
   return skip
  shutil.copytree(a,b,ignore=ignore)
 else:shutil.copy2(a,b)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hashes(d):
 return {str(p.relative_to(d)):digest(p) for p in sorted(d.rglob('*')) if p.is_file()}
def capture():
 need(not B.exists(),'Existing payload preserved. Use a fresh kit directory.')
 with tempfile.TemporaryDirectory(dir=R) as tmp:
  b=P(tmp)/'payload';b.mkdir()
  (b/'home').write_text(str(H))
  for s in sources:
   tree=H/s
   print('Capturing working tree',s,flush=True)
   names=sp.check_output(['git','-C',tree,'ls-files','-z']).split(b'\0')
   for raw in filter(None,names):
    name=os.fsdecode(raw);p=tree/name;q=b/'src'/s/name
    if p.is_symlink():
     need(not P(os.readlink(p)).is_absolute() and p.resolve().is_relative_to(tree.resolve()),'External source link '+str(p))
     q.parent.mkdir(parents=True,exist_ok=True);q.symlink_to(os.readlink(p))
    elif p.is_file():copy(p,q)
   (b/'src'/s/'GLASS_REVISION').write_text(out('git','-C',tree,'rev-parse','HEAD'))
   pending=out('git','-C',tree,'ls-files','--others','--exclude-standard')
   if pending:print('Untracked files omitted. Review with git -C',tree,'status --short')
  for e,n in editions.items():
   c=H/'.config'/n;d=H/'.local/share'/n;dest=b/e
   for f in 'kdeglobals kwinrc plasmarc plasma-org.kde.plasma.desktop-appletsrc'.split():need((c/f).is_file(),'Missing '+str(c/f))
   for f in 'kdeglobals kwinrc plasmarc plasma-org.kde.plasma.desktop-appletsrc plasmashellrc kglobalshortcutsrc konsolerc glassx-bashrc klaunchrc kcminputrc kdeclarative5rc gtk-3.0/settings.ini gtk-4.0/settings.ini plasma-workspace/env kdedefaults'.split():
    if (c/f).exists():copy(c/f,dest/'config'/f)
   for f in 'aurorae/themes plasma/desktoptheme plasma/plasmoids plasma/look-and-feel icons custom-icons kwin/effects kwin/scripts color-schemes firefox-classic/profile/chrome/userChrome.css firefox-classic/profile/user.js'.split():
    if (d/f).exists():copy(d/f,dest/'data'/f)
   for f in [*(d/'konsole').glob('*.profile'),*(d/'konsole').glob('*.colorscheme'),*(d/'applications').glob('*.desktop')]:
    if not f.name.startswith('waydroid.'):copy(f,dest/'data'/f.relative_to(d))
   a=dest/'config/plasma-org.kde.plasma.desktop-appletsrc';txt=a.read_text()
   for url in set(re.findall(r'^Image=(.+)$',txt,re.M)):
    img=P(unquote(url.removeprefix('file://')))
    if img.is_absolute() and img.is_file() and img.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
     rel='wallpapers/Glass-'+digest(img)[:12]+img.suffix
     copy(img,dest/'data'/rel);txt=txt.replace(url,(d/rel).as_uri())
   a.write_text(txt)
   for f in [P('/usr/local/bin/startplasma-'+e),P('/usr/share/wayland-sessions')/(n+'.desktop')]:
    copy(f,dest/'session'/f.name)
   run('bash','-n',dest/'session'/('startplasma-'+e))
  (P(tmp)/'checksums.json').write_text(json.dumps(hashes(b),indent=1))
  b.rename(B);(P(tmp)/'checksums.json').replace(R/'checksums.json')
 print('Private payload ready. Keep the entire directory together. Review all settings before sharing.')
def verify():
 need(B.is_dir() and (R/'checksums.json').exists(),'Run capture on the original laptop first.')
 need(hashes(B)==json.loads((R/'checksums.json').read_text()),'Payload missing or changed.')
 print('Payload checksums match.')
def plan(keys):
 pkgs=base+apps+(extras if 'modern' in keys else [])
 aur=['plasma6-applets-panel-colorizer','plasma6-applets-appgrid']+(['kwin-effects-glass-git'] if 'modern' in keys else [])
 print('Arch packages',' '.join(pkgs),'\nForeign packages',' '.join(aur))
 return pkgs,aur
def packages(keys):
 pkgs,aur=plan(keys)
 run('sudo','pacman','-Syu','--needed',*pkgs)
 for pkg in aur:
  if sp.run(['pacman','-Q',pkg]).returncode==0:continue
  path=H/'.cache/kde-glass'/str(time.time_ns())/pkg
  run('git','clone','https://aur.archlinux.org/'+pkg+'.git',path)
  print((path/'PKGBUILD').read_text())
  need(input(f'Review files at {path}. Type build to run makepkg: ')=='build','Cancelled')
  run('makepkg','-si',cwd=path)
def rewrite(tree):
 old=(B/'home').read_text()
 for f in tree.rglob('*'):
  if f.is_symlink() or not f.is_file() or f.stat().st_size>4000000:continue
  try:s=f.read_text()
  except UnicodeError:continue
  t=s.replace(old,str(H)).replace(str(H)+'/discover-modern/build-modern/bin/plasma-discover',str(H/'.local/lib/kde-glass/bin/plasma-discover'))
  if t!=s:f.write_text(t)
def build(keys,work):
 jobs=str(int(os.getenv('JOBS','3')))
 def compile_source(s,targets=()):
  path=work/s
  run('cmake','-S',B/'src'/s,'-B',path,'-G','Ninja','-DCMAKE_INSTALL_PREFIX=/usr','-DCMAKE_BUILD_TYPE=Release')
  if targets:
   outputs=out('ninja','-C',path,'-t','targets','all').splitlines()
   targets=[next((l.split(':')[0] for l in outputs if l.split(':')[0].endswith('/'+name)),name) for name in targets]
  run('cmake','--build',path,'-j',jobs,*(['--target',*targets] if targets else []))
  return path
 def take(path,name,target):
  files=list(path.rglob(name))
  need(len(files)==1,'Expected one '+name+' in '+str(path))
  copy(files[0],target)
 task='org.kde.plasma.taskmanager.so';kick='org.kde.plasma.kicker.so'
 main=compile_source(sources[0],[kick]+([task] if 'modern' in keys else []))
 classic=compile_source(sources[1],[task]) if 'glassx' in keys else None
 workspace=compile_source(sources[2],['libkickerplugin.so'])
 discover=compile_source(sources[3],['plasma-discover'])
 take(discover,'plasma-discover',work/'lib/bin/plasma-discover')
 lamp=compile_source(sources[4]);grid=compile_source(sources[5])
 for e in keys:
  dst=work/e
  copy(B/e,dst);rewrite(dst)
  qt=dst/'data/qt6';plugins=qt/'plugins';applets=plugins/'plasma/applets'
  take(main,kick,applets/kick)
  take(main if e=='modern' else classic,task,applets/task)
  qml=qt/'qml/org/kde/plasma/private/kicker'
  take(workspace,'libkickerplugin.so',qml/'libkickerplugin.so')
  for f in (workspace/'bin/org/kde/plasma/private/kicker').glob('qmldir'):copy(f,qml/f.name)
  for f in ('dev.xarbit.appgrid.so','dev.xarbit.appgrid.panel.so'):take(grid,f,applets/f)
  name='kwin4_effect_yetanothermagiclamp.so'
  take(lamp,'*'+name,plugins/'kwin/effects/plugins'/name)
  name='kwin_yetanothermagiclamp_config.so'
  take(lamp,name,plugins/'kwin/effects/configs'/name)
  for f in qt.rglob('*.so'):
   need('not found' not in out('ldd',f),'Unresolved dependency '+str(f))
state=H/'.local/state/kde-glass-kit'
def paths(e):
 n=editions[e]
 return [H/'.config'/n,H/'.local/share'/n,P('/usr/local/bin/startplasma-'+e),P('/usr/share/wayland-sessions')/(n+'.desktop')]
def install(keys):
 verify()
 lib=H/'.local/lib/kde-glass'
 for e in keys:
  for p in paths(e)+[state/e]:
   need(not os.path.lexists(p),'Preserving existing path '+str(p))
 need(not lib.exists(),'Shared installation already exists. Install both together on a clean target.')
 packages(keys)
 state.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=state) as t:
  work=P(t);build(keys,work)
  for e in keys:
   for p in paths(e)[2:]:
    print((work/e/'session'/p.name).read_text())
  need(input('Review the system session files above. Type install to deploy: ')=='install','Stopped before deployment')
  installed=[]
  try:
   shutil.copytree(work/'lib',lib);installed.append(lib)
   for e in keys:
    records={}
    for i,p in enumerate(paths(e)):
     need(not os.path.lexists(p),'Path in use '+str(p))
     if i<2:
      shutil.copytree(work/e/('config','data')[i],p);p.chmod(0o700)
     else:
      f=work/e/'session'/p.name
      run('sudo','install','-D','-m','755' if i==2 else '644',f,p)
      records[str(p)]=digest(f)
     installed.append(p)
    (state/e).write_text(json.dumps(records));installed.append(state/e)
  except BaseException:
   for p in reversed(installed):
    if p.is_relative_to(H):
     if p.is_dir():shutil.rmtree(p)
     else:p.unlink()
    else:run('sudo','rm','--',p)
   raise
 print('Choose the installed session at your Wayland login screen.')
def uninstall(keys):
 removed=False
 for e in keys:
  if not (state/e).exists():continue
  need(os.getenv('XDG_CONFIG_HOME')!=str(paths(e)[0]),'Log into stock Plasma before uninstalling.')
  rec=json.loads((state/e).read_text())
  for p in paths(e)[2:]:
   if p.exists():need(digest(p)==rec[str(p)],'Changed system file preserved '+str(p))
  saved=state/(e+'-'+str(time.time_ns()));saved.mkdir()
  for p in reversed(paths(e)[2:]):
   if p.exists():run('sudo','rm','--',p)
  for p,k in zip(paths(e),['config','data']):
   if p.exists():shutil.move(str(p),saved/k)
  (state/e).rename(saved/'receipt')
  removed=True
  print('Settings archived under',saved)
 if removed and not any((state/e).exists() for e in editions) and (H/'.local/lib/kde-glass').exists() and state.exists():
  if any(state.glob('*-*/receipt')):shutil.move(str(H/'.local/lib/kde-glass'),state/('lib-'+str(time.time_ns())))
if __name__=='__main__':
 os.umask(0o077)
 action=sys.argv[1] if len(sys.argv)>1 else 'plan'
 edition=sys.argv[2] if len(sys.argv)>2 else 'both'
 need(edition in [*editions,'both'],'Choose modern, glassx or both')
 keys=list(editions) if edition=='both' else [edition]
 if action=='plan':plan(keys)
 elif action=='verify':verify()
 else:
  need(os.getuid()!=0 and P('/etc/arch-release').exists(),'Run as a regular user on Arch Linux.')
  if action=='capture':capture()
  elif action=='install':
   os.umask(0o022);state.mkdir(mode=0o700,parents=True,exist_ok=True);install(keys)
  elif action=='uninstall':uninstall(keys)
  else:sys.exit('Usage: bash install.sh plan|capture|verify|install|uninstall [both|modern|glassx]')

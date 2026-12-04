#!/usr/bin/env python3
# GitHub/Nexus build helper for FHD_Artifacts: never launches the game.
from pathlib import Path
from zipfile import ZipFile
import argparse,hashlib,json,shutil,subprocess,sys,tempfile

BASE = Path(__file__).resolve().parent
ITEM_PREFIX = 'Mods/FHD_MODS/FHD_Artifacts/DATA/Items/'
GAI_PATH = 'Mods/FHD_MODS/FHD_Artifacts/DATA/Effect/FHDTimeStone.gai'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def modkit(*args):
    cmd=[sys.executable,'-m','srhd_modkit',*map(str,args)]
    try:
        subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise RuntimeError('Для измененных PNG требуется установленный SRHD XenoModKit 0.10.4+: python -m pip install srhd-modkit') from exc

def main():
    ap=argparse.ArgumentParser(description='Create byte-identical INSTALL from source; overlay edited source when present')
    ap.add_argument('--output',default='DIST/FHD_Artifacts_0.8.24.2_TEST_SMART_MAGNET_CARGO_LIMIT_INSTALL.zip')
    ap.add_argument('--verify',action='store_true',help='Compare untouched source entries to original hashes')
    args=ap.parse_args()
    dest=Path(args.output)
    if not dest.is_absolute():dest=BASE/dest
    dest.parent.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((BASE/'SOURCE_HASHES.json').read_text(encoding='utf-8'))
    overlay={}
    item_changed=[]
    frame_changed=[]
    for rel,hashvalue in sorted(manifest.items()):
        src=BASE/rel
        if not src.is_file():raise FileNotFoundError(f'Missing source: {rel}')
        if sha(src)==hashvalue:continue
        if rel.startswith('SOURCE/EDITABLE_TEXT/'):
            overlay[rel.removeprefix('SOURCE/EDITABLE_TEXT/')]=src.read_bytes()
        elif rel.startswith('SOURCE/EDITABLE_BINARY/'):
            overlay[rel.removeprefix('SOURCE/EDITABLE_BINARY/')]=src.read_bytes()
        elif rel.startswith('SOURCE/ITEM_PNG/'):
            item_changed.append(src)
        elif rel.startswith('SOURCE/FRAME_PNG/'):
            frame_changed.append(src)
        else:raise RuntimeError(f'Unknown source path: {rel}')

    if item_changed or frame_changed:
        with tempfile.TemporaryDirectory() as td:
            td=Path(td)
            for item in item_changed:
                out=td/('gi_'+item.stem)
                out.mkdir()
                modkit('convert','png-gi',item,'--output',out)
                gifile=out/(item.stem+'.gi')
                if not gifile.exists():raise FileNotFoundError(gifile)
                overlay[ITEM_PREFIX+item.stem+'.gi']=gifile.read_bytes()
            if frame_changed:
                gai=td/'original.gai'
                with ZipFile(BASE/'BASE_INSTALL.zip') as z:
                    gai.write_bytes(z.read(GAI_PATH))
                frames=td/'frames';frames.mkdir()
                modkit('resource','extract',gai,frames)
                for frame in frame_changed:
                    out=td/('gi_'+frame.stem);out.mkdir()
                    modkit('convert','png-gi',frame,'--output',out)
                    gi=out/(frame.stem+'.gi')
                    if not gi.exists():raise FileNotFoundError(gi)
                    shutil.copy2(gi, frames/gi.name)
                gai_output=td/'new.gai'
                modkit('resource','build-gai',frames,'--template',gai,'--output',gai_output)
                overlay[GAI_PATH]=gai_output.read_bytes()

    if dest.resolve()==(BASE/'BASE_INSTALL.zip').resolve():
        raise ValueError('Do not overwrite BASE_INSTALL.zip')
    if not overlay:
        shutil.copyfile(BASE/'BASE_INSTALL.zip',dest)
    else:
        with ZipFile(BASE/'BASE_INSTALL.zip','r') as source, ZipFile(dest,'w') as target:
            known=set(source.namelist())
            unknown=set(overlay)-known
            if unknown:raise RuntimeError(f'Changed files not in original archive: {sorted(unknown)}')
            for info in source.infolist():
                if info.is_dir():target.writestr(info,b'');continue
                target.writestr(info, overlay.get(info.filename,source.read(info.filename)))

    with ZipFile(BASE/'BASE_INSTALL.zip') as source, ZipFile(dest) as target:
        expected=source.namelist()
        if target.namelist()!=expected:raise RuntimeError('File list/order mismatch')
        files=0
        for name in expected:
            if name in overlay or name.endswith('/'):continue
            if target.read(name)!=source.read(name):raise RuntimeError(f'Unchanged file mismatch: {name}')
            files+=1
    actual_sha=sha(dest)
    print('Ready:',dest)
    print('Files:',len(expected),'Changed:',len(overlay),'Verified unchanged:',files)
    print('SHA256:',actual_sha)
    if args.verify:
        with ZipFile(dest) as z:
            expected_sha={}
            for line in (BASE/'FILES_SHA256.txt').read_text('utf-8').splitlines():
                h,n=line.split('  ',1);expected_sha[n]=h
            mismatched=[n for n,h in expected_sha.items() if n not in overlay and hashlib.sha256(z.read(n)).hexdigest()!=h]
            if mismatched:raise RuntimeError('SHA256 mismatches: '+', '.join(mismatched))
            print('Verified original SHA256 entries:',len(expected_sha)-len(overlay))

if __name__=='__main__':main()

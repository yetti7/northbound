"""Build pinned Node/Skia/fonts without npm install scripts or system font packages."""
import argparse,base64,hashlib,io,json,os,platform,shutil,struct,tarfile,urllib.request
from pathlib import Path


def fetch(entry):
    request=urllib.request.Request(entry['url'],headers={'User-Agent':'Northbound-runtime-build'})
    data=urllib.request.urlopen(request,timeout=90).read(200*1024*1024+1)
    if len(data)>200*1024*1024:raise ValueError('dependency exceeds size limit')
    if 'sha256' in entry:
        if hashlib.sha256(data).hexdigest()!=entry['sha256']:raise ValueError('dependency checksum mismatch')
    elif 'sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()!=entry['integrity']:raise ValueError('dependency integrity mismatch')
    return data


def ar_data(data):
    if data[:8]!=b'!<arch>\n':raise ValueError('invalid font archive')
    at=8
    while at<len(data):
        header=data[at:at+60];size=int(header[48:58]);name=header[:16].decode().strip().rstrip('/')
        payload=data[at+60:at+60+size];at+=60+size+(size%2)
        if name.startswith('data.tar'):return payload
    raise ValueError('missing font archive data')


def copyright_names(data):
    # Preserve human-readable upstream font copyright notices without modifying fonts.
    try:
        count=struct.unpack_from('>H',data,4)[0]
        for i in range(count):
            tag,_,offset,length=struct.unpack_from('>4sIII',data,12+16*i)
            if tag!=b'name':continue
            _,n,strings=struct.unpack_from('>HHH',data,offset);values=[]
            for j in range(n):
                platform_id,_,_,name_id,size,start=struct.unpack_from('>HHHHHH',data,offset+6+12*j)
                if name_id!=0:continue
                value=data[offset+strings+start:offset+strings+start+size].decode('utf-16-be' if platform_id in (0,3) else 'latin-1',errors='replace')
                if value not in values:values.append(value)
            return values
    except (ValueError,struct.error):pass
    return []


def build(destination,arch,manifest_path=Path(__file__).with_name('manifest.json')):
    arch={'amd64':'x64','x86_64':'x64','aarch64':'arm64'}.get(arch,arch)
    manifest_path=Path(manifest_path);manifest=json.loads(manifest_path.read_text());destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=True);fonts=destination/'fonts';fonts.mkdir(exist_ok=True)
    licenses=destination/'licenses';licenses.mkdir(exist_ok=True)
    node=manifest['nodes'][arch]
    with tarfile.open(fileobj=io.BytesIO(fetch(node)),mode='r:xz') as archive:
        for file,target in [(node['prefix']+'/bin/node',destination/'node'),(node['prefix']+'/LICENSE',licenses/'Node-LICENSE.txt')]:
            target.write_bytes(archive.extractfile(file).read())
    for name in ('@napi-rs/canvas','@napi-rs/canvas-linux-'+arch+'-gnu'):
        target=destination/'node_modules'/name;target.mkdir(parents=True,exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(fetch(manifest['packages'][name])),mode='r:gz') as archive:
            for item in archive.getmembers():
                parts=Path(item.name).parts
                if not parts or parts[0]!='package' or '..' in parts or item.issym() or item.islnk():raise ValueError('unsafe dependency archive')
                if not item.isfile():continue
                file=target/Path(*parts[1:]);file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(archive.extractfile(item).read())
    notices=['Northbound Reader Rumble runtime: unmodified upstream font files, SIL OFL 1.1. See licenses/ for full notices.']
    for name,entry in manifest['fonts'].items():
        data=fetch(entry)
        if 'filenames' in entry:
            with tarfile.open(fileobj=io.BytesIO(ar_data(data)),mode='r:*') as archive:
                for file in entry['filenames']:
                    item=next(m for m in archive.getmembers() if m.name.endswith('/'+file))
                    (fonts/file).write_bytes(archive.extractfile(item).read())
        else:(fonts/entry['filename']).write_bytes(data)
        notice=manifest_path.parent/'licenses'/entry['license_filename'];text=notice.read_bytes()
        if hashlib.sha256(text).hexdigest()!=entry['license_sha256']:raise ValueError('font license checksum mismatch')
        (licenses/notice.name).write_bytes(text)
        for file,digest in entry['files'].items():
            data=(fonts/file).read_bytes()
            if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('font file checksum mismatch')
            notices.append(file+': '+name+'; SIL OFL 1.1; '+entry['url'])
            notices.extend(copyright_names(data))
    (destination/'THIRD_PARTY_NOTICES.txt').write_text('\n'.join(notices)+'\n')
    shutil.copyfile(manifest_path,destination/'manifest.json')
    inventory={str(p.relative_to(destination)):hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.rglob('*') if p.is_file()}
    (destination/'runtime-files.json').write_text(json.dumps(inventory,sort_keys=True,indent=2))
    for p in destination.rglob('*'):
        if p.is_file():p.chmod(0o555 if p.name=='node' and p.parent==destination else 0o444)
        elif p.is_dir():p.chmod(0o755)
    print(json.dumps({'architecture':arch,'files':len(inventory),'runtime_bytes':sum(p.stat().st_size for p in destination.rglob('*') if p.is_file())}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--arch',default=platform.machine());parser.add_argument('destination');args=parser.parse_args();build(args.destination,args.arch)

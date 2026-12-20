# Runs on GitHub only. For each req/<id>.json ({"pub": PEM, "ctm": [paths], "callrail": [paths]}),
# does READ-ONLY GET calls with the sealed CTM / CallRail keys and returns the
# results encrypted for the requester (resp/<id>.json). Keys never leave GitHub.
import json, os, glob, base64, subprocess, tempfile, urllib.request, urllib.error
def get(url, headers):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)
        return {'status': r.status, 'body': json.load(r)}
    except urllib.error.HTTPError as e:
        return {'status': e.code, 'body': e.read().decode()[:2000]}
    except Exception as e:
        return {'status': 0, 'body': str(e)[:500]}
def seal(data, pubpem):
    d = tempfile.mkdtemp(); pub = d + '/k.pub'; open(pub, 'w').write(pubpem)
    aes = os.urandom(32).hex(); pf = d + '/p'; open(pf, 'w').write(aes)
    ct = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-salt', '-a', '-A', '-pass', 'file:' + pf], input=data.encode(), capture_output=True, check=True).stdout.decode()
    ek = subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', pub, '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'], input=aes.encode(), capture_output=True, check=True).stdout
    os.remove(pf); return {'key': base64.b64encode(ek).decode(), 'data': ct}
os.makedirs('resp', exist_ok=True)
ck, cs, cr = os.environ.get('CTM_ACCESS_KEY'), os.environ.get('CTM_SECRET_KEY'), os.environ.get('CALLRAIL_API_KEY')
for p in glob.glob('req/*.json'):
    rid = os.path.basename(p)[:-5]; out = 'resp/' + rid + '.json'
    if os.path.exists(out): continue
    r = json.load(open(p)); res = {'ctm': {}, 'callrail': {}}
    for path in r.get('ctm', []):
        if not ck: res['ctm'][path] = {'status': 0, 'body': 'CTM keys not set'}; continue
        auth = 'Basic ' + base64.b64encode(f'{ck}:{cs}'.encode()).decode()
        res['ctm'][path] = get('https://api.calltrackingmetrics.com/api/v1/' + path.lstrip('/'), {'Authorization': auth})
    for path in r.get('callrail', []):
        if not cr: res['callrail'][path] = {'status': 0, 'body': 'CallRail key not set'}; continue
        res['callrail'][path] = get('https://api.callrail.com/v3/' + path.lstrip('/'), {'Authorization': f'Token token="{cr}"'})
    json.dump(seal(json.dumps(res), r['pub']), open(out, 'w')); print('results ready for', rid)

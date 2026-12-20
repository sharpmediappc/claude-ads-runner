# Runs on GitHub only. For each req/<id>.json ({"pub": PEM, "ctm": [paths], "callrail": [paths]}),
# does GET calls (and approved changes) with the sealed CTM / CallRail keys and returns the
# results encrypted for the requester (resp/<id>.json). Keys never leave GitHub.
import json, os, glob, base64, subprocess, tempfile, urllib.request, urllib.error
def get(url, headers, method='GET', body=None):
    try:
        h = dict(headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode(); h['Content-Type'] = 'application/json'
        r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=60)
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
    # Changes: only when the request says who approved it (Adir). Logged in the action log.
    for w in r.get('writes', []):
        k = '%s %s %s' % (w['system'], w['method'], w['path'])
        if not w.get('approved_by'): res.setdefault('writes', {})[k] = {'status': 0, 'body': 'refused: no approved_by'}; continue
        print('WRITE', k, 'approved_by', w['approved_by'])
        if w['system'] == 'ctm' and ck:
            auth = 'Basic ' + base64.b64encode(f'{ck}:{cs}'.encode()).decode()
            res.setdefault('writes', {})[k] = get('https://api.calltrackingmetrics.com/api/v1/' + w['path'].lstrip('/'), {'Authorization': auth}, w['method'], w.get('body'))
        elif w['system'] == 'callrail' and cr:
            res.setdefault('writes', {})[k] = get('https://api.callrail.com/v3/' + w['path'].lstrip('/'), {'Authorization': f'Token token="{cr}"'}, w['method'], w.get('body'))
    json.dump(seal(json.dumps(res), r['pub']), open(out, 'w')); print('results ready for', rid)

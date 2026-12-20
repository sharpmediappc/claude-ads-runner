# Runs in Claude's cloud workspace. Gets a 1-hour Google Ads pass from the
# GitHub job without ever seeing the key: sends a one-time public key, waits
# for the encrypted pass, decrypts it with the matching private key (kept in
# memory/tmp only), and caches it in /tmp until it expires.
import os, sys, json, time, base64, subprocess, tempfile, uuid
REPO = os.environ.get('RUNNER_DIR', '/home/claude/claude-ads-runner')
CACHE = '/tmp/.gads_pass.json'
def git(*a, check=True):
    return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True, check=check)
def get_pass(timeout=240):
    if os.path.exists(CACHE):
        c = json.load(open(CACHE))
        if c['expires'] - time.time() > 300: return c['token']
    rid = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    d = tempfile.mkdtemp(); priv, pub = d + '/k', d + '/k.pub'
    subprocess.run(['openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', priv], check=True, capture_output=True)
    subprocess.run(['openssl', 'pkey', '-in', priv, '-pubout', '-out', pub], check=True, capture_output=True)
    git('fetch', '-q', '--depth=1', 'origin', '+requests:refs/remotes/origin/requests'); git('checkout', '-q', '-B', 'requests', 'origin/requests')
    os.makedirs(REPO + '/req', exist_ok=True)
    open(REPO + f'/req/{rid}.pub', 'w').write(open(pub).read())
    git('add', f'req/{rid}.pub'); git('-c', 'user.name=claude', '-c', 'user.email=claude@users.noreply.github.com', 'commit', '-qm', f'request {rid}')
    for i in range(5):
        if git('-c', 'push.negotiate=true', 'push', '-q', 'origin', 'HEAD:requests', check=False).returncode == 0: break
        git('pull', '-q', '--rebase', 'origin', 'requests', check=False); time.sleep(2)
    t0 = time.time(); f = REPO + f'/resp/{rid}.json'
    while time.time() - t0 < timeout:
        time.sleep(8)
        git('fetch', '-q', '--depth=1', 'origin', '+requests:refs/remotes/origin/requests', check=False)
        r = git('show', f'origin/requests:resp/{rid}.json', check=False)
        if r.returncode == 0:
            j = json.loads(r.stdout)
            aes = subprocess.run(['openssl', 'pkeyutl', '-decrypt', '-inkey', priv, '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'], input=base64.b64decode(j['key']), capture_output=True, check=True).stdout.decode()
            pf = d + '/p'; open(pf, 'w').write(aes)
            tok = subprocess.run(['openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-a', '-A', '-pass', 'file:' + pf], input=j['data'].encode(), capture_output=True, check=True).stdout.decode()
            for x in (priv, pub, pf): os.remove(x)
            fd = os.open(CACHE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.write(fd, json.dumps({'token': tok, 'expires': j['expires']}).encode()); os.close(fd)
            return tok
    raise SystemExit('no pass from GitHub after %ds' % timeout)
if __name__ == '__main__':
    t0 = time.time(); get_pass(); print('pass ok in %.0fs' % (time.time() - t0))

def lookup(ctm=(), callrail=(), writes=(), timeout=240):
    """Read-only CTM / CallRail GETs done on GitHub with the sealed keys. Returns {'ctm': {path: {status, body}}, 'callrail': {...}}."""
    rid = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    d = tempfile.mkdtemp(); priv, pub = d + '/k', d + '/k.pub'
    subprocess.run(['openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', priv], check=True, capture_output=True)
    subprocess.run(['openssl', 'pkey', '-in', priv, '-pubout', '-out', pub], check=True, capture_output=True)
    git('fetch', '-q', '--depth=1', 'origin', '+requests:refs/remotes/origin/requests'); git('checkout', '-q', '-B', 'requests', 'origin/requests')
    os.makedirs(REPO + '/req', exist_ok=True)
    json.dump({'pub': open(pub).read(), 'ctm': list(ctm), 'callrail': list(callrail), 'writes': list(writes)}, open(REPO + f'/req/{rid}.json', 'w'))
    git('add', f'req/{rid}.json'); git('-c', 'user.name=claude', '-c', 'user.email=claude@users.noreply.github.com', 'commit', '-qm', f'lookup {rid}')
    for i in range(5):
        if git('-c', 'push.negotiate=true', 'push', '-q', 'origin', 'HEAD:requests', check=False).returncode == 0: break
        git('pull', '-q', '--rebase', 'origin', 'requests', check=False); time.sleep(2)
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(8)
        git('fetch', '-q', '--depth=1', 'origin', '+requests:refs/remotes/origin/requests', check=False)
        r = git('show', f'origin/requests:resp/{rid}.json', check=False)
        if r.returncode == 0:
            j = json.loads(r.stdout)
            aes = subprocess.run(['openssl', 'pkeyutl', '-decrypt', '-inkey', priv, '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'], input=base64.b64decode(j['key']), capture_output=True, check=True).stdout.decode()
            pf = d + '/p'; open(pf, 'w').write(aes)
            out = subprocess.run(['openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-a', '-A', '-pass', 'file:' + pf], input=j['data'].encode(), capture_output=True, check=True).stdout.decode()
            for x in (priv, pub, pf): os.remove(x)
            return json.loads(out)
    raise SystemExit('no lookup result from GitHub after %ds' % timeout)

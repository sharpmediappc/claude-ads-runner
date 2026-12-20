# Runs on GitHub only. Reads the sealed key from the GADS_KEY_JSON secret,
# makes a 1-hour Google Ads access token, and returns it encrypted with the
# requester's one-time public key (req/<id>.pub -> resp/<id>.json).
import json, os, time, base64, glob, subprocess, tempfile, urllib.request, urllib.parse
b = lambda x: base64.urlsafe_b64encode(x).rstrip(b'=')
def token():
    d = json.loads(os.environ['GADS_KEY_JSON']); n = int(time.time())
    m = b(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + b'.' + b(json.dumps({"iss": d['client_email'], "scope": "https://www.googleapis.com/auth/adwords", "aud": "https://oauth2.googleapis.com/token", "iat": n, "exp": n + 3600}).encode())
    with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write(d['private_key']); kp = f.name
    try:
        sig = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', kp], input=m, capture_output=True, check=True).stdout
    finally:
        os.remove(kp)
    q = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": (m + b'.' + b(sig)).decode()}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', q), timeout=30))
    return r['access_token'], n + int(r.get('expires_in', 3600))
os.makedirs('resp', exist_ok=True)
todo = [p for p in glob.glob('req/*.pub') if not os.path.exists('resp/' + os.path.basename(p)[:-4] + '.json')]
if not todo: raise SystemExit(0)
tok, exp = token()
for p in todo:
    rid = os.path.basename(p)[:-4]
    aes = os.urandom(32).hex()
    with tempfile.NamedTemporaryFile('w', delete=False) as f: f.write(aes); pf = f.name
    try:
        ct = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-salt', '-a', '-A', '-pass', 'file:' + pf], input=tok.encode(), capture_output=True, check=True).stdout.decode()
        ek = subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', p, '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'], input=aes.encode(), capture_output=True, check=True).stdout
    finally:
        os.remove(pf)
    json.dump({'key': base64.b64encode(ek).decode(), 'data': ct, 'expires': exp}, open('resp/' + rid + '.json', 'w'))
    print('pass ready for', rid)

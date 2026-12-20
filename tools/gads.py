# Same helpers as the Mac toolkit, but the token comes from the GitHub pass.
import json, urllib.request, urllib.error, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cloudpass import get_pass
def token(): return get_pass()
def call(v, path, tok, body=None, login='3816259576'):
    h = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'}
    if login: h['login-customer-id'] = login
    try:
        r = urllib.request.urlopen(urllib.request.Request(f'https://googleads.googleapis.com/{v}/{path}', json.dumps(body).encode() if body is not None else None, h), timeout=90); return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:900]
def q(tok, cid, sql, login='3816259576'):
    out = []; p = None
    while True:
        b = {'query': sql}
        if p: b['pageToken'] = p
        s, r = call('v25', f'customers/{cid}/googleAds:search', tok, b, login)
        if s != 200: return ('ERR', s, r)
        out += r.get('results', []); p = r.get('nextPageToken')
        if not p: return out

import json
import sys
import urllib.error
import urllib.parse
import urllib.request

# Usage: python tryit.py GET search q=Dune
#        python tryit.py POST login name=sam password=pass123
# (No leading slash on the path: Git Bash on Windows would rewrite it.)
method, path, *pairs = sys.argv[1:]
fields = dict(pair.split("=", 1) for pair in pairs)

url = "http://127.0.0.1:8000/" + path.lstrip("/")
data = None
if method.upper() == "GET":
    if fields:
        url = url + "?" + urllib.parse.urlencode(fields)
else:
    data = json.dumps(fields).encode()

request = urllib.request.Request(
    url, data=data, method=method.upper(), headers={"Content-Type": "application/json"}
)
try:
    with urllib.request.urlopen(request) as response:
        status, body = response.status, response.read().decode()
except urllib.error.HTTPError as error:
    status, body = error.code, error.read().decode()

print(status, body)

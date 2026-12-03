"""Inline template, logo and exemplars into index.html."""
import json, base64, sys
src = open('index.src.html').read()
import os
ex = json.load(open('exemplars.json')) if len(sys.argv) < 3 or sys.argv[2] != '--public' else []
exj = json.dumps(ex, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
src = src.replace('"/*__TEMPLATE_B64__*/"', json.dumps(open('template.b64').read().strip()))
src = src.replace('"/*__LOGO_B64__*/"', json.dumps(base64.b64encode(open('logo.png', 'rb').read()).decode()))
src = src.replace('/*__EXEMPLARS__*/null', exj)
open(sys.argv[1] if len(sys.argv) > 1 else 'index.html', 'w').write(src)
print(len(src))

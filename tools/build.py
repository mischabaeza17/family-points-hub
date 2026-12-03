"""Build the GitHub Pages copy: move inline scripts to app.js and add a strict Content-Security-Policy.
Usage: python3 build.py <source index.html> <out dir>"""
import re,sys,os
src,out=sys.argv[1],sys.argv[2]
s=open(src).read()
ver=re.search(r"const APP_VERSION='([^']+)'",s).group(1)
blocks=re.findall(r"<script>([\s\S]*?)</script>",s)
assert len(blocks)>=1
js="\n;\n".join(blocks)
# remove all inline scripts, put one external script where the last one was
parts=re.split(r"<script>[\s\S]*?</script>",s)
html="".join(parts[:-1])+'<script src="app.js?v=%s"></script>'%ver+parts[-1]
csp=("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; worker-src 'self' blob: https://cdn.jsdelivr.net; "
     "connect-src 'self' https://cdn.jsdelivr.net https://tessdata.projectnaptha.com https://*.workers.dev; img-src 'self' data: blob:; "
     "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
     "object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'")
html=html.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="%s">\n<meta name="referrer" content="no-referrer">'%csp,1)
assert '<script>' not in html and ' onclick=' not in html
os.makedirs(out,exist_ok=True)
open(os.path.join(out,'index.html'),'w').write(html)
open(os.path.join(out,'app.js'),'w').write(js)
print('built',ver,len(html),len(js))

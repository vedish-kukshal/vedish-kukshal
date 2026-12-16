"""Writes docs/preview.html: README.md laid out the way GitHub shows a profile README (an 830px column inside a bordered
box, paragraphs with a 16px gap, images inline). ?theme=light or ?theme=dark forces a scheme, otherwise it follows the
system. Screenshots: see the command in the docstring of main()."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Profile README preview</title>
<style>
:root{--bg:#fff;--fg:#1f2328;--border:#d0d7de;--muted:#59636e}
html.dark{--bg:#0d1117;--fg:#e6edf3;--border:#3d444d;--muted:#9198a1}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.wrap{width:880px;margin:24px auto}
.box{border:1px solid var(--border);border-radius:6px;padding:24px}
.head{font-size:12px;color:var(--muted);margin:0 0 16px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.markdown-body p{margin:0 0 16px}
.markdown-body img{max-width:100%;box-sizing:content-box;background-color:var(--bg);border-style:none}
.markdown-body a{color:#0969da}
</style>
<script>
(function(){var t=new URLSearchParams(location.search).get('theme');
 if(!t){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}
 document.documentElement.className=t;
 addEventListener('DOMContentLoaded',function(){
  document.querySelectorAll('picture').forEach(function(p){var s=p.querySelector('source'),i=p.querySelector('img');
   if(t==='dark'&&s){i.src=s.getAttribute('srcset')} if(s){s.remove()}});});})();
</script></head><body><div class="wrap"><div class="box"><p class="head">vedish-kukshal / README.md</p>
<article class="markdown-body">BODY</article></div></div></body></html>
"""


def main():
    """chrome --headless=new --hide-scrollbars --window-size=930,H --screenshot=docs/preview-light.png "file:///.../docs/preview.html?theme=light" """
    md = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    md = md.replace('src="assets/', 'src="../assets/').replace('srcset="assets/', 'srcset="../assets/')
    blocks = [b.strip() for b in re.split(r'\n\s*\n', md) if b.strip()]
    out = []
    for b in blocks:
        if b.startswith('<div') or b.startswith('</div'):
            out.append(b)
        else:
            out.append('<p>' + b + '</p>')
    html = PAGE.replace('BODY', '\n'.join(out))
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    with open(os.path.join(ROOT, 'docs', 'preview.html'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(html)


if __name__ == '__main__':
    main()

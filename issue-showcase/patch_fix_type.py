import re
p = r'C:\Users\YourName\Documents\3rd_paper\issue-showcase\extract_issues.py'
t = open(p, encoding='utf-8-sig').read()
new, n = re.subn(r"(n=4, kind='skew',.*?fix=)'needs-naming'",
                 r"\1'needs-decision'", t, flags=re.S)
open(p, 'w', encoding='utf-8').write(new)
print('patched, replacements:', n)
print('needs-decision present:', 'needs-decision' in new)
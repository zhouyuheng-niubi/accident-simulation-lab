import re

with open('static/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

# Find templates with unescaped newline in single quotes inside {{ }}
for match in re.finditer(r'\{\{([^}]*)\}\}', text, re.DOTALL):
    content = match.group(1)
    for sq_match in re.finditer(r"'([^']*\n[^']*)'", content):
        print("FOUND newline in single quotes in {{ }}:", repr(sq_match.group(0)))

for match in re.finditer(r':\w+="([^"]*)"', text, re.DOTALL):
    content = match.group(1)
    for sq_match in re.finditer(r"'([^']*\n[^']*)'", content):
        print("FOUND newline in single quotes in attribute:", repr(sq_match.group(0)))

for match in re.finditer(r'@\w+="([^"]*)"', text, re.DOTALL):
    content = match.group(1)
    for sq_match in re.finditer(r"'([^']*\n[^']*)'", content):
        print("FOUND newline in single quotes in attribute:", repr(sq_match.group(0)))
        
print("Finished checking.")

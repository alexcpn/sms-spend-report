import re, sys, csv, datetime
raw, out = sys.argv[1], sys.argv[2]
txt = open(raw, encoding='utf-8', errors='replace').read()
rows = re.split(r'(?m)^Row: \d+ ', txt)[1:]
pat = re.compile(r'_id=(\d+), address=(.*?), date=(\d+), body=(.*)', re.S)
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id','sender','datetime','body'])
    n=0
    for r in rows:
        m = pat.match(r)
        if not m: continue
        dt = datetime.datetime.fromtimestamp(int(m[3])/1000).isoformat(sep=' ', timespec='seconds')
        w.writerow([m[1], m[2], dt, m[4].rstrip('\n')]); n+=1
print(n, 'rows')

"""Build a self-contained HTML spend report.
Usage: build_report.py txns_cat.csv inbox.csv config.json out.html
Period is config start..end (YYYY-MM, end exclusive)."""
import csv, json, sys, collections, re, os
src, inbox, cfgp, out = sys.argv[1:5]
cfg = json.load(open(cfgp)); start, end = cfg['start'], cfg['end']
tx = [t for t in csv.DictReader(open(src)) if start <= t['datetime'][:7] < end]
spend = [t for t in tx if t['kind'] == 'spend']
move = [t for t in tx if t['kind'] == 'movement']
months = sorted({t['datetime'][:7] for t in tx})
def f(t): return float(t['amount_inr'])
NONLIVING = {'Transfers to individuals'}
data = dict(
  months=months,
  monthly={m: round(sum(f(t) for t in spend if t['datetime'][:7] == m)) for m in months},
  monthly_living={m: round(sum(f(t) for t in spend if t['datetime'][:7] == m and t['category'] not in NONLIVING)) for m in months},
  cats=sorted(([c, round(sum(f(t) for t in spend if t['category'] == c)), sum(1 for t in spend if t['category'] == c)] for c in {t['category'] for t in spend}), key=lambda x: -x[1]),
  moves=sorted(([c, round(sum(f(t) for t in move if t['category'] == c)), sum(1 for t in move if t['category'] == c)] for c in {t['category'] for t in move}), key=lambda x: -x[1]),
  tx=[[t['datetime'][:10], t['merchant'], t['category'], round(f(t), 2), t['source'], t['currency'] if t['currency'] != 'INR' else ''] for t in sorted(spend, key=lambda t: t['datetime'], reverse=True)],
  nonliving=sorted(NONLIVING),
)
merch = collections.defaultdict(lambda: [0, 0, ''])
for t in spend:
    k = t['merchant'].upper(); merch[k][0] += f(t); merch[k][1] += 1; merch[k][2] = t['category']
data['merchants'] = sorted(([k, round(v[0]), v[1], v[2]] for k, v in merch.items()), key=lambda x: -x[1])[:25]

# ---- income: config income_rules = [[bucket, label, regex with group 1 = amount], ...]; first match wins.
# bucket 'salary' gets bonus-spreading; 'oneoff' = one-time receipt (not income); 'redemption' = investment money back;
# any other bucket name (e.g. 'freelance', 'dividends', 'rent') counts as regular income.
RULES = [(b, l, re.compile(r)) for b, l, r in cfg.get('income_rules', [])]
inc = collections.defaultdict(lambda: collections.defaultdict(float)); oneoff = collections.defaultdict(float); redeemed = 0.0
for r in csv.DictReader(open(inbox)):
    if not (start <= r['datetime'][:7] < end): continue
    b = ' '.join(r['body'].split())
    for k, lbl, rx in RULES:
        m = rx.search(b)
        if m:
            v = float(m[1].replace(',', ''))
            if k == 'oneoff': oneoff[lbl] += v
            elif k == 'redemption': redeemed += v
            else: inc[k][r['datetime'][:7]] += v
            break
data['salary'] = {m: round(inc['salary'].get(m, 0)) for m in months}
vals = sorted(v for v in data['salary'].values() if v)
med = vals[len(vals) // 2] if vals else 0
bonus = 0
for m, v in data['salary'].items():   # bonus = any month > 2x median salary; excess spread over the period
    if med and v > 2 * med: bonus += v - med; data['salary'][m] = med; data['bonus_month'] = m
data['bonus_total'] = round(bonus)
data['bonus'] = {m: round(bonus / len(months)) for m in months}
others = [k for k in inc if k != 'salary']
data['salary_filled'] = [m for m in months if med and not data['salary'][m]]
data['income_norm'] = {m: round((data['salary'][m] or med) + data['bonus'][m] + sum(inc[k].get(m, 0) for k in others)) for m in months}
data['oneoff'] = sorted(([k, round(v)] for k, v in oneoff.items() if v), key=lambda x: -x[1])
data['income_desc'] = cfg.get('income_desc', 'salary + spread bonus' + ''.join(' + ' + k for k in others))

data['shop_budget'] = cfg.get('shop_budget', 15000)
data['shopping'] = {m: round(sum(f(t) for t in spend if t['datetime'][:7] == m and t['category'] == 'Shopping')) for m in months}

# ---- spend groups for the stacked chart: fixed order = fixed colour (max 9 incl. Other; Family is the 10th)
GROUPS = [('Education', ['Education']), ('Travel', ['Travel']), ('Shopping', ['Shopping']),
 ('Food & groceries', ['Food', 'Groceries', 'Catering', 'Small UPI Lite']),
 ('Home, utilities & transport', ['Apartment', 'Utilities', 'Pet', 'Fuel', 'Tolls', 'Rent', 'Household']),
 ('Health & insurance', ['Health', 'Other insurance', 'Insurance']),
 ('Subscriptions', ['Subscriptions']), ('Cash', ['Cash']), ('Other', [''])]
extra = cfg.get('group_of_category', {})
def grp(c): return extra.get(c) or next(g for g, pre in GROUPS if any(c.startswith(p) for p in pre))
data['groups'] = [g for g, _ in GROUPS] + ['Family & fees']
data['gm'] = {m: [round(sum(f(t) for t in spend if t['datetime'][:7] == m and grp(t['category']) == g)) for g, _ in GROUPS] for m in months}
FAMILY = set(cfg.get('family_categories', []))
data['family'] = {m: round(sum(f(t) for t in move if t['datetime'][:7] == m and t['category'] in FAMILY)) for m in months}
data['family_desc'] = cfg.get('family_desc', ', '.join(sorted(FAMILY)) or 'none configured')

# ---- where the money went
mv = collections.defaultdict(float)
for t in move: mv[t['category']] += f(t)
inc_total = sum(data['income_norm'].values())
india_out = mv['Investments (India)']
uses = [['Spending', sum(data['monthly'].values()), 'var(--p1)'],
        ['Family & fees', sum(data['family'].values()), 'var(--p2)'],
        ['Income tax', mv['Income tax'], 'var(--p3)'],
        ['Invested abroad', mv['Foreign remittance'], 'var(--p4)'],
        ['Invested in India (net)', max(india_out - redeemed, 0), 'var(--p5)']]
sources = inc_total + sum(oneoff.values()) + max(redeemed - india_out, 0)
uses.append(['Added to savings this year', max(sources - sum(u[1] for u in uses), 0), 'var(--p6)'])
data['alloc'] = [[a, round(b), c] for a, b, c in uses if round(b) > 0 or a in ('Spending', 'Family & fees')]
data['alloc_income'] = round(inc_total); data['alloc_sources'] = round(sources)
data['receipts'] = data['oneoff']
data['invest'] = dict(india_out=round(india_out), india_in=round(redeemed), abroad=round(mv['Foreign remittance']),
  abroad_list=[[t['datetime'][:10], round(f(t))] for t in move if t['category'] == 'Foreign remittance'])
data['invest_label'] = cfg.get('invest_label', 'India (brokers / mutual funds)')
data['cash'] = cfg.get('cash', [])
data['title'] = cfg.get('title', '')
data['hide'] = cfg.get('hide', [])  # e.g. ["investments"] to leave that table out

# ---- things to check: automatic + from config
flags = list(cfg.get('flags', []))
unk = [t for t in spend if t['category'] == 'Other / unidentified']
if unk:
    big = sorted(unk, key=f, reverse=True)[:5]
    flags.append(f"<b>{len(unk)} unidentified payments</b> (₹{round(sum(map(f, unk))):,}). Largest: " + ', '.join(f"{t['merchant']} ₹{round(f(t)):,}" for t in big) + '. Tell Claude what they are.')
ti = [c for c in data['cats'] if c[0] == 'Transfers to individuals']
if ti: flags.append(f"<b>Transfers to individuals</b>: ₹{ti[0][1]:,} in {ti[0][2]} payments. SMS can't tell household help from rent, family support or loans. Name the regular ones to re-split them.")
dup = mv.get('Possible duplicate utility payment')
if dup: flags.append(f"<b>A utility bill may have been paid twice</b> (₹{round(dup):,} in total): same amount within 10 days, often an AutoPay mandate plus a scheduled bill-pay. Cancel one of them.")
fx = [t for t in spend if t['currency'] != 'INR']
if fx: flags.append(f"<b>{len(fx)} foreign-currency charges</b> are converted at approximate rates {cfg.get('fx', {'USD': 88})}.")
if data['salary_filled']: flags.append(f"<b>No salary SMS</b> for {', '.join(data['salary_filled'])}; the median salary is assumed for those months.")
data['flags'] = flags

html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'report_template.html')).read().replace('/*DATA*/null', json.dumps(data))
open(out, 'w').write(html); os.chmod(out, 0o600)
print('wrote', out, '|', len(spend), 'spend txns |', len(months), 'months | income/month', round(inc_total / max(len(months), 1)))

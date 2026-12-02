"""Extract debit transactions from exported SMS CSV.
Usage: extract_txns.py inbox.csv out.csv config.json
Bank templates below cover common Indian bank/UPI/card SMS (ICICI, Axis, HDFC, IDFC FASTag, PhonePe).
Add a (source, regex) entry to P for any bank whose debit SMS are not matched (see coverage check in SKILL.md);
the regex needs named groups a (amount) and m (merchant), optionally c (currency) and t (UPI P2A/P2M type)."""
import csv, re, sys, datetime, json
src, out, cfgp = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(cfgp))
start = cfg['start'] + '-01'
FX = cfg.get('fx', {'USD': 88.0, 'EUR': 100.0})  # approximate conversion for foreign card spends
SELF = re.compile('|'.join(re.escape(n) for n in cfg['self_names']) or r'(?!x)x', re.I)
SKIP = re.compile(r'\bOTP\b|one.time password|will be debited|will auto|to be debited|is due|due on|due by|reminder|scheduled|declined|not debited|failed|revoked|has been generated|Statement is sent|upcoming mandate|increasing the limit|credited to A/c|credited with|deposited|is credited|Recharge successful|feedback', re.I)
def num(s): return float(s.replace(',', ''))
def norm(s): return re.sub(r'\s+', ' ', s).strip(' .')

P = [  # (source, regex, merchant group, currency) ; amount group 'a'
 ('ICICI UPI',   r'ICICI Bank Acct XX\d+ debited for Rs (?P<a>[\d,.]+) on [^;]+; (?P<m>.+?) credited'),
 ('ICICI Card',  r'(?P<c>INR|USD|EUR) (?P<a>[\d,.]+) spent using ICICI Bank Card XX\d+ on \S+ on (?P<m>.+?)\. Avl'),
 ('ICICI Card',  r'ICICI Bank Credit Card XX\d+ debited for INR (?P<a>[\d,.]+) on \S+ for (?P<m>.+?)\. To dispute'),
 ('ICICI SI',    r'processed (?:the )?payment of (?P<c>INR|USD) (?P<a>[\d,.]+) (?:to Merchant|for) (?P<m>.+?),'),
 ('ICICI AutoPay', r'Rs (?P<a>[\d,.]+) (?:successfully )?debited from ICICI Bank\b.*? towards (?P<m>.+?)(?: via| for Upi| Retrieval|\.|$)'),
 ('ICICI UPI Lite', r'transactions worth Rs (?P<a>[\d,.]+) using your UPI Lite'),
 ('ICICI Card',  r'Rs (?P<a>[\d,.]+) spent on ICICI Bank Card XX\d+ on \S+ at (?P<m>.+?)\. Avl'),
 ('ICICI Acct',  r'Rs\. (?P<a>[\d,.]+) debited from ICICI Bank Acc XX\d+ on \S+ (?P<m>.+?)\. Bal'),
 ('ICICI Acct',  r'ICICI Bank Acc XX\d+ debited Rs\. (?P<a>[\d,.]+) on \S+ Info(?P<m>[^.]+)'),
 ('HDFC Acct',   r'INR (?P<a>[\d,.]+) debited from HDFC Bank (?:A/c )?XX\d+ on \S+\.? (?:Info|For): (?P<m>.+?)(?:\. Avl|$)'),
 ('Axis UPI',    r'INR (?P<a>[\d,.]+) debited A/c no\. XX\d+ \S+ \S+ UPI/P2(?P<t>[AM])/\d+/(?P<m>.+?)\s*\.?\s*Not you'),
 ('Axis Card',   r'INR (?P<a>[\d,.]+) debited from A/c no\. XX\d+ on (?P<m>.+?) \d\d-\d\d-\d{4}'),
 ('Axis AutoPay',r'Debit INR (?P<a>[\d,.]+) Axis Bank A/c XX\d+ \S+ \S+ (?P<m>\S+)'),
 ('Axis AutoPay2', r'debited towards (?:AutoPay )?(?P<m>.+?) for INR (?P<a>[\d,.]+)'),
 ('HDFC NetBanking', r'Payment Successful! Rs\. (?P<a>[\d,.]+) from A/c \S+ to (?P<m>.+?) via HDFC Bank NetBanking'),
 ('HDFC UPI',    r'Sent Rs\.(?P<a>[\d,.]+) From HDFC Bank A/C \S+ To (?P<m>.+?) On \d'),
 ('PhonePe Wallet', r"You've paid Rs\.(?P<a>[\d,.]+) via PhonePe wallet for (?P<m>.+?)\s*\. Not you"),
 ('FASTag',      r'INR (?P<a>[\d,.]+) toll paid .*? at (?P<m>.+?) on \d'),
 ('FASTag',      r'txn\. of INR (?P<a>[\d,.]+) using IDFC FIRST Bank FASTag .*? at (?P<m>.+?) on \d'),
 ('Bank charge', r'debited with Rs\.(?P<a>[\d,.]+) Info: (?P<m>[^:.]+)'),
 ('Income tax',  r'(?P<m>Challan) payment of Rs\. (?P<a>[\d,.]+)'),
]
P = [(s, re.compile(r, re.S)) for s, r in P]

rows = [r for r in csv.DictReader(open(src)) if r['datetime'] >= start]
tx = []
for r in rows:
    b = norm(r['body'])
    if SKIP.search(b) and 'toll paid' not in b: continue
    for s, rx in P:
        m = rx.search(b)
        if not m: continue
        g = m.groupdict()
        cur = g.get('c') or 'INR'; a = num(g['a'].rstrip('.'))
        mer = norm(g.get('m') or s)
        inr = round(a * FX.get(cur, 1), 2)
        include, why = True, ''
        if SELF.search(mer): include, why = False, 'own-account transfer'
        elif re.search(r'CRED|credit card|BBPS|CC PAYMENT|card bill', mer, re.I): include, why = False, 'credit card bill payment'
        elif s == 'ICICI AutoPay' and re.fullmatch(r'PHONEPE', mer, re.I): include, why = False, 'PhonePe wallet top-up'
        elif re.search(r'FASTAG', mer, re.I) and s != 'FASTag': include, why = False, 'FASTag recharge'
        elif s == 'Axis Card' and re.search(r'AXIS BANK|ATM', mer, re.I): mer = 'ATM cash withdrawal'
        tx.append(dict(id=r['id'], datetime=r['datetime'], source=s, type=g.get('t') or '', merchant=mer,
                       currency=cur, amount=a, amount_inr=inr, include=include, exclude_reason=why, body=b[:300]))
        break

# drop standing-instruction confirmations that duplicate a card "spent" alert (same amount within 3 days)
spent = [t for t in tx if t['source'] == 'ICICI Card']
def dt(t): return datetime.datetime.fromisoformat(t['datetime'])
for t in tx:
    if t['source'] == 'ICICI SI' and any(abs(s['amount'] - t['amount']) < 0.01 and abs((dt(s) - dt(t)).days) <= 3 for s in spent):
        t['include'], t['exclude_reason'] = False, 'duplicate of card alert'
# exact duplicate alerts (same source, amount, merchant within 10 min)
tx.sort(key=lambda t: t['datetime'])
for i, t in enumerate(tx):
    for p in tx[max(0, i-5):i]:
        if p['include'] and t['include'] and p['source'] == t['source'] and p['amount'] == t['amount'] and p['body'] == t['body'] and (dt(t)-dt(p)).total_seconds() < 600:
            t['include'], t['exclude_reason'] = False, 'duplicate alert'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(tx[0].keys())); w.writeheader(); w.writerows(tx)
print(len(rows), 'msgs scanned;', len(tx), 'txns;', sum(t['include'] for t in tx), 'included')

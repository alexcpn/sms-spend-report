"""Categorize extracted txns. Usage: categorize.py txns.csv out.csv config.json
kind = spend | movement (money moved, not spent) | excluded.
Personal rules from config (move_rules, cat_rules) are checked BEFORE the generic ones below."""
import csv, re, sys, datetime, json
src, out, cfgp = sys.argv[1:4]
cfg = json.load(open(cfgp))
tx = list(csv.DictReader(open(src)))

# -- money movement (not spending): generic --
MOVE = [
 ('Investments (India)', r'ZERODHA|GROWW|UPSTOX|KUVERA|INDMONEY|BSE STAR|NSE CLEARING|MUTUAL FUND|\bSIP\b|ICCL'),
 ('Income tax', r'^INB/\d+/INTERNET|INCOME TAX|^CHALLAN$'),
 ('Foreign remittance', r'OUTWARD|^RFX |REMIT|LRS'),
 ('Credit card bill payment', r'BHARAT CONNECT CRE|^\*INFT|INFT\*|CRED CLUB|DREAMPLUG|^BHARAT CONNECT$|CARD BILL|CC PAYMENT'),
 ('Own-account transfer', r'^BANK ACCOUNT X'),
 ('Wallet top-up', r'^PHONEPE FOR AUTOPAY|WALLET LOAD'),
]
CATS = [
 ('Health insurance', r'HDFC LIFE|NBSM/\d+/HDFC|HDFCERGO|ADITYA BIRL|STAR HEALTH|NIVA BUPA|CARE HEALTH|MAX LIFE|LIC OF INDIA'),
 ('Other insurance', r'ACKO|ICICI PRU|ICICI LOMBARD|DIGIT INS|POLICYBAZAAR'),
 ('Education', r'SCHOOL|COLLEGE|UNIVERSITY|ACADEMY|EDUCATION|TUITION|COACHING|BYJU|ALLEN|AAKASH|VEDANTU|MANIPAL'),
 ('Apartment maintenance', r'MYGATE|VIVISH|NOBROKERHOOD|ADDA|APARTMENT|ASSOCIATION|HOMETRIANGLE|URBAN ?COMPANY'),
 ('Utilities & phone', r'ELECTRICITY|BESCOM|TNEB|MSEDCL|AUTOBPAY|BIL\*BPAY|^AIRTEL|JIO|VODAFONE|\bVI\b|BSNL|ACT FIBERNET|TATA PLAY|INDANE|BHARAT GAS|HP GAS|WATER'),
 ('Health & medical', r'HOSPITAL|CLINIC|PHARMA|MEDICAL|MEDICALS|APOLLO|1MG|NETMEDS|PHARMEASY|DIAGNOST|LAB|DENTAL|NETHRALAYA|SPARSH|NARAYANA'),
 ('Subscriptions & software', r'NETFLIX|SPOTIFY|YOUTUBE|AMAZON INDIA CY|PRIME|OPENAI|CHATGPT|ANTHROPIC|CLAUDE|GOOGLE ?PLAY|GOOGLE ASIA|GOOGLE ONE|APPLE\.COM|ICLOUD|MEDIUM|ZEE5|HOTSTAR|SONYLIV|AUDIBLE|GITHUB|MICROSOFT|ADOBE|DROPBOX|NOTION'),
 ('Travel & stays', r'MAKEMYTRIP|GOIBIBO|CLEARTRIP|YATRA|IRCTC|AIRBNB|AGODA|BOOKING\.COM|OYO|TREEBO|IXIGO|INDIGO|AIR INDIA|AKASA|SPICEJET|VISTARA|REDBUS|KSRTC|RESORT|MAKRUZZ'),
 ('Tolls, parking & transit', r'TOLL|PLAZA|PARKING|METRO|UBER|OLA|RAPIDO|NAMMA YATRI|FASTAG'),
 ('Fuel & vehicle', r'PETRO|FUEL|FILLING|\bHPCL\b|\bBPCL\b|INDIAN OIL|SHELL|SERVICE STATION|MOTORS|TYRE|CAR WASH'),
 ('Groceries & daily needs', r'GROC|BLINKIT|ZEPTO|INSTAMART|BIGBASKET|DMART|SPAR |SPAR$|RELIANCE FRESH|MORE RETAIL|BAZAA?R|SUPERMARKET|PROVISION|VEGETABLE|FRUIT|DAIRY|MILK|COUNTRY DELIGHT|J24'),
 ('Food & dining', r'CAFE|RESTAURANT|RESTO|HOTEL|ZOMATO|SWIGGY|EAZYDINER|BHAVAN|BISTRO|BURGER|PIZZA|DOMINOS|KFC|MC ?DONALDS|STARBUCKS|CHAI|COFFEE|JUICE|BAKE|CANTEEN|CATER|BAR\b|DHABA|BIRYANI|UDUPI'),
 ('Shopping', r'AMAZON|FLIPKART|MYNTRA|AJIO|NYKAA|MEESHO|TATA CLIQ|CROMA|RELIANCE DIGITAL|IKEA|PEPPERFRY|UNIQLO|WESTSIDE|LIFE ?STYLE|PANTALOONS|ZARA|H ?& ?M|DECATHLON|BATA|LENSKART|SILK|TEXTILE|FASHION|FURNITURE|ELECTRONICS'),
 ('Entertainment', r'BOOKMYSHOW|BIGTREE|PVR|INOX|DISTRICT'),
 ('Personal care, pets & fitness', r'LAUNDRY|SALON|SPA\b|PET|CULT|GYM|FITNESS'),
 ('Donations', r'KETTO|GIVE ?INDIA|^GIVE$|CHURCH|TEMPLE|MOSQUE|DONATION|TRUST'),
 ('Cash withdrawal', r'ATM CASH'),
 ('Bank charges', r'CHARGES|ANNUAL FEE|DECLINE|GST ON'),
 ('Small UPI Lite payments', r'UPI LITE'),
]
MOVE = [(c, re.compile(r, re.I)) for c, r in cfg.get('move_rules', []) + MOVE]
CATS = [(c, re.compile(r, re.I)) for c, r in cfg.get('cat_rules', []) + CATS]
BUSINESS = re.compile(r'LTD|PVT|PRIVATE|LIMITED|ENTERPR|STORE|SHOP|CENTRE|CENTER|SERVICE|SOLUTION|TECH|INDIA|HOTEL|MART|& |AND ', re.I)

PEOPLE = {t['merchant'].upper() for t in tx if t['type'] == 'A'}
for t in tx:
    m = t['merchant'].upper()
    t['category'] = ''; t['kind'] = 'spend' if t['include'] == 'True' else 'excluded'
    if t['kind'] == 'excluded': t['category'] = t['exclude_reason']; continue
    for c, rx in MOVE:
        if rx.search(m): t['category'], t['kind'] = c, 'movement'; break
    if t['kind'] == 'movement': continue
    # credit-card bills paid via PhonePe UPI P2M show only "PHONEPE" as payee; large ones are bill payments
    if re.fullmatch(r'PHONEPE', m) and t['source'] in ('Axis UPI', 'ICICI UPI') and float(t['amount']) > 5000:
        t['category'], t['kind'] = 'Credit card bill payment', 'movement'; continue
    for c, rx in CATS:
        if rx.search(m): t['category'] = c; break
    if not t['category']:
        if t['type'] == 'A' or m in PEOPLE or (t['source'] == 'ICICI UPI' and not BUSINESS.search(m) and len(m.split()) >= 2):
            t['category'] = 'Transfers to individuals'
        else:
            t['category'] = 'Other / unidentified'

# income-tax department 'Challan' SMS duplicates the bank's own tax debit SMS: keep the bank one
dtm = lambda t: datetime.datetime.fromisoformat(t['datetime'])
taxes = [t for t in tx if t['category'] == 'Income tax']
for t in taxes:
    if t['merchant'].upper() == 'CHALLAN' and any(o is not t and o['merchant'].upper() != 'CHALLAN' and abs(float(o['amount']) - float(t['amount'])) < 1 and abs((dtm(o) - dtm(t)).days) <= 5 for o in taxes):
        t['category'] = 'Duplicate tax notice'

# same utility bill paid twice (same amount within 10 days) -> keep first, flag second
el = sorted([t for t in tx if t['category'] == 'Utilities & phone' and re.search(r'ELECTRICITY|AUTOBPAY|BESCOM', t['merchant'], re.I)], key=lambda t: t['datetime'])
for i, t in enumerate(el):
    for p in el[:i]:
        if p['kind'] == 'spend' and p['amount'] == t['amount'] and abs((datetime.datetime.fromisoformat(t['datetime']) - datetime.datetime.fromisoformat(p['datetime'])).days) <= 10:
            t['kind'], t['category'] = 'movement', 'Possible duplicate utility payment'; break

with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(tx[0].keys())); w.writeheader(); w.writerows(tx)
print('categorised', len(tx), '| other/unidentified:', sum(t['category'] == 'Other / unidentified' for t in tx),
      '| transfers to individuals:', sum(t['category'] == 'Transfers to individuals' for t in tx))

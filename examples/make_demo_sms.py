"""Generate a FAKE adb SMS dump (fictional household, fictional names) to try the skill without real data.
Usage: python3 make_demo_sms.py demo_raw.txt"""
import random, datetime, sys
random.seed(7)
out = []
def add(sender, when, body): out.append((sender, when, body))
def d(y, m, day, h=11): return datetime.datetime(y, m, min(day, 28), h, random.randint(0, 59))
def rs(x): return f"{x:,.2f}"
def upi(when, amt, payee, t='M'):
    add('AX-AXISBK', when, f"INR {rs(amt)} debited A/c no. XX5678 {when:%d-%m-%y} {when:%H:%M:%S} UPI/P2{t}/{random.randint(10**11, 10**12)}/{payee} Not you? Call 18001035577")
def card(when, amt, merch, cur='INR'):
    add('VM-ICICIT', when, f"{cur} {rs(amt)} spent using ICICI Bank Card XX1234 on {when:%d-%b-%y} on {merch}. Avl Limit: INR 2,10,000.00")
months = [(2025, 12)] + [(2026, m) for m in range(1, 12)]
for y, m in months:
    sal = 260000 * (3 if (y, m) == (2026, 4) else 1)
    add('AX-AXISBK', d(y, m, 1, 9), f"INR {rs(sal)} credited to A/c no. XX5678 on {d(y,m,1):%d-%m-%y} at 09:00:00 IST. Info- NEFT/CITIN{random.randint(1000,9999)}/ACMECORP. Avl Bal")
    if m in (3, 6, 9, 12): add('AX-AXISBK', d(y, m, 12), f"INR {rs(random.randint(4000, 9000))} credited to A/c no. XX5678 on {d(y,m,12):%d-%m-%y} ACH-CR dividend")
    upi(d(y, m, 2), 40000, 'PRIYA VERMA', 'A')                     # transfer to spouse
    upi(d(y, m, 5), 4200, 'MYGATE')                                 # maintenance
    upi(d(y, m, 6), 3500, 'RAMESH KUMAR', 'A')                      # household help
    bill = random.randint(2200, 3400); upi(d(y, m, 7), bill, 'BESCOM ELECTRICITY')
    if m in (2, 7): upi(d(y, m, 12), bill, 'BESCOM ELECTRICITY')    # same bill paid twice, to show the flag
    upi(d(y, m, 8), 999, 'AIRTEL')
    if m in (1, 6, 11): upi(d(y, m, 10), 85000, 'GREENWOOD SCHOOL')
    if m == 7: upi(d(y, m, 3), 260000, 'NORTHFIELD UNIVERSITY')
    for _ in range(random.randint(8, 12)): upi(d(y, m, random.randint(1, 28)), random.randint(300, 2500), random.choice(['BLINKIT', 'ZEPTO', 'DMART', 'FRESH FRUIT STALL']))
    for _ in range(random.randint(5, 9)): upi(d(y, m, random.randint(1, 28)), random.randint(250, 1800), random.choice(['SWIGGY', 'ZOMATO', 'CAFE COFFEE CORNER', 'UDUPI BHAVAN']))
    for _ in range(random.randint(3, 6)): card(d(y, m, random.randint(1, 28)), random.randint(600, 9000), random.choice(['AMAZON', 'FLIPKART', 'MYNTRA', 'DECATHLON']))
    if m == 3: card(d(y, m, 20), 68000, 'IKEA')
    for _ in range(2): upi(d(y, m, random.randint(1, 28)), random.randint(2500, 4000), 'HP FUEL STATION')
    card(d(y, m, 4), 649, 'NETFLIX'); card(d(y, m, 9), 20, 'OPENAI *CHATGPT SUBSCR', 'USD'); card(d(y, m, 11), 119, 'SPOTIFY')
    for _ in range(random.randint(1, 3)): upi(d(y, m, random.randint(1, 28)), random.randint(150, 900), random.choice(['APOLLO PHARMACY', 'CITY CLINIC']))
    if random.random() < .5: upi(d(y, m, 18), random.randint(800, 3000), random.choice(['MR S NAIR', 'K VENKATESH']), 'A')
    if random.random() < .4: upi(d(y, m, 21), random.randint(400, 2500), random.choice(['SRI LAKSHMI TRADERS', 'NEW KAMAL AGENCIES']))
    add('AX-AXISBK', d(y, m, 25), f"INR {rs(random.choice([3000, 5000]))} debited from A/c no. XX5678 on ATM CASH {d(y,m,25):%d-%m-%Y}")
    upi(d(y, m, 3), 25000, 'ZERODHA BROKING LTD')                   # monthly investing
card(d(2025, 12, 14), 72000, 'STAR HEALTH INSURANCE')
card(d(2026, 10, 2), 145000, 'MAKEMYTRIP'); card(d(2026, 10, 12), 38000, 'COASTAL BAY RESORT')
add('VM-HDFCBK', d(2026, 5, 10), "INR 2,00,000.00 debited from HDFC Bank XX9012 on 10-May-26. Info: OUTWARD REMIT LRS. Avl Bal")
with open(sys.argv[1], 'w') as f:
    for i, (s, w, b) in enumerate(sorted(out, key=lambda x: x[1])):
        f.write(f"Row: {i} _id={i+1}, address={s}, date={int(w.timestamp()*1000)}, body={b}\n")
print(len(out), 'fake SMS written')

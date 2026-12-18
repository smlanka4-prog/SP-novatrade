# SP NovaTrade — ව්‍යාපාර කළමනාකරණ Web App

**Brand:** SP NovaTrade  |  **Slogan:** Grow Your Business Smarter  
**Design:** Navy Blue + Orange · Mobile / Desktop responsive · සිංහල UI

## ඇතුළත් පහසුකම්
- Admin සහ Staff login; Staff ගිණුම් Admin විසින් සාදයි.
- Dashboard: විකුණුම්, දළ ලාභය, පාරිභෝගික ණය, සැපයුම්කරු ණය, වියදම් සහ අඩු තොග.
- භාණ්ඩ, SKU, category, cost/selling price, තොගය සහ reorder level.
- සැපයුම්කරුවන් සහ පාරිභෝගිකයන්.
- මිලදී ගැනීම්: stock auto-increase, invoice reference, default 45-day due date, supplier balance.
- විකිණීම්: stock auto-decrease, customer credit.
- පාරිභෝගික ණය අයකිරීම් සහ සැපයුම්කරු ගෙවීම්.
- වියදම්, DIMO Batta/වෙනත් වාහන ගමන් දුර සහ ඉන්ධන ලොග්.
- සේවක ලැයිස්තුව, ව්‍යාපාර වාර්තා, audit log සහ CSV ZIP backup.
- PostgreSQL සඳහා සූදානම්; local test සඳහා SQLite.

## 1. Local test (Android Termux / Kali / PC)
Python 3.11+ අවශ්‍යයි.

```bash
cd SP_NovaTrade
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ADMIN_USERNAME=admin
export ADMIN_PASSWORD='Use-A-Long-Unique-Password-Here'
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

Browser එකෙන් `http://127.0.0.1:5000` විවෘත කරන්න. Login username `admin`; password එක ඔබ ඉහතදී සකස් කළ අගයයි. පළමු login එකෙන් පසු Staff පිටුවෙන් සේවක ගිණුම් සාදන්න.

## 2. Online deploy (Render + PostgreSQL)
1. ZIP එක extract කර GitHub repository එකකට upload කරන්න.
2. Render හි **New Blueprint** තෝරා repository එක connect කරන්න. `render.yaml` තුළ web service සහ PostgreSQL database සැකසුම ඇත.
3. Render environment variables තුළ `ADMIN_PASSWORD` සඳහා ශක්තිමත් password එකක් යොදන්න. `SECRET_KEY` auto-generate වේ.
4. Deploy අවසන් වූ පසු Render ලබාදෙන HTTPS URL එකෙන් login වන්න.
5. පළමු login පසු Staff ගිණුම්, suppliers, products, customers ඇතුළත් කරන්න.

**වැදගත්:** මෙම ZIP එක source code එක සහ deploy configuration එකයි. මම ඔබ වෙනුවෙන් Render/GitHub ගිණුමට ඇතුළු වී live hosting එකක් සක්‍රිය කර නැහැ. Online URL එක ලැබෙන්නේ ඔබගේ hosting ගිණුමෙන් deploy කළ පසුවයි.

## ආරක්ෂාව සහ සීමා
- `ADMIN_PASSWORD` සහ `SECRET_KEY` වෙනත් අයට ලබා නොදෙන්න; default/development secret එක production හි භාවිතා නොකරන්න.
- HTTPS සහ PostgreSQL භාවිතා කරන්න. Render database backups/retention සැලසුම වෙනම සකසන්න.
- Backup menu එකෙන් CSV ZIP export ලබාගත හැක; මෙය සම්පූර්ණ database restore එකක් නොවේ. Export ගොනු ආරක්ෂිතව තබන්න.
- දැනට එක විකිණීමකට එක භාණ්ඩ line එකක් පමණක් ඇතුළත් කළ හැක. Returns, multi-line invoice PDF, expiry alerts, attendance/payroll, advanced supplier price comparison සහ stock reconciliation තවම නැත.
- වාර්තාවේ “ඇස්තමේන්තුගත මෙහෙයුම් ලාභය” යනු දළ භාණ්ඩ ලාභයෙන් සටහන් කළ වියදම් අඩු කළ අගයයි. බදු, returns, damaged/expired stock, depreciation, unpaid costs ආදිය ඇතුළත් නොවන නිසා audited net profit ලෙස නොගන්න.
- සැබෑ ව්‍යාපාරික දත්ත ඇතුළත් කිරීමට පෙර test data සමඟ සියලු ක්‍රියාවලි පරීක්ෂා කරන්න.

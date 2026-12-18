import os, csv, io, sqlite3
from datetime import datetime, date, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, abort, send_file, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func

app=Flask(__name__)
app.config['SECRET_KEY']=os.environ.get('SECRET_KEY','dev-only-change-before-deploy')
url=os.environ.get('DATABASE_URL','sqlite:///novatrade_v2.db')
if url.startswith('postgres://'): url=url.replace('postgres://','postgresql+psycopg://',1)
elif url.startswith('postgresql://'): url=url.replace('postgresql://','postgresql+psycopg://',1)
app.config.update(SQLALCHEMY_DATABASE_URI=url,SQLALCHEMY_TRACK_MODIFICATIONS=False,SQLALCHEMY_ENGINE_OPTIONS={'pool_pre_ping':True})
db=SQLAlchemy(app); lm=LoginManager(app); lm.login_view='login'; lm.login_message='කරුණාකර Login වන්න.'

class User(UserMixin,db.Model):
 id=db.Column(db.Integer,primary_key=True); username=db.Column(db.String(80),unique=True,nullable=False); password_hash=db.Column(db.String(255),nullable=False); role=db.Column(db.String(20),default='staff'); active=db.Column(db.Boolean,default=True)
 def set_password(self,p): self.password_hash=generate_password_hash(p)
 def check_password(self,p): return check_password_hash(self.password_hash,p)
class Supplier(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); phone=db.Column(db.String(40)); address=db.Column(db.String(240)); notes=db.Column(db.Text)
class Customer(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); phone=db.Column(db.String(40)); area=db.Column(db.String(120)); address=db.Column(db.String(240)); credit_limit=db.Column(db.Float,default=0)
class Product(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); sku=db.Column(db.String(80)); category=db.Column(db.String(100)); supplier_id=db.Column(db.Integer,db.ForeignKey('supplier.id')); cost_price=db.Column(db.Float,default=0); sell_price=db.Column(db.Float,default=0); stock_qty=db.Column(db.Integer,default=0); reorder_level=db.Column(db.Integer,default=5); expiry_date=db.Column(db.Date); supplier=db.relationship('Supplier')
class Purchase(db.Model):
 id=db.Column(db.Integer,primary_key=True); supplier_id=db.Column(db.Integer,db.ForeignKey('supplier.id'),nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow); due_date=db.Column(db.Date); total=db.Column(db.Float,default=0); paid=db.Column(db.Float,default=0); reference=db.Column(db.String(100)); notes=db.Column(db.Text); supplier=db.relationship('Supplier'); items=db.relationship('PurchaseItem',cascade='all,delete-orphan')
class PurchaseItem(db.Model):
 id=db.Column(db.Integer,primary_key=True); purchase_id=db.Column(db.Integer,db.ForeignKey('purchase.id')); product_id=db.Column(db.Integer,db.ForeignKey('product.id')); qty=db.Column(db.Integer); unit_cost=db.Column(db.Float); product=db.relationship('Product')
class Sale(db.Model):
 id=db.Column(db.Integer,primary_key=True); created_at=db.Column(db.DateTime,default=datetime.utcnow); customer_id=db.Column(db.Integer,db.ForeignKey('customer.id')); user_id=db.Column(db.Integer,db.ForeignKey('user.id')); total=db.Column(db.Float,default=0); paid=db.Column(db.Float,default=0); customer=db.relationship('Customer'); user=db.relationship('User'); items=db.relationship('SaleItem',cascade='all,delete-orphan')
class SaleItem(db.Model):
 id=db.Column(db.Integer,primary_key=True); sale_id=db.Column(db.Integer,db.ForeignKey('sale.id')); product_id=db.Column(db.Integer,db.ForeignKey('product.id')); qty=db.Column(db.Integer); unit_price=db.Column(db.Float); unit_cost=db.Column(db.Float); product=db.relationship('Product')
class Payment(db.Model):
 id=db.Column(db.Integer,primary_key=True); customer_id=db.Column(db.Integer,db.ForeignKey('customer.id')); purchase_id=db.Column(db.Integer,db.ForeignKey('purchase.id')); amount=db.Column(db.Float); kind=db.Column(db.String(20)); paid_at=db.Column(db.DateTime,default=datetime.utcnow); method=db.Column(db.String(40)); note=db.Column(db.String(240)); customer=db.relationship('Customer'); purchase=db.relationship('Purchase')
class Expense(db.Model):
 id=db.Column(db.Integer,primary_key=True); created_at=db.Column(db.DateTime,default=datetime.utcnow); category=db.Column(db.String(100)); description=db.Column(db.String(240)); amount=db.Column(db.Float); user_id=db.Column(db.Integer,db.ForeignKey('user.id'))
class VehicleLog(db.Model):
 id=db.Column(db.Integer,primary_key=True); log_date=db.Column(db.Date,default=date.today); vehicle=db.Column(db.String(100),default='DIMO Batta'); distance_km=db.Column(db.Float,default=0); fuel_litres=db.Column(db.Float,default=0); fuel_cost=db.Column(db.Float,default=0); other_cost=db.Column(db.Float,default=0); note=db.Column(db.String(240))
class Employee(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160)); role=db.Column(db.String(100)); phone=db.Column(db.String(40)); daily_wage=db.Column(db.Float,default=0); active=db.Column(db.Boolean,default=True)
class Audit(db.Model):
 id=db.Column(db.Integer,primary_key=True); at=db.Column(db.DateTime,default=datetime.utcnow); username=db.Column(db.String(80)); action=db.Column(db.String(240))

@lm.user_loader
def load_user(uid): return db.session.get(User,int(uid))
def admin(fn):
 @wraps(fn)
 @login_required
 def w(*a,**k):
  if current_user.role!='admin': abort(403)
  return fn(*a,**k)
 return w
def log(action): db.session.add(Audit(username=current_user.username,action=action))
def fnum(key,default=0):
 try: return float(request.form.get(key) or default)
 except ValueError: return default
def inum(key,default=0):
 try: return int(request.form.get(key) or default)
 except ValueError: return default
@app.context_processor
def globals(): return {'today':date.today(),'money':lambda x:f'{(x or 0):,.2f}'}
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=User.query.filter_by(username=request.form.get('username','').strip()).first()
  if u and u.active and u.check_password(request.form.get('password','')):
   login_user(u); return redirect(url_for('dashboard'))
  flash('පරිශීලක නාමය හෝ මුරපදය වැරදියි.','danger')
 return render_template('login.html')
@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))
@app.route('/')
@login_required
def dashboard():
 sales=db.session.query(func.coalesce(func.sum(Sale.total),0)).scalar() or 0; paid=db.session.query(func.coalesce(func.sum(Sale.paid),0)).scalar() or 0
 expenses=db.session.query(func.coalesce(func.sum(Expense.amount),0)).scalar() or 0; vehicle=db.session.query(func.coalesce(func.sum(VehicleLog.fuel_cost+VehicleLog.other_cost),0)).scalar() or 0
 gp=sum((i.unit_price-i.unit_cost)*i.qty for i in SaleItem.query.all()); debt=sum(max(0,s.total-s.paid) for s in Sale.query.all()); supplier_due=sum(max(0,p.total-p.paid) for p in Purchase.query.all())
 return render_template('dashboard.html',sales_total=sales,paid_total=paid,expense_total=expenses+vehicle,gross=gp,outstanding=debt,supplier_due=supplier_due,product_count=Product.query.count(),customer_count=Customer.query.count(),low_stock=Product.query.filter(Product.stock_qty<=Product.reorder_level).order_by(Product.stock_qty).limit(10).all(),recent=Sale.query.order_by(Sale.created_at.desc()).limit(8).all())
@app.route('/products',methods=['GET','POST'])
@login_required
def products():
 if request.method=='POST':
  p=Product(name=request.form['name'].strip(),sku=request.form.get('sku'),category=request.form.get('category'),cost_price=fnum('cost_price'),sell_price=fnum('sell_price'),stock_qty=inum('stock_qty'),reorder_level=inum('reorder_level',5),expiry_date=date.fromisoformat(request.form['expiry_date']) if request.form.get('expiry_date') else None,supplier_id=inum('supplier_id') or None)
  db.session.add(p); log('භාණ්ඩයක් එක් කළා: '+p.name); db.session.commit(); flash('භාණ්ඩය එක් කළා.','success'); return redirect(url_for('products'))
 return render_template('products.html',products=Product.query.order_by(Product.name).all(),suppliers=Supplier.query.order_by(Supplier.name).all())
@app.route('/suppliers',methods=['GET','POST'])
@admin
def suppliers():
 if request.method=='POST':
  db.session.add(Supplier(name=request.form['name'].strip(),phone=request.form.get('phone'),address=request.form.get('address'),notes=request.form.get('notes'))); log('සැපයුම්කරු එක් කළා'); db.session.commit(); flash('සැපයුම්කරු එක් කළා.','success'); return redirect(url_for('suppliers'))
 return render_template('suppliers.html',suppliers=Supplier.query.order_by(Supplier.name).all())
@app.route('/customers',methods=['GET','POST'])
@login_required
def customers():
 if request.method=='POST':
  db.session.add(Customer(name=request.form['name'].strip(),phone=request.form.get('phone'),area=request.form.get('area'),address=request.form.get('address'),credit_limit=fnum('credit_limit'))); log('පාරිභෝගිකයෙක් එක් කළා'); db.session.commit(); flash('පාරිභෝගිකයා එක් කළා.','success'); return redirect(url_for('customers'))
 return render_template('customers.html',customers=Customer.query.order_by(Customer.name).all(),balances={c.id:sum(max(0,s.total-s.paid) for s in Sale.query.filter_by(customer_id=c.id).all()) for c in Customer.query.all()})
@app.route('/purchases',methods=['GET','POST'])
@login_required
def purchases():
 if request.method=='POST':
  supplier=db.session.get(Supplier,inum('supplier_id')); product=db.session.get(Product,inum('product_id')); qty=inum('qty'); cost=fnum('unit_cost')
  if not supplier or not product or qty<1 or cost<0: flash('දත්ත පරීක්ෂා කරන්න.','danger')
  else:
   p=Purchase(supplier_id=supplier.id,total=qty*cost,paid=min(fnum('paid'),qty*cost),due_date=date.today()+timedelta(days=inum('credit_days',45)),reference=request.form.get('reference'),notes=request.form.get('notes'))
   p.items.append(PurchaseItem(product_id=product.id,qty=qty,unit_cost=cost)); product.stock_qty+=qty; product.cost_price=cost; product.supplier_id=supplier.id
   db.session.add(p); log(f'මිලදී ගැනීම #{p.id or "new"}'); db.session.commit(); flash('මිලදී ගැනීම සහ තොගය යාවත්කාලීන කළා.','success')
  return redirect(url_for('purchases'))
 return render_template('purchases.html',purchases=Purchase.query.order_by(Purchase.created_at.desc()).all(),suppliers=Supplier.query.all(),products=Product.query.order_by(Product.name).all())
@app.route('/sales',methods=['GET','POST'])
@login_required
def sales():
 if request.method=='POST':
  product=db.session.get(Product,inum('product_id')); qty=inum('qty'); customer=db.session.get(Customer,inum('customer_id')) if inum('customer_id') else None; price=fnum('unit_price',product.sell_price if product else 0); total=price*qty; paid=min(fnum('paid'),total)
  if not product or qty<1 or product.stock_qty<qty or price<0: flash('භාණ්ඩය/තොගය/මිල නිවැරදිද බලන්න.','danger')
  else:
   s=Sale(customer_id=customer.id if customer else None,user_id=current_user.id,total=total,paid=paid); s.items.append(SaleItem(product_id=product.id,qty=qty,unit_price=price,unit_cost=product.cost_price)); product.stock_qty-=qty; db.session.add(s); log('විකිණීමක් සටහන් කළා'); db.session.commit(); flash('විකිණීම සටහන් කළා.','success')
  return redirect(url_for('sales'))
 return render_template('sales.html',sales=Sale.query.order_by(Sale.created_at.desc()).limit(100).all(),products=Product.query.filter(Product.stock_qty>0).order_by(Product.name).all(),customers=Customer.query.order_by(Customer.name).all())
@app.route('/collections',methods=['GET','POST'])
@login_required
def collections():
 if request.method=='POST':
  c=db.session.get(Customer,inum('customer_id')); amt=fnum('amount')
  if not c or amt<=0: flash('පාරිභෝගිකයා සහ මුදල පරීක්ෂා කරන්න.','danger')
  else:
   db.session.add(Payment(customer_id=c.id,amount=amt,kind='customer',method=request.form.get('method'),note=request.form.get('note')))
   # Allocate collection against oldest unpaid invoices
   left=amt
   for s in Sale.query.filter_by(customer_id=c.id).order_by(Sale.created_at).all():
    due=max(0,s.total-s.paid); take=min(due,left); s.paid+=take; left-=take
    if left<=0: break
   log('පාරිභෝගික ණය අයකිරීමක්'); db.session.commit(); flash('අයකිරීම සටහන් කළා.','success')
  return redirect(url_for('collections'))
 return render_template('collections.html',customers=Customer.query.all(),payments=Payment.query.filter_by(kind='customer').order_by(Payment.paid_at.desc()).limit(100).all(),balances={c.id:sum(max(0,s.total-s.paid) for s in Sale.query.filter_by(customer_id=c.id).all()) for c in Customer.query.all()})
@app.route('/supplier-payments',methods=['GET','POST'])
@admin
def supplier_payments():
 if request.method=='POST':
  p=db.session.get(Purchase,inum('purchase_id')); amt=fnum('amount')
  if not p or amt<=0 or amt>p.total-p.paid: flash('ගෙවීමේ මුදල පරීක්ෂා කරන්න.','danger')
  else: p.paid+=amt; db.session.add(Payment(purchase_id=p.id,amount=amt,kind='supplier',method=request.form.get('method'),note=request.form.get('note'))); log('සැපයුම්කරුට ගෙවීමක්'); db.session.commit(); flash('ගෙවීම සටහන් කළා.','success')
  return redirect(url_for('supplier_payments'))
 return render_template('supplier_payments.html',purchases=Purchase.query.order_by(Purchase.due_date).all(),payments=Payment.query.filter_by(kind='supplier').order_by(Payment.paid_at.desc()).all())
@app.route('/expenses',methods=['GET','POST'])
@login_required
def expenses():
 if request.method=='POST': db.session.add(Expense(category=request.form['category'],description=request.form.get('description'),amount=fnum('amount'),user_id=current_user.id)); log('වියදමක් එක් කළා'); db.session.commit(); flash('වියදම සටහන් කළා.','success'); return redirect(url_for('expenses'))
 return render_template('expenses.html',expenses=Expense.query.order_by(Expense.created_at.desc()).limit(200).all())
@app.route('/vehicle',methods=['GET','POST'])
@login_required
def vehicle():
 if request.method=='POST': db.session.add(VehicleLog(log_date=date.fromisoformat(request.form['log_date']),vehicle=request.form.get('vehicle') or 'DIMO Batta',distance_km=fnum('distance_km'),fuel_litres=fnum('fuel_litres'),fuel_cost=fnum('fuel_cost'),other_cost=fnum('other_cost'),note=request.form.get('note'))); log('වාහන ගමන්/ඉන්ධන සටහනක්'); db.session.commit(); flash('වාහන වියදම සටහන් කළා.','success'); return redirect(url_for('vehicle'))
 return render_template('vehicle.html',logs=VehicleLog.query.order_by(VehicleLog.log_date.desc()).limit(150).all())
@app.route('/employees',methods=['GET','POST'])
@admin
def employees():
 if request.method=='POST': db.session.add(Employee(name=request.form['name'],role=request.form.get('role'),phone=request.form.get('phone'),daily_wage=fnum('daily_wage'))); log('සේවකයෙක් එක් කළා'); db.session.commit(); flash('සේවකයා එක් කළා.','success'); return redirect(url_for('employees'))
 return render_template('employees.html',employees=Employee.query.order_by(Employee.name).all())
@app.route('/reports')
@login_required
def reports():
 gp=sum((i.unit_price-i.unit_cost)*i.qty for i in SaleItem.query.all()); sale_total=sum(s.total for s in Sale.query.all()); exp=sum(e.amount for e in Expense.query.all()); veh=sum(v.fuel_cost+v.other_cost for v in VehicleLog.query.all()); return render_template('reports.html',sales_total=sale_total,gross=gp,expenses=exp,vehicle=veh,estimated=gp-exp-veh,stock_value=sum(p.stock_qty*p.cost_price for p in Product.query.all()),supplier_due=sum(max(0,p.total-p.paid) for p in Purchase.query.all()),customer_due=sum(max(0,s.total-s.paid) for s in Sale.query.all()))
@app.route('/staff',methods=['GET','POST'])
@admin
def staff():
 if request.method=='POST':
  un=request.form['username'].strip(); pw=request.form['password']
  if len(pw)<10 or User.query.filter_by(username=un).first(): flash('Username දැනට තිබේ හෝ මුරපදය අක්ෂර 10ට අඩුයි.','danger')
  else: u=User(username=un,role='staff'); u.set_password(pw); db.session.add(u); log('සේවක login ගිණුමක් සාදා ඇත'); db.session.commit(); flash('ගිණුම සෑදුවා.','success')
  return redirect(url_for('staff'))
 return render_template('staff.html',users=User.query.order_by(User.username).all(),employees=Employee.query.all())
@app.route('/backup')
@admin
def backup():
 # CSV export bundle as a ZIP
 import zipfile
 mem=io.BytesIO(); tables={'products':Product.query.all(),'customers':Customer.query.all(),'suppliers':Supplier.query.all(),'purchases':Purchase.query.all(),'sales':Sale.query.all(),'expenses':Expense.query.all(),'vehicle_logs':VehicleLog.query.all()}
 with zipfile.ZipFile(mem,'w',zipfile.ZIP_DEFLATED) as z:
  for name,rows in tables.items():
   out=io.StringIO();
   if rows:
    cols=[c.name for c in rows[0].__table__.columns]; w=csv.writer(out); w.writerow(cols)
    for r in rows: w.writerow([getattr(r,c) for c in cols])
   z.writestr(name+'.csv',out.getvalue())
 mem.seek(0); return send_file(mem,mimetype='application/zip',as_attachment=True,download_name='SP_NovaTrade_backup.zip')
@app.route('/audit')
@admin
def audit(): return render_template('audit.html',logs=Audit.query.order_by(Audit.at.desc()).limit(200).all())
@app.errorhandler(403)
def forbidden(e): return render_template('403.html'),403
with app.app_context():
 db.create_all(); admin_name=os.environ.get('ADMIN_USERNAME','admin'); admin_pw=os.environ.get('ADMIN_PASSWORD')
 if admin_pw and not User.query.filter_by(username=admin_name).first():
  a=User(username=admin_name,role='admin'); a.set_password(admin_pw); db.session.add(a); db.session.commit()
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=False)

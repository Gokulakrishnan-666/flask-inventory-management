from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change_this_secret_in_production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(50), nullable=True)
    price = db.Column(db.Float, nullable=False, default=0.0)

    def __repr__(self):
        return f'<Product {self.name}>'

class Location(db.Model):
    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(250), nullable=True)

    def __repr__(self):
        return f'<Location {self.name}>'

class ProductMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    product_id = db.Column(db.String, db.ForeignKey('product.id'), nullable=False)
    from_location = db.Column(db.String, db.ForeignKey('location.id'), nullable=True)
    to_location = db.Column(db.String, db.ForeignKey('location.id'), nullable=True)
    qty = db.Column(db.Integer, nullable=False)

    product = db.relationship('Product', foreign_keys=[product_id])
    from_loc = db.relationship('Location', foreign_keys=[from_location])
    to_loc = db.relationship('Location', foreign_keys=[to_location])

    def __repr__(self):
        return f'<Move {self.id} {self.product_id} {self.qty}>'


with app.app_context():
    db.create_all()


@app.route('/')
def index():
    total_products = Product.query.count()
    total_locations = Location.query.count()
    total_movements = ProductMovement.query.count()
    return render_template('index.html',
                           total_products=total_products,
                           total_locations=total_locations,
                           total_movements=total_movements)

# Products CRUD
@app.route('/products')
def products():
    q = request.args.get('q','').strip()
    if q:
        items = Product.query.filter(Product.name.ilike(f'%{q}%') | Product.sku.ilike(f'%{q}%')).all()
    else:
        items = Product.query.order_by(Product.name).all()
    return render_template('products.html', products=items, q=q)

@app.route('/product/add', methods=['GET','POST'])
def add_product():
    if request.method == 'POST':
        pid = request.form.get('id').strip()
        name = request.form.get('name').strip()
        sku = request.form.get('sku').strip()
        price = float(request.form.get('price') or 0)
        if not pid or not name:
            flash('ID and name required','danger')
            return redirect(url_for('add_product'))
        if Product.query.get(pid):
            flash('Product ID already exists','danger')
            return redirect(url_for('add_product'))
        p = Product(id=pid, name=name, sku=sku, price=price)
        db.session.add(p)
        db.session.commit()
        flash('Product added','success')
        return redirect(url_for('products'))
    return render_template('product_form.html', action='Add')

@app.route('/product/edit/<pid>', methods=['GET','POST'])
def edit_product(pid):
    p = Product.query.get_or_404(pid)
    if request.method == 'POST':
        p.name = request.form.get('name').strip()
        p.sku = request.form.get('sku').strip()
        p.price = float(request.form.get('price') or 0)
        db.session.commit()
        flash('Product updated','success')
        return redirect(url_for('products'))
    return render_template('product_form.html', action='Edit', product=p)

@app.route('/product/delete/<pid>', methods=['POST'])
def delete_product(pid):
    p = Product.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    flash('Product deleted','info')
    return redirect(url_for('products'))

# Locations CRUD
@app.route('/locations')
def locations():
    items = Location.query.order_by(Location.name).all()
    return render_template('locations.html', locations=items)

@app.route('/location/add', methods=['GET','POST'])
def add_location():
    if request.method == 'POST':
        lid = request.form.get('id').strip()
        name = request.form.get('name').strip()
        address = request.form.get('address').strip()
        if not lid or not name:
            flash('ID and name required','danger')
            return redirect(url_for('add_location'))
        if Location.query.get(lid):
            flash('Location ID already exists','danger')
            return redirect(url_for('add_location'))
        l = Location(id=lid, name=name, address=address)
        db.session.add(l)
        db.session.commit()
        flash('Location added','success')
        return redirect(url_for('locations'))
    return render_template('location_form.html', action='Add')

@app.route('/location/edit/<lid>', methods=['GET','POST'])
def edit_location(lid):
    l = Location.query.get_or_404(lid)
    if request.method == 'POST':
        l.name = request.form.get('name').strip()
        l.address = request.form.get('address').strip()
        db.session.commit()
        flash('Location updated','success')
        return redirect(url_for('locations'))
    return render_template('location_form.html', action='Edit', location=l)

@app.route('/location/delete/<lid>', methods=['POST'])
def delete_location(lid):
    l = Location.query.get_or_404(lid)
    db.session.delete(l)
    db.session.commit()
    flash('Location deleted','info')
    return redirect(url_for('locations'))

# Movements
@app.route('/movements')
def movements():
    moves = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).all()
    return render_template('movements.html', moves=moves)

@app.route('/movement/add', methods=['GET','POST'])
def add_movement():
    products = Product.query.order_by(Product.name).all()
    locations = Location.query.order_by(Location.name).all()
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        from_loc = request.form.get('from_location') or None
        to_loc = request.form.get('to_location') or None
        qty = int(request.form.get('qty') or 0)
        if not product_id or qty<=0:
            flash('Product and positive quantity required','danger')
            return redirect(url_for('add_movement'))
        mv = ProductMovement(product_id=product_id, from_location=from_loc, to_location=to_loc, qty=qty)
        db.session.add(mv)
        db.session.commit()
        flash('Movement recorded','success')
        return redirect(url_for('movements'))
    return render_template('movement_form.html', products=products, locations=locations)

@app.route('/movement/delete/<int:mid>', methods=['POST'])
def delete_movement(mid):
    m = ProductMovement.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    flash('Movement deleted','info')
    return redirect(url_for('movements'))

# Report: balance per product per location (only qty > 0)
@app.route('/report')
def report():
    # compute balances: for each product & location, sum(to_loc==loc qty) - sum(from_loc==loc qty)
    sql = '''
    SELECT p.id product_id, p.name product_name, l.id location_id, l.name location_name,
      IFNULL(SUM(CASE WHEN pm.to_location = l.id THEN pm.qty ELSE 0 END),0)
      - IFNULL(SUM(CASE WHEN pm.from_location = l.id THEN pm.qty ELSE 0 END),0) as balance
    FROM product p
    CROSS JOIN location l
    LEFT JOIN product_movement pm ON pm.product_id = p.id
    GROUP BY p.id, l.id
    HAVING balance > 0
    ORDER BY p.name, l.name
    '''
    res = db.session.execute(sql).fetchall()
    # map to dicts
    rows = [{'product_id': r[0], 'product_name': r[1], 'location_id': r[2], 'location_name': r[3], 'balance': int(r[4])} for r in res]
    return render_template('report.html', rows=rows)

# optional seed data for demo/testing
@app.route('/seed')
def seed():
    # only seed if no products exist
    if Product.query.count()>0:
        return "DB not empty - remove DB to reseed."
    p1 = Product(id='P001', name='Product A', sku='A100', price=10.0)
    p2 = Product(id='P002', name='Product B', sku='B200', price=15.5)
    p3 = Product(id='P003', name='Product C', sku='C300', price=7.25)
    l1 = Location(id='L001', name='Warehouse X', address='Address X')
    l2 = Location(id='L002', name='Warehouse Y', address='Address Y')
    l3 = Location(id='L003', name='Shop Z', address='Address Z')
    db.session.add_all([p1,p2,p3,l1,l2,l3])
    db.session.commit()
    # create movements
    moves = [
        ProductMovement(product_id='P001', to_location='L001', qty=50),
        ProductMovement(product_id='P002', to_location='L001', qty=30),
        ProductMovement(product_id='P001', from_location='L001', to_location='L002', qty=10),
        ProductMovement(product_id='P003', to_location='L003', qty=20),
        ProductMovement(product_id='P002', from_location='L001', to_location='L003', qty=5),
    ]
    db.session.add_all(moves)
    db.session.commit()
    return "Seeded demo data."

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)

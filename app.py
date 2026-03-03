import urllib.parse
import os
from dotenv import load_dotenv
import requests
from flask import Flask, render_template, request, redirect, session, url_for, flash, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
# Change 'default_secret_key' to something unique in your .env file
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'ayurveda_secret_2026')

# --- Database Configuration ---
db_config = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', '1234'), 
    'database': os.getenv('DB_NAME', 'ayurveda_shop')
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

# --- Shop Routes ---

@app.route('/')
def index():  # Changed from 'home' to 'index' to match your url_for('index')
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products")
        all_products = cursor.fetchall() 
        cursor.close()
        conn.close()
        
        cart = session.get('cart', {})
        cart_count = sum(cart.values()) if isinstance(cart, dict) else 0
        
        return render_template('index.html', products=all_products, cart_count=cart_count)
    except Exception as e:
        return f"Database Error: {str(e)}"

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    pid = str(product_id)
    
    cart[pid] = cart.get(pid, 0) + 1
        
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('index'))

@app.route('/cart')
def view_cart():
    cart = session.get('cart', {})
    cart_count = sum(cart.values()) if isinstance(cart, dict) else 0
    
    if not cart:
        return render_template('cart.html', products=[], total=0, cart_count=cart_count)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    ids = list(cart.keys())
    format_strings = ','.join(['%s'] * len(ids))
    cursor.execute(f"SELECT * FROM products WHERE id IN ({format_strings})", tuple(ids))
    db_products = cursor.fetchall()
    
    cart_items = []
    total = 0
    for p in db_products:
        qty = cart[str(p['id'])]
        item_total = p['price'] * qty
        total += item_total
        p['quantity'] = qty
        p['subtotal'] = item_total
        cart_items.append(p)
        
    cursor.close()
    conn.close()
    return render_template('cart.html', products=cart_items, total=total, cart_count=cart_count)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    """Show full details for a single product."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        return "Product not found.", 404

    cart = session.get('cart', {})
    cart_count = sum(cart.values()) if isinstance(cart, dict) else 0

    return render_template('product_detail.html', product=product, cart_count=cart_count)

@app.route('/update_quantity/<int:product_id>/<action>')
def update_quantity(product_id, action):
    cart = session.get('cart', {})
    pid = str(product_id)

    if pid in cart:
        if action == 'increase':
            cart[pid] += 1
        elif action == 'decrease':
            cart[pid] -= 1
            if cart[pid] <= 0:
                cart.pop(pid, None)

    session['cart'] = cart
    session.modified = True
    return redirect(url_for('view_cart'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    pid = str(product_id)
    if pid in cart:
        cart.pop(pid)
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('view_cart'))

# --- User Authentication ---

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (full_name, email, password) VALUES (%s, %s, %s)", 
                           (name, email, hashed_password))
            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('user_login'))
        except Exception:
            flash("Email already exists.", "danger")
            return redirect(url_for('signup'))
        finally:
            cursor.close()
            conn.close()
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['full_name']
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for('index'))
        else:
            flash("Invalid email or password.", "danger")
            return redirect(url_for('user_login'))
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# --- Checkout & Orders ---

@app.route('/checkout')
def checkout():
    if 'user_id' not in session:
        flash("Please login to proceed to checkout.", "warning")
        return redirect(url_for('user_login'))
        
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    ids = list(cart.keys())
    format_strings = ','.join(['%s'] * len(ids))
    cursor.execute(f"SELECT * FROM products WHERE id IN ({format_strings})", tuple(ids))
    db_products = cursor.fetchall()
    
    subtotal = sum(p['price'] * cart[str(p['id'])] for p in db_products)
    shipping_fee = 70
    grand_total = subtotal + shipping_fee
        
    cursor.close()
    conn.close()
    
    cart_count = sum(cart.values()) if isinstance(cart, dict) else 0
    
    return render_template('checkout.html', subtotal=subtotal, shipping=shipping_fee, total=grand_total, cart_count=cart_count)

@app.route('/place_order', methods=['POST'])
def place_order():
    if 'user_id' not in session:
        return redirect(url_for('user_login'))

    data = request.form
    cart = session.get('cart', {})
    
    conn = get_db_connection()
    cursor = conn.cursor()

    # Detect whether the orders table has a user_id column
    cursor.execute("SHOW COLUMNS FROM orders LIKE 'user_id'")
    has_user_id = cursor.fetchone() is not None

    if has_user_id:
        query = """INSERT INTO orders 
                   (customer_name, phone, street, taluka, district, state, pincode, total_amount, payment_method, user_id) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        params = (
            data.get('name'), data.get('phone'), data.get('street'),
            data.get('taluka'), data.get('district'), data.get('state'),
            data.get('pincode'), data.get('total_val'), data.get('payment'), session['user_id']
        )
    else:
        query = """INSERT INTO orders 
                   (customer_name, phone, street, taluka, district, state, pincode, total_amount, payment_method) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        params = (
            data.get('name'), data.get('phone'), data.get('street'),
            data.get('taluka'), data.get('district'), data.get('state'),
            data.get('pincode'), data.get('total_val'), data.get('payment')
        )

    cursor.execute(query, params)
    
    conn.commit()
    order_id = cursor.lastrowid
    cursor.close()
    conn.close()
    
    # Store some shipping context in session for later use (e.g., product detail page)
    session['district'] = data.get('district')
    session['taluka'] = data.get('taluka')
    
    session.pop('cart', None)
    flash("Order placed successfully!", "success")
    return render_template(
        'order_success.html',
        order_id=order_id,
        taluka=data.get('taluka'),
        district=data.get('district')
    )

@app.route('/profile')
def user_profile():
    if 'user_id' not in session:
        return redirect(url_for('user_login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # Use per-user orders when user_id column exists; otherwise show all orders
    cursor.execute("SHOW COLUMNS FROM orders LIKE 'user_id'")
    has_user_id = cursor.fetchone() is not None

    if has_user_id:
        cursor.execute("SELECT * FROM orders WHERE user_id = %s ORDER BY id DESC", (session['user_id'],))
    else:
        cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    user_orders = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('profile.html', orders=user_orders)

@app.route('/track_order/<int:order_id>')
def track_order(order_id):
    if 'user_id' not in session:
        return redirect(url_for('user_login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SHOW COLUMNS FROM orders LIKE 'user_id'")
    has_user_id = cursor.fetchone() is not None

    if has_user_id:
        cursor.execute("SELECT * FROM orders WHERE id = %s AND user_id = %s", (order_id, session['user_id']))
    else:
        cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
    order = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not order:
        return "Order not found.", 404
        
    return render_template('track_order.html', order=order)

# --- Informational & Consultation Pages ---

@app.route('/consultation', methods=['GET'])
def consultation():
    doshas = ['Vata', 'Pitta', 'Kapha', 'Tridoshic']
    return render_template('consultation.html', doshas=doshas)

@app.route('/book_consultation', methods=['POST'])
def book_consultation():
    """
    After the user submits the consultation form, redirect them to WhatsApp
    with a pre-filled message to the clinic number.
    """
    name = request.form.get('name')
    email = request.form.get('email')
    dosha = request.form.get('dosha')
    concerns = request.form.get('concerns')

    message = (
        f"Consultation request from {name}%0A"
        f"Email: {email}%0A"
        f"Dosha: {dosha}%0A"
        f"Concerns: {concerns}"
    )

    whatsapp_number = "7447389844"
    whatsapp_url = f"https://wa.me/{whatsapp_number}?text={message}"

    return redirect(whatsapp_url)

@app.route('/about')
def about():
    return "About ನೀರಾ_ayu Ayurveda Store"

# --- PIN Code Helper API ---

@app.route('/get_pincode_details/<pincode>')
def get_pincode_details(pincode):
    """
    Simple wrapper around Indian postal PIN code API.
    Returns JSON with district/state or an error message.
    """
    if not pincode.isdigit() or len(pincode) != 6:
        return jsonify({'success': False, 'message': 'Invalid PIN code format.'}), 400

    try:
        response = requests.get(f"https://api.postalpincode.in/pincode/{urllib.parse.quote(pincode)}", timeout=5)
        data = response.json()

        if not data or data[0].get('Status') != 'Success':
            return jsonify({'success': False, 'message': 'PIN code not found.'}), 404

        post_office = data[0].get('PostOffice', [{}])[0]
        district = post_office.get('District')
        state = post_office.get('State')

        if not district or not state:
            return jsonify({'success': False, 'message': 'Could not determine district/state for this PIN.'}), 404

        return jsonify({'success': True, 'district': district, 'state': state})
    except Exception:
        return jsonify({'success': False, 'message': 'Unable to fetch PIN details at the moment.'}), 500

# --- Admin Routes (basic placeholder implementations) ---

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        admin_user = os.getenv('ADMIN_USERNAME', 'admin')
        admin_pass = os.getenv('ADMIN_PASSWORD', 'admin123')

        if username == admin_user and password == admin_pass:
            session['is_admin'] = True
            return redirect(url_for('admin_orders'))

        flash('Invalid admin credentials.', 'danger')
        return redirect(url_for('admin_login'))

    return render_template('admin_login.html')

@app.route('/admin/orders')
def admin_orders():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
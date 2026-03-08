from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
from functools import wraps
import base64
import json
from bson.objectid import ObjectId
import cv2
import numpy as np
import random
import sqlite3
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
# NOTE: include the database name at the end of the URI (e.g. 'glowcare') so PyMongo sets mongo.db
app.config['MONGO_URI'] = 'mongodb+srv://jyothi:jyothi123@cluster0.3vskja9.mongodb.net/glowcare?retryWrites=true&w=majority&appName=Cluster0'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize PyMongo safely — don't let a DNS/config error stop the app from starting.
mongo = None
MONGO_AVAILABLE = False
try:
    mongo = PyMongo(app)
    MONGO_AVAILABLE = True
except Exception as e:
    # Log a warning and continue; routes that require MongoDB should handle absence.
    print('Warning: could not initialize MongoDB:', e)
    mongo = None
    MONGO_AVAILABLE = False

# Ensure data folder exists for SQLite
os.makedirs(os.path.join(os.path.dirname(__file__), 'data'), exist_ok=True)

# SQLite helpers
SQLITE_DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

def get_sqlite_connection():
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# SQLite user helpers (local auth fallback)
def sqlite_find_user_by_email(email):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE email=?', (email,))
    r = cur.fetchone()
    conn.close()
    if not r:
        return None
    user = dict(r)
    # convert fields
    user['id'] = user.get('id')
    user['is_admin'] = bool(user.get('is_admin'))
    if user.get('onboarding_data'):
        try:
            user['onboarding_data'] = json.loads(user['onboarding_data'])
        except Exception:
            user['onboarding_data'] = None
    if user.get('recommendations'):
        try:
            user['recommendations'] = json.loads(user['recommendations'])
        except Exception:
            user['recommendations'] = None
    return user

def sqlite_insert_user(user):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('INSERT INTO users (name, email, password, is_admin, created_at, onboarding_completed) VALUES (?,?,?,?,?,?)', (
        user.get('name'), user.get('email'), user.get('password'), int(user.get('is_admin', False)), user.get('created_at'), int(user.get('onboarding_completed', False))
    ))
    conn.commit()
    uid = cur.lastrowid
    conn.close()
    return uid

def sqlite_find_user_by_id(uid):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE id=?', (int(uid),))
    r = cur.fetchone()
    conn.close()
    if not r:
        return None
    user = dict(r)
    user['is_admin'] = bool(user.get('is_admin'))
    if user.get('onboarding_data'):
        try:
            user['onboarding_data'] = json.loads(user['onboarding_data'])
        except Exception:
            user['onboarding_data'] = None
    if user.get('recommendations'):
        try:
            user['recommendations'] = json.loads(user['recommendations'])
        except Exception:
            user['recommendations'] = None
    return user

def sqlite_update_user_onboarding(uid, onboarding_data):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('UPDATE users SET onboarding_data=?, onboarding_completed=1 WHERE id=?', (json.dumps(onboarding_data), int(uid)))
    conn.commit()
    conn.close()

def sqlite_set_recommendations(uid, recommendations):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('UPDATE users SET recommendations=? WHERE id=?', (json.dumps(recommendations), int(uid)))
    conn.commit()
    conn.close()


# SQLite orders helpers
def sqlite_insert_order(order):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('''INSERT INTO orders (user_id, product_name, name, mobile, address, quantity, payment_method, status, tracking_number, courier, placed_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)''', (
        order.get('user_id'), order.get('product_name'), order.get('name'), order.get('mobile'), order.get('address'), int(order.get('quantity', 1)), order.get('payment_method', 'COD'), order.get('status', 'Placed'), order.get('tracking_number'), order.get('courier'), order.get('placed_at')
    ))
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    return oid

def sqlite_get_orders_by_user(user_id):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM orders WHERE user_id=? ORDER BY placed_at DESC', (str(user_id),))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def sqlite_get_all_orders():
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM orders ORDER BY placed_at DESC')
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def sqlite_update_order_status(order_id, status, tracking_number=None, courier=None):
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('UPDATE orders SET status=?, tracking_number=?, courier=?, updated_at=? WHERE id=?', (status, tracking_number, courier, datetime.now().isoformat(), int(order_id)))
    conn.commit()
    conn.close()

def init_sqlite():
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL DEFAULT 0,
        category TEXT,
        image_path TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TEXT,
        updated_at TEXT
    )
    ''')
    conn.commit()

    # Ensure `updated_at` column exists for older DBs created before schema update
    cur.execute("PRAGMA table_info('products')")
    cols = [r[1] for r in cur.fetchall()]
    if 'updated_at' not in cols:
        try:
            cur.execute("ALTER TABLE products ADD COLUMN updated_at TEXT")
            conn.commit()
        except Exception:
            # If ALTER fails, ignore - the app will still function without updated_at
            pass
    # Create users table for local auth fallback
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        is_admin INTEGER DEFAULT 0,
        created_at TEXT,
        onboarding_completed INTEGER DEFAULT 0,
        onboarding_data TEXT,
        recommendations TEXT
    )
    ''')
    conn.commit()

    # Ensure users columns exist (noop if present)
    cur.execute("PRAGMA table_info('users')")
    user_cols = [r[1] for r in cur.fetchall()]
    # No ALTERs needed for this initial schema; kept for future compatibility

    conn.close()

    # Create orders table for SQLite fallback
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        product_name TEXT,
        name TEXT,
        mobile TEXT,
        address TEXT,
        quantity INTEGER DEFAULT 1,
        payment_method TEXT,
        status TEXT,
        tracking_number TEXT,
        courier TEXT,
        placed_at TEXT,
        updated_at TEXT
    )
    ''')
    conn.commit()
    conn.close()

# Initialize SQLite DB
init_sqlite()

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        try:
            user = mongo.db.users.find_one({'_id': ObjectId(session['user_id'])})
        except Exception:
            user = None
        if not user or not user.get('is_admin', False):
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Accept JSON or form-encoded data from the frontend
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict()

        # If Mongo is available, use it; otherwise use SQLite fallback
        if MONGO_AVAILABLE and mongo:
            # Check if user already exists
            existing_user = mongo.db.users.find_one({'email': data.get('email')})
            if existing_user:
                return jsonify({'success': False, 'message': 'Email already registered'}), 400

            # Create new user
            user = {
                'name': data.get('name'),
                'email': data.get('email'),
                'password': generate_password_hash(data.get('password', '')),
                'created_at': datetime.now(),
                'onboarding_completed': False
            }

            result = mongo.db.users.insert_one(user)
            session['user_id'] = str(result.inserted_id)
            return jsonify({'success': True, 'message': 'Registration successful'})
        else:
            # SQLite fallback
            if sqlite_find_user_by_email(data.get('email')):
                return jsonify({'success': False, 'message': 'Email already registered'}), 400
            user = {
                'name': data.get('name'),
                'email': data.get('email'),
                'password': generate_password_hash(data.get('password', '')),
                'is_admin': False,
                'created_at': datetime.now().isoformat(),
                'onboarding_completed': False
            }
            uid = sqlite_insert_user(user)
            session['user_id'] = str(uid)
            return jsonify({'success': True, 'message': 'Registration successful (local)'})
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Accept JSON or form-encoded data
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict()

        # Use Mongo if available, otherwise SQLite fallback
        if MONGO_AVAILABLE and mongo:
            user = mongo.db.users.find_one({'email': data.get('email')})

            if user and check_password_hash(user['password'], data.get('password', '')):
                session['user_id'] = str(user['_id'])

                # Check if onboarding is completed
                if user.get('onboarding_completed'):
                    return jsonify({'success': True, 'redirect': '/dashboard'})
                else:
                    return jsonify({'success': True, 'redirect': '/onboarding'})

            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
        else:
            user = sqlite_find_user_by_email(data.get('email'))
            if user and check_password_hash(user['password'], data.get('password', '')):
                session['user_id'] = str(user['id'])
                if user.get('onboarding_completed'):
                    return jsonify({'success': True, 'redirect': '/dashboard'})
                else:
                    return jsonify({'success': True, 'redirect': '/onboarding'})
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/onboarding', methods=['GET', 'POST'])
@login_required
def onboarding():
    if request.method == 'POST':
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict()

        # Save onboarding data
        onboarding_data = {
            'age': data.get('age'),
            'gender': data.get('gender'),
            'skin_type': data.get('skin_type'),
            'skin_concerns': data.get('skin_concerns'),
            'allergies': data.get('allergies', ''),
            'current_products': data.get('current_products', ''),
            'completed_at': datetime.now().isoformat()
        }

        if MONGO_AVAILABLE and mongo:
            mongo.db.users.update_one(
                {'_id': ObjectId(session['user_id'])},
                {
                    '$set': {
                        'onboarding_data': onboarding_data,
                        'onboarding_completed': True
                    }
                }
            )

            # Generate initial recommendations based on quiz
            recommendations = generate_recommendations(data.get('skin_type'), data.get('skin_concerns'))

            mongo.db.users.update_one(
                {'_id': ObjectId(session['user_id'])},
                {'$set': {'recommendations': recommendations}}
            )
        else:
            # SQLite fallback
            try:
                sqlite_update_user_onboarding(int(session['user_id']), onboarding_data)
            except Exception:
                pass
            recommendations = generate_recommendations(data.get('skin_type'), data.get('skin_concerns'))
            try:
                sqlite_set_recommendations(int(session['user_id']), recommendations)
            except Exception:
                pass

        return jsonify({'success': True, 'message': 'Onboarding completed'})
    
    return render_template('onboarding.html')

@app.route('/dashboard')
@login_required
def dashboard():
    if MONGO_AVAILABLE and mongo:
        user = mongo.db.users.find_one({'_id': ObjectId(session['user_id'])})
    else:
        # SQLite fallback
        user = sqlite_find_user_by_id(session['user_id'])
    
    # Get latest scan if exists
    latest_scan = None
    progress_photos = []
    if MONGO_AVAILABLE and mongo:
        latest_scan = mongo.db.scans.find_one(
            {'user_id': session['user_id']},
            sort=[('scan_date', -1)]
        )

        # Get progress photos
        progress_photos = list(mongo.db.progress.find(
            {'user_id': session['user_id']}
        ).sort('date', -1).limit(7))
    
    return render_template('dashboard.html', 
                         user=user, 
                         latest_scan=latest_scan,
                         progress_photos=progress_photos)

@app.route('/scanner')
@login_required
def scanner():
    return render_template('scanner.html')

@app.route('/analyze-skin', methods=['POST'])
@login_required
def analyze_skin():
    try:
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict()

        image_b64 = None
        if isinstance(data, dict):
            image_field = data.get('image') or data.get('photo')
            if image_field and ',' in image_field:
                image_b64 = image_field.split(',', 1)[1]
            else:
                image_b64 = image_field

        if not image_b64:
            return jsonify({'success': False, 'message': 'No image provided'}), 400

        try:
            image_bytes = base64.b64decode(image_b64)
        except Exception:
            return jsonify({'success': False, 'message': 'Invalid image data'}), 400

        # Convert to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return jsonify({'success': False, 'message': 'Could not decode image'}), 400

        # Attempt face detection and crop to face for analysis if found
        face_detected = False
        face_box = None
        try:
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
            if len(faces) > 0:
                # take the largest detected face
                faces = sorted(faces, key=lambda x: x[2] * x[3], reverse=True)
                x, y, w, h = faces[0]
                face_box = {'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h)}
                face_crop = img[y:y + h, x:x + w]
                if face_crop.size > 0:
                    img_for_analysis = face_crop
                    face_detected = True
                else:
                    img_for_analysis = img
            else:
                img_for_analysis = img
        except Exception:
            img_for_analysis = img

        # Perform basic analysis (simplified version)
        analysis = perform_skin_analysis(img_for_analysis)
        analysis['face_detected'] = face_detected
        if face_box:
            analysis['face_box'] = face_box

        # Add a simple confidence metric (based on health_score)
        analysis['confidence'] = round(analysis.get('health_score', 0), 1)

        # Save scan image
        saved_filename = save_scan_image(image_bytes)

        scan_id = None
        # Try to save scan doc to Mongo if available
        if MONGO_AVAILABLE and mongo:
            try:
                scan_doc = {
                    'user_id': session['user_id'],
                    'scan_date': datetime.now(),
                    'analysis': analysis,
                    'image_path': saved_filename,
                }
                result = mongo.db.scans.insert_one(scan_doc)
                scan_id = str(result.inserted_id)
            except Exception:
                scan_id = f"local-{int(datetime.now().timestamp())}-{random.randint(1000,9999)}"
        else:
            scan_id = f"local-{int(datetime.now().timestamp())}-{random.randint(1000,9999)}"

        # Generate product recommendations based on analysis
        recommendations = generate_scan_recommendations(analysis)
        try:
            random.shuffle(recommendations)
        except Exception:
            pass

        # Enrich recommendations with a few local/manual products from SQLite (if any)
        conn = get_sqlite_connection()
        cur = conn.cursor()
        cur.execute('SELECT id, name, price, image_path, category FROM products WHERE is_active=1 ORDER BY created_at DESC LIMIT 12')
        rows = cur.fetchall()
        local_products = []
        for r in rows:
            local_products.append({
                '_id': str(r['id']),
                'name': r['name'],
                'price': r['price'],
                'image_path': r['image_path'],
                'category': r['category'],
                'anchor': f"product-{r['id']}"
            })

        try:
            random.shuffle(local_products)
        except Exception:
            pass

        # Additionally, compute matched products based on detected issues
        matched_products = []
        categories = map_issues_to_categories(analysis.get('issues', []))
        if categories:
            placeholders = ','.join(['?'] * len(categories))
            cur.execute(f"SELECT id, name, price, image_path, category FROM products WHERE is_active=1 AND category IN ({placeholders}) ORDER BY created_at DESC LIMIT 6", categories)
            matched_rows = cur.fetchall()
            for mr in matched_rows:
                matched_products.append({
                    '_id': str(mr['id']),
                    'name': mr['name'],
                    'price': mr['price'],
                    'image_path': mr['image_path'],
                    'category': mr['category'],
                    'anchor': f"product-{mr['id']}"
                })

        try:
            random.shuffle(matched_products)
        except Exception:
            pass

        # Limit counts for UI
        recommendations = recommendations[:6]
        local_products = local_products[:6]
        matched_products = matched_products[:4]

        conn.close()

        return jsonify({
            'success': True,
            'analysis': analysis,
            'recommendations': recommendations,
            'local_products': local_products,
            'matched_products': matched_products,
            'scan_id': scan_id
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/progress', methods=['GET', 'POST'])
@login_required
def progress():
    if request.method == 'POST':
        data = request.json
        image_data = data['image'].split(',')[1]
        image_bytes = base64.b64decode(image_data)
        
        # Save progress photo
        progress_entry = {
            'user_id': session['user_id'],
            'date': datetime.now(),
            'image_path': save_progress_image(image_bytes),
            'notes': data.get('notes', '')
        }
        
        mongo.db.progress.insert_one(progress_entry)
        
        # Analyze improvement
        improvement = analyze_progress(session['user_id'])
        
        return jsonify({
            'success': True,
            'improvement': improvement
        })
    
    # GET request - show progress page
    photos = list(mongo.db.progress.find(
        {'user_id': session['user_id']}
    ).sort('date', -1))
    
    return render_template('progress.html', photos=photos)

@app.route('/products')
@login_required
def products():
    if MONGO_AVAILABLE and mongo:
        try:
            user = mongo.db.users.find_one({'_id': ObjectId(session['user_id'])})
        except Exception:
            user = None
    else:
        user = sqlite_find_user_by_id(session['user_id'])

    recommendations = []
    if user:
        recommendations = user.get('recommendations', [])

    # Load manual products from SQLite
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM products WHERE is_active=1 ORDER BY created_at DESC')
    rows = cur.fetchall()
    manual_products = []
    for r in rows:
        manual_products.append({
            '_id': str(r['id']),
            'name': r['name'],
            'description': r['description'],
            'price': r['price'],
            'category': r['category'],
            'image_path': r['image_path']
        })
    conn.close()

    return render_template('products.html', recommendations=recommendations, manual_products=manual_products)


@app.route('/products/deliver')
@login_required
def products_deliver():
    # Show delivery / tracking info for the current user
    orders = []
    if MONGO_AVAILABLE and mongo:
        orders = list(mongo.db.orders.find({'user_id': session['user_id']}).sort('placed_at', -1))
        for o in orders:
            o['_id'] = str(o['_id'])
            if 'placed_at' in o and isinstance(o['placed_at'], datetime):
                o['placed_at_str'] = o['placed_at'].strftime('%Y-%m-%d %H:%M')
            else:
                o['placed_at_str'] = ''
    else:
        rows = sqlite_get_orders_by_user(session['user_id'])
        for r in rows:
            r['_id'] = str(r['id'])
            r['placed_at_str'] = r.get('placed_at') or ''
        orders = rows

    return render_template('deliver.html', orders=orders)


@app.route('/admin/products')
@admin_required
def admin_products():
    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM products ORDER BY created_at DESC')
    rows = cur.fetchall()
    products = []
    for r in rows:
        products.append({
            '_id': str(r['id']),
            'name': r['name'],
            'description': r['description'],
            'price': r['price'],
            'category': r['category'],
            'image_path': r['image_path'],
            'is_active': bool(r['is_active']),
            'created_at': r['created_at']
        })
    conn.close()
    return render_template('admin_products.html', products=products)


@app.route('/admin/add-product', methods=['GET', 'POST'])
@admin_required
def add_product():
    if request.method == 'POST':
        try:
            name = request.form.get('name')
            description = request.form.get('description')
            price = float(request.form.get('price') or 0)
            category = request.form.get('category')

            image_file = request.files.get('image')
            image_path = None
            if image_file and image_file.filename:
                filename = f"product_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{image_file.filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                image_file.save(filepath)
                image_path = filename

            conn = get_sqlite_connection()
            cur = conn.cursor()
            cur.execute('INSERT INTO products (name, description, price, category, image_path, is_active, created_at) VALUES (?,?,?,?,?,?,?)', (
                name, description, price, category, image_path, 1, datetime.now().isoformat()
            ))
            conn.commit()
            prod_id = cur.lastrowid
            conn.close()

            return jsonify({'success': True, 'product_id': str(prod_id)})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500

    return render_template('add_product.html')


@app.route('/admin/edit-product/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    if request.method == 'POST':
        try:
            name = request.form.get('name')
            description = request.form.get('description')
            price = float(request.form.get('price') or 0)
            category = request.form.get('category')
            is_active = 1 if request.form.get('is_active') == 'on' else 0

            update_data = (name, description, price, category, is_active, datetime.now().isoformat(), product_id)
            conn = get_sqlite_connection()
            cur = conn.cursor()
            cur.execute('UPDATE products SET name=?, description=?, price=?, category=?, is_active=?, updated_at=? WHERE id=?', update_data)
            conn.commit()
            conn.close()

            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500

    conn = get_sqlite_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM products WHERE id=?', (product_id,))
    r = cur.fetchone()
    conn.close()
    if not r:
        return redirect(url_for('admin_products'))

    product = dict(r)
    product['_id'] = str(product['id'])
    return render_template('edit_product.html', product=product)


@app.route('/admin/delete-product/<int:product_id>', methods=['POST'])
@admin_required
def delete_product(product_id):
    try:
        conn = get_sqlite_connection()
        cur = conn.cursor()
        cur.execute('DELETE FROM products WHERE id=?', (product_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/place-order', methods=['POST'])
@login_required
def place_order():
    try:
        data = request.json
        # Accept JSON or form
        data = request.get_json(silent=True)
        if not data:
            data = request.form.to_dict()

        order = {
            'user_id': session['user_id'],
            'product_name': data.get('product_name'),
            'name': data.get('name'),
            'mobile': data.get('mobile'),
            'address': data.get('address'),
            'quantity': int(data.get('quantity', 1)),
            'payment_method': data.get('payment_method', 'COD'),
            'status': 'Placed',
            'tracking_number': data.get('tracking_number'),
            'courier': data.get('courier'),
            'placed_at': datetime.now()
        }

        if MONGO_AVAILABLE and mongo:
            result = mongo.db.orders.insert_one(order)
            return jsonify({'success': True, 'order_id': str(result.inserted_id)})
        else:
            # SQLite fallback
            order['placed_at'] = order['placed_at'].isoformat()
            oid = sqlite_insert_order(order)
            return jsonify({'success': True, 'order_id': str(oid)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/orders')
@login_required
def my_orders():
    orders = []
    if MONGO_AVAILABLE and mongo:
        orders = list(mongo.db.orders.find({'user_id': session['user_id']}).sort('placed_at', -1))
        # Convert ObjectId and datetime for template
        for o in orders:
            o['_id'] = str(o['_id'])
            if 'placed_at' in o and isinstance(o['placed_at'], datetime):
                o['placed_at_str'] = o['placed_at'].strftime('%Y-%m-%d %H:%M')
            else:
                o['placed_at_str'] = ''
    else:
        rows = sqlite_get_orders_by_user(session['user_id'])
        for r in rows:
            # convert placed_at string to display
            r['_id'] = str(r['id'])
            r['placed_at_str'] = r.get('placed_at') or ''
        orders = rows

    return render_template('orders.html', orders=orders)


@app.route('/create-admin')
def create_admin():
    """Development helper: create an admin user. Remove this route in production."""
    if MONGO_AVAILABLE and mongo:
        existing = mongo.db.users.find_one({'email': 'admin@glowcare.local'})
        if existing:
            return jsonify({'message': 'Admin already exists', 'admin_id': str(existing['_id'])})

        admin_user = {
            'name': 'Admin',
            'email': 'admin@glowcare.local',
            'password': generate_password_hash('admin123'),
            'is_admin': True,
            'created_at': datetime.now(),
            'onboarding_completed': True
        }
        result = mongo.db.users.insert_one(admin_user)
        return jsonify({'message': 'Admin created', 'admin_id': str(result.inserted_id)})
    else:
        # SQLite fallback
        if sqlite_find_user_by_email('admin@glowcare.local'):
            u = sqlite_find_user_by_email('admin@glowcare.local')
            return jsonify({'message': 'Admin already exists', 'admin_id': str(u['id'])})
        admin_user = {
            'name': 'Admin',
            'email': 'admin@glowcare.local',
            'password': generate_password_hash('admin123'),
            'is_admin': True,
            'created_at': datetime.now().isoformat(),
            'onboarding_completed': True
        }
        uid = sqlite_insert_user(admin_user)
        return jsonify({'message': 'Admin created', 'admin_id': str(uid)})


@app.route('/admin/orders')
@admin_required
def admin_orders():
    # Show all orders to admin; support SQLite fallback
    orders = []
    if MONGO_AVAILABLE and mongo:
        orders = list(mongo.db.orders.find().sort('placed_at', -1))
        for o in orders:
            o['_id'] = str(o['_id'])
            if 'placed_at' in o and isinstance(o['placed_at'], datetime):
                o['placed_at_str'] = o['placed_at'].strftime('%Y-%m-%d %H:%M')
            else:
                o['placed_at_str'] = ''
    else:
        orders = sqlite_get_all_orders()
        for o in orders:
            o['_id'] = str(o['id'])
            o['placed_at_str'] = o.get('placed_at') or ''

    return render_template('admin_orders.html', orders=orders)


@app.route('/admin/update-order', methods=['POST'])
@admin_required
def admin_update_order():
    data = request.get_json(silent=True)
    if not data:
        data = request.form.to_dict()

    order_id = data.get('order_id')
    status = data.get('status')
    tracking = data.get('tracking_number')
    courier = data.get('courier')

    if not order_id or not status:
        return jsonify({'success': False, 'message': 'order_id and status required'}), 400

    try:
        if MONGO_AVAILABLE and mongo:
            # Try ObjectId, but fall back to string
            try:
                oid = ObjectId(order_id)
            except Exception:
                oid = order_id
            mongo.db.orders.update_one({'_id': oid}, {'$set': {'status': status, 'tracking_number': tracking, 'courier': courier, 'updated_at': datetime.now()}})
        else:
            sqlite_update_order_status(order_id, status, tracking, courier)

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# Helper functions
def perform_skin_analysis(img):
    """Simplified skin analysis - detect issues"""
    
    # Convert to different color spaces for analysis
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    # Detect dark spots (simplified)
    _, dark_mask = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY_INV)
    dark_spots = cv2.countNonZero(dark_mask) / (img.shape[0] * img.shape[1]) * 100
    
    # Detect redness (acne/inflammation)
    lower_red = np.array([0, 50, 50])
    upper_red = np.array([10, 255, 255])
    red_mask = cv2.inRange(hsv, lower_red, upper_red)
    redness = cv2.countNonZero(red_mask) / (img.shape[0] * img.shape[1]) * 100
    
    # Texture analysis for acne
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    texture_variance = laplacian.var()
    
    # Determine issues
    issues = []
    if dark_spots > 5:
        issues.append({
            'name': 'Dark Spots',
            'severity': 'High' if dark_spots > 15 else 'Medium',
            'percentage': round(dark_spots, 2)
        })
    
    if redness > 3:
        issues.append({
            'name': 'Acne/Redness',
            'severity': 'High' if redness > 8 else 'Medium',
            'percentage': round(redness, 2)
        })
    
    if texture_variance > 500:
        issues.append({
            'name': 'Uneven Texture',
            'severity': 'Medium',
            'score': round(texture_variance, 2)
        })
    
    # Overall skin health score
    health_score = max(0, 100 - (dark_spots + redness * 2))
    
    return {
        'issues': issues,
        'health_score': round(health_score, 1),
        'skin_tone': 'Normal',
        'recommendations_needed': len(issues) > 0
    }

def generate_recommendations(skin_type, concerns):
    """Generate product recommendations based on skin type and concerns"""
    
    products = {
        'cleanser': [],
        'moisturizer': [],
        'serum': [],
        'treatment': []
    }
    
    # Cleanser recommendations
    if skin_type == 'oily':
        products['cleanser'].append({
            'name': 'Foaming Gel Cleanser',
            'brand': 'CeraVe',
            'price': '₹599',
            'description': 'Oil-free cleanser for oily skin'
        })
    elif skin_type == 'dry':
        products['cleanser'].append({
            'name': 'Hydrating Cleanser',
            'brand': 'Cetaphil',
            'price': '₹699',
            'description': 'Gentle hydrating cleanser'
        })
    else:
        products['cleanser'].append({
            'name': 'Gentle Cleanser',
            'brand': 'Neutrogena',
            'price': '₹549',
            'description': 'Suitable for all skin types'
        })
    
    # Treatment based on concerns
    if 'acne' in concerns or 'pimples' in concerns:
        products['treatment'].append({
            'name': 'Salicylic Acid Serum',
            'brand': 'The Ordinary',
            'price': '₹899',
            'description': 'Treats acne and prevents breakouts'
        })
    
    if 'pigmentation' in concerns or 'dark_spots' in concerns:
        products['serum'].append({
            'name': 'Vitamin C Serum',
            'brand': 'Minimalist',
            'price': '₹749',
            'description': 'Brightens skin and reduces pigmentation'
        })
    
    if 'dark_circles' in concerns:
        products['treatment'].append({
            'name': 'Eye Cream with Caffeine',
            'brand': 'Plum',
            'price': '₹499',
            'description': 'Reduces dark circles and puffiness'
        })
    
    # Moisturizer
    products['moisturizer'].append({
        'name': 'Daily Moisturizer SPF 30',
        'brand': 'La Roche-Posay',
        'price': '₹1299',
        'description': 'Hydrates and protects from UV'
    })
    
    return products

def generate_scan_recommendations(analysis):
    """Generate recommendations based on scan analysis"""
    
    recommendations = []
    
    for issue in analysis['issues']:
        if 'Dark Spots' in issue['name']:
            recommendations.append({
                'product': 'Niacinamide Serum',
                'brand': 'Minimalist',
                'reason': 'Reduces dark spots and evens skin tone',
                'price': '₹599'
            })
        
        if 'Acne' in issue['name']:
            recommendations.append({
                'product': 'BHA Exfoliant',
                'brand': 'Paula\'s Choice',
                'reason': 'Unclogs pores and treats acne',
                'price': '₹1899'
            })
        
        if 'Texture' in issue['name']:
            recommendations.append({
                'product': 'AHA Toner',
                'brand': 'Cosrx',
                'reason': 'Smooths texture and exfoliates',
                'price': '₹1199'
            })
    
    # Always recommend sunscreen
    recommendations.append({
        'product': 'Sunscreen SPF 50',
        'brand': 'Neutrogena',
        'reason': 'Essential protection from sun damage',
        'price': '₹499'
    })
    
    return recommendations


def map_issues_to_categories(issues):
    """Map analysis issues to product categories we might have in manual products."""
    categories = set()
    for issue in issues:
        name = issue.get('name', '').lower()
        if 'dark' in name or 'pigment' in name or 'spot' in name:
            categories.add('serum')
        if 'acne' in name or 'red' in name or 'pimple' in name:
            categories.add('treatment')
        if 'texture' in name or 'uneven' in name:
            categories.add('toner')
    if not categories:
        categories.add('moisturizer')
    return list(categories)

def save_scan_image(image_bytes):
    """Save scan image and return path"""
    filename = f"scan_{session['user_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    with open(filepath, 'wb') as f:
        f.write(image_bytes)
    
    return filename

def save_progress_image(image_bytes):
    """Save progress photo and return path"""
    filename = f"progress_{session['user_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    with open(filepath, 'wb') as f:
        f.write(image_bytes)
    
    return filename

def analyze_progress(user_id):
    """Analyze skin improvement over time"""
    
    photos = list(mongo.db.progress.find(
        {'user_id': user_id}
    ).sort('date', 1))
    
    if len(photos) < 2:
        return {
            'status': 'Not enough data',
            'message': 'Take more photos to track progress'
        }
    
    # Simple comparison (in real app, use CV to compare images)
    days_tracked = (photos[-1]['date'] - photos[0]['date']).days
    
    return {
        'status': 'Improving',
        'days_tracked': days_tracked,
        'total_photos': len(photos),
        'message': f'Keep up the great work! You\'ve been consistent for {days_tracked} days.'
    }

if __name__ == '__main__':
    app.run(debug=True)
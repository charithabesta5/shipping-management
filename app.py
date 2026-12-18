import os
import secrets
import string
from datetime import datetime

import pymysql
from dotenv import load_dotenv
from flask import (
    Flask, flash, jsonify, redirect, render_template, request, session, url_for
)
from flask_mysqldb import MySQL
from werkzeug.security import check_password_hash, generate_password_hash

pymysql.install_as_MySQLdb()
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "development-only-change-me")

# Configure these values through environment variables. See .env.example.
app.config["MYSQL_HOST"] = os.environ.get("MYSQL_HOST", "localhost")
app.config["MYSQL_USER"] = os.environ.get("MYSQL_USER", "root")
app.config["MYSQL_PASSWORD"] = os.environ.get("MYSQL_PASSWORD", "")
app.config["MYSQL_DB"] = os.environ.get("MYSQL_DB", "shipping_management")
app.config["MYSQL_CURSORCLASS"] = "DictCursor"

mysql = MySQL(app)

# Helper function to generate tracking number
def generate_tracking_number():
    return 'SHIP' + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(10))

# Home Route
@app.route('/')
def index():
    return render_template('index.html')

# User Registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        phone = request.form['phone']
        address = request.form['address']
        
        hashed_password = generate_password_hash(password)
        
        try:
            cursor = mysql.connection.cursor()
            cursor.execute(
                "INSERT INTO users (username, email, password, phone, address) VALUES (%s, %s, %s, %s, %s)",
                (username, email, hashed_password, phone, address)
            )
            mysql.connection.commit()
            cursor.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Registration failed: {str(e)}', 'danger')
            return redirect(url_for('register'))
    
    return render_template('register.html')

# User Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['user_type'] = user['user_type']
            
            if user['user_type'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('login.html')

# User Dashboard
@app.route('/user/dashboard')
def user_dashboard():
    if 'user_id' not in session or session.get('user_type') != 'user':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT * FROM shipments WHERE sender_id = %s OR receiver_id = %s ORDER BY created_at DESC",
        (session['user_id'], session['user_id'])
    )
    shipments = cursor.fetchall()
    cursor.close()
    
    return render_template('user_dashboard.html', shipments=shipments)

# Admin Dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) as total FROM shipments")
    total_shipments = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM shipments WHERE status = 'delivered'")
    delivered = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM shipments WHERE status = 'in_transit'")
    in_transit = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM shipments WHERE status = 'pending'")
    pending = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM users WHERE user_type = 'user'")
    total_users = cursor.fetchone()['total']
    
    # Get recent shipments
    cursor.execute("""
        SELECT s.*, 
               sender.username as sender_name, 
               receiver.username as receiver_name 
        FROM shipments s
        LEFT JOIN users sender ON s.sender_id = sender.user_id
        LEFT JOIN users receiver ON s.receiver_id = receiver.user_id
        ORDER BY s.created_at DESC 
        LIMIT 10
    """)
    recent_shipments = cursor.fetchall()
    
    cursor.close()
    
    stats = {
        'total_shipments': total_shipments,
        'delivered': delivered,
        'in_transit': in_transit,
        'pending': pending,
        'total_users': total_users
    }
    
    return render_template('admin_dashboard.html', stats=stats, shipments=recent_shipments)

# Create Shipment
@app.route('/shipment/create', methods=['GET', 'POST'])
def create_shipment():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        tracking_number = generate_tracking_number()
        sender_id = session['user_id']
        receiver_name = request.form['receiver_name']
        receiver_email = request.form['receiver_email']
        receiver_phone = request.form['receiver_phone']
        receiver_address = request.form['receiver_address']
        origin = request.form['origin']
        destination = request.form['destination']
        weight = request.form['weight']
        description = request.form['description']
        shipment_type = request.form['shipment_type']
        
        try:
            cursor = mysql.connection.cursor()
            cursor.execute("""
                INSERT INTO shipments 
                (tracking_number, sender_id, receiver_name, receiver_email, receiver_phone, 
                 receiver_address, origin, destination, weight, description, shipment_type, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
            """, (tracking_number, sender_id, receiver_name, receiver_email, receiver_phone,
                  receiver_address, origin, destination, weight, description, shipment_type))
            mysql.connection.commit()
            cursor.close()
            
            flash(f'Shipment created successfully! Tracking Number: {tracking_number}', 'success')
            return redirect(url_for('user_dashboard'))
        except Exception as e:
            flash(f'Failed to create shipment: {str(e)}', 'danger')
    
    return render_template('create_shipment.html')

# Track Shipment
@app.route('/track', methods=['GET', 'POST'])
def track_shipment():
    shipment = None
    tracking_history = None
    
    if request.method == 'POST':
        tracking_number = request.form['tracking_number']
        
        cursor = mysql.connection.cursor()
        cursor.execute("""
            SELECT s.*, sender.username as sender_name
            FROM shipments s
            LEFT JOIN users sender ON s.sender_id = sender.user_id
            WHERE s.tracking_number = %s
        """, (tracking_number,))
        shipment = cursor.fetchone()
        
        if shipment:
            cursor.execute("""
                SELECT * FROM tracking_history 
                WHERE shipment_id = %s 
                ORDER BY updated_at DESC
            """, (shipment['shipment_id'],))
            tracking_history = cursor.fetchall()
        
        cursor.close()
    
    return render_template('track_shipment.html', shipment=shipment, tracking_history=tracking_history)

# Admin: Manage Shipments
@app.route('/admin/shipments')
def admin_shipments():
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT s.*, 
               sender.username as sender_name,
               sender.email as sender_email
        FROM shipments s
        LEFT JOIN users sender ON s.sender_id = sender.user_id
        ORDER BY s.created_at DESC
    """)
    shipments = cursor.fetchall()
    cursor.close()
    
    return render_template('admin_shipments.html', shipments=shipments)

# Admin: Update Shipment Status
@app.route('/admin/shipment/update/<int:shipment_id>', methods=['GET', 'POST'])
def update_shipment(shipment_id):
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    if request.method == 'POST':
        status = request.form['status']
        location = request.form['location']
        remarks = request.form.get('remarks', '')
        
        # Update shipment status
        cursor.execute(
            "UPDATE shipments SET status = %s, current_location = %s WHERE shipment_id = %s",
            (status, location, shipment_id)
        )
        
        # Add to tracking history
        cursor.execute("""
            INSERT INTO tracking_history (shipment_id, status, location, remarks)
            VALUES (%s, %s, %s, %s)
        """, (shipment_id, status, location, remarks))
        
        # Update delivery date if delivered
        if status == 'delivered':
            cursor.execute(
                "UPDATE shipments SET delivery_date = NOW() WHERE shipment_id = %s",
                (shipment_id,)
            )
        
        mysql.connection.commit()
        flash('Shipment updated successfully!', 'success')
        cursor.close()
        return redirect(url_for('admin_shipments'))
    
    cursor.execute("SELECT * FROM shipments WHERE shipment_id = %s", (shipment_id,))
    shipment = cursor.fetchone()
    cursor.close()
    
    return render_template('update_shipment.html', shipment=shipment)

# Admin: Manage Users
@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cursor.fetchall()
    cursor.close()
    
    return render_template('admin_users.html', users=users)

# Admin: Delete User
@app.route('/admin/user/delete/<int:user_id>')
def delete_user(user_id):
    if 'user_id' not in session or session.get('user_type') != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    mysql.connection.commit()
    cursor.close()
    
    flash('User deleted successfully!', 'success')
    return redirect(url_for('admin_users'))

# Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'info')
    return redirect(url_for('index'))

# API Endpoint for tracking
@app.route('/api/track/<tracking_number>')
def api_track(tracking_number):
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT s.*, sender.username as sender_name
        FROM shipments s
        LEFT JOIN users sender ON s.sender_id = sender.user_id
        WHERE s.tracking_number = %s
    """, (tracking_number,))
    shipment = cursor.fetchone()
    cursor.close()
    
    if shipment:
        return jsonify({'success': True, 'data': shipment})
    else:
        return jsonify({'success': False, 'message': 'Shipment not found'})

if __name__ == '__main__':
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true", port=int(os.environ.get("PORT", "5000")))
import os
from flask import Flask, request, jsonify, send_from_directory, session
from dotenv import load_dotenv
from models import db, Transaction, User

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///expenses.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'default-dev-key')

# Security settings for session cookies
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# When deployed over HTTPS, this must be True to prevent cookie sniffing
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() in ['true', '1', 't']
# Note: SESSION_COOKIE_HTTPONLY is True by default in Flask, which is safe.

db.init_app(app)

# Ensure database tables exist
with app.app_context():
    db.create_all()

@app.route('/')
def serve_react():
    return send_from_directory('templates', 'index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    if not data or not 'email' in data or not 'password' in data:
        return jsonify({'error': 'Please provide email and password'}), 400
        
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
        
    new_user = User(email=data['email'])
    new_user.set_password(data['password'])
    db.session.add(new_user)
    db.session.commit()
    
    # Log them in automatically
    session['user_id'] = new_user.id
    return jsonify({'message': 'Registered successfully', 'user': {'id': new_user.id, 'email': new_user.email, 'currency': new_user.currency}}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    if not data or not 'email' in data or not 'password' in data:
        return jsonify({'error': 'Please provide email and password'}), 400
        
    user = User.query.filter_by(email=data['email']).first()
    if user is None or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid email or password'}), 401
        
    session['user_id'] = user.id
    return jsonify({'message': 'Logged in successfully', 'user': {'id': user.id, 'email': user.email, 'currency': user.currency}})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Logged out successfully'})

@app.route('/api/me', methods=['GET'])
def get_me():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
        
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    return jsonify({'user': {'id': user.id, 'email': user.email, 'currency': user.currency}})

@app.route('/api/user/preferences', methods=['PATCH'])
def update_preferences():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
        
    data = request.json
    if not data or 'currency' not in data:
        return jsonify({'error': 'Please provide currency'}), 400
        
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    user.currency = data['currency']
    db.session.commit()
    return jsonify({'message': 'Preferences updated', 'user': {'id': user.id, 'email': user.email, 'currency': user.currency}})

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
        
    transactions = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.date.desc()).all()
    return jsonify([t.to_dict() for t in transactions])

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401

    data = request.json
    if not data or not 'text' in data or not 'amount' in data:
        return jsonify({'error': 'Please provide text and amount'}), 400

    new_transaction = Transaction(
        text=data['text'],
        amount=float(data['amount']),
        user_id=user_id
    )
    db.session.add(new_transaction)
    db.session.commit()
    
    return jsonify(new_transaction.to_dict()), 201

@app.route('/api/transactions/<int:id>', methods=['DELETE'])
def delete_transaction(id):
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
        
    transaction = Transaction.query.get_or_404(id)
    if transaction.user_id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    db.session.delete(transaction)
    db.session.commit()
    return jsonify({'message': 'Transaction deleted'})

if __name__ == '__main__':
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() in ['true', '1', 't']
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=debug_mode)
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import hashlib
import json
import secrets
from datetime import datetime
import os
import random
import string
import re

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

DB_FILE = 'db.db'
CONFIG_FILE = 'ab.json'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        secret_words TEXT NOT NULL,
        registered_ip TEXT,
        session_token TEXT,
        created_at TEXT
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        name TEXT,
        invite_link TEXT UNIQUE,
        is_public INTEGER DEFAULT 0,
        created_by INTEGER,
        created_at TEXT,
        FOREIGN KEY(created_by) REFERENCES users(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS chat_members (
        chat_id INTEGER,
        user_id INTEGER,
        role TEXT DEFAULT 'member',
        FOREIGN KEY(chat_id) REFERENCES chats(id),
        FOREIGN KEY(user_id) REFERENCES users(id),
        PRIMARY KEY(chat_id, user_id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        user_id INTEGER,
        content TEXT NOT NULL,
        timestamp TEXT,
        FOREIGN KEY(chat_id) REFERENCES chats(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS blocked_users (
        user_id INTEGER,
        blocked_user_id INTEGER,
        blocked_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(blocked_user_id) REFERENCES users(id),
        PRIMARY KEY(user_id, blocked_user_id)
    )''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def generate_invite_link():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=12))

def validate_link(link):
    """Validate custom link: 5-64 chars, alphanumeric and underscore only"""
    if not link:
        return True
    if len(link) < 5 or len(link) > 64:
        return False
    if not re.match(r'^[a-zA-Z0-9_]+$', link):
        return False
    return True

def validate_name(name):
    """Validate name: 5-64 chars"""
    if not name:
        return False
    return 5 <= len(name) <= 64

def validate_password(password):
    """Validate password: 6-64 chars"""
    if not password:
        return False
    return 6 <= len(password) <= 64

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    secret_words = data.get('secret_words')
    ip = request.remote_addr
    
    if not all([username, password, secret_words]):
        return jsonify({'error': 'All fields required'}), 400
    
    if not validate_password(password):
        return jsonify({'error': 'Password must be 6-64 characters'}), 400
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    try:
        hashed_pw = hash_password(password)
        hashed_secret = hash_password(secret_words)
        token = secrets.token_hex(32)
        timestamp = datetime.now().isoformat()
        
        c.execute('INSERT INTO users (username, password, secret_words, registered_ip, session_token, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                  (username, hashed_pw, hashed_secret, ip, token, timestamp))
        
        user_id = c.lastrowid
        
        c.execute('INSERT INTO chats (type, name, created_by, created_at) VALUES (?, ?, ?, ?)',
                  ('favorites', 'Избранное', user_id, timestamp))
        fav_chat_id = c.lastrowid
        c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
                  (fav_chat_id, user_id, 'owner'))
        
        conn.commit()
        return jsonify({'token': token, 'user_id': user_id, 'username': username})
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username already exists'}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    secret_words = data.get('secret_words', '')
    ip = request.remote_addr
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id, password, secret_words, registered_ip, username FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Invalid credentials'}), 401
    
    user_id, stored_pw, stored_secret, reg_ip, uname = user
    hashed_pw = hash_password(password)
    
    if hashed_pw != stored_pw:
        conn.close()
        return jsonify({'error': 'Invalid credentials'}), 401
    
    if ip != reg_ip:
        if not secret_words or hash_password(secret_words) != stored_secret:
            conn.close()
            return jsonify({'error': 'Secret words required for new IP'}), 403
    
    token = secrets.token_hex(32)
    c.execute('UPDATE users SET session_token = ? WHERE id = ?', (token, user_id))
    conn.commit()
    conn.close()
    
    return jsonify({'token': token, 'user_id': user_id, 'username': uname})

@app.route('/api/users/search', methods=['GET'])
def search_users():
    token = request.headers.get('Authorization')
    query = request.args.get('q', '')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    current_user_id = user[0]
    
    c.execute('SELECT id, username FROM users WHERE username LIKE ? AND id != ? LIMIT 10',
              (f'%{query}%', current_user_id))
    
    users = [{'id': row[0], 'username': row[1]} for row in c.fetchall()]
    conn.close()
    
    return jsonify(users)

@app.route('/api/chats/private', methods=['POST'])
def create_private_chat():
    token = request.headers.get('Authorization')
    data = request.json
    other_username = data.get('username')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id, username FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id, current_username = user
    
    c.execute('SELECT id FROM users WHERE username = ?', (other_username,))
    other_user = c.fetchone()
    
    if not other_user:
        conn.close()
        return jsonify({'error': 'User not found'}), 404
    
    other_user_id = other_user[0]
    
    # Check if blocked
    c.execute('SELECT 1 FROM blocked_users WHERE user_id = ? AND blocked_user_id = ?', (user_id, other_user_id))
    if c.fetchone():
        conn.close()
        return jsonify({'error': 'You have blocked this user'}), 403
    
    c.execute('SELECT 1 FROM blocked_users WHERE user_id = ? AND blocked_user_id = ?', (other_user_id, user_id))
    if c.fetchone():
        conn.close()
        return jsonify({'error': 'This user has blocked you'}), 403
    
    c.execute('''SELECT c.id FROM chats c
                 JOIN chat_members cm1 ON c.id = cm1.chat_id
                 JOIN chat_members cm2 ON c.id = cm2.chat_id
                 WHERE c.type = 'private' 
                 AND cm1.user_id = ? AND cm2.user_id = ?''',
              (user_id, other_user_id))
    
    existing_chat = c.fetchone()
    
    if existing_chat:
        conn.close()
        return jsonify({'id': existing_chat[0], 'name': other_username, 'exists': True})
    
    timestamp = datetime.now().isoformat()
    c.execute('INSERT INTO chats (type, name, created_by, created_at) VALUES (?, ?, ?, ?)',
              ('private', other_username, user_id, timestamp))
    chat_id = c.lastrowid
    
    c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
              (chat_id, user_id, 'member'))
    c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
              (chat_id, other_user_id, 'member'))
    
    conn.commit()
    conn.close()
    
    return jsonify({'id': chat_id, 'name': other_username, 'exists': False})

@app.route('/api/chats/group', methods=['POST'])
def create_group():
    token = request.headers.get('Authorization')
    data = request.json
    name = data.get('name', '').strip()
    is_public = data.get('is_public', False)
    custom_link = data.get('custom_link', '').strip()
    
    if not validate_name(name):
        return jsonify({'error': 'Group name must be 5-64 characters'}), 400
    
    if custom_link and not validate_link(custom_link):
        return jsonify({'error': 'Link must be 5-64 characters and contain only letters, numbers, and underscores'}), 400
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    if is_public and custom_link:
        invite_link = custom_link
        c.execute('SELECT id FROM chats WHERE invite_link = ?', (invite_link,))
        if c.fetchone():
            conn.close()
            return jsonify({'error': 'This link is already taken'}), 400
    else:
        invite_link = generate_invite_link()
    
    timestamp = datetime.now().isoformat()
    
    try:
        c.execute('INSERT INTO chats (type, name, invite_link, is_public, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                  ('group', name, invite_link, 1 if is_public else 0, user_id, timestamp))
        chat_id = c.lastrowid
        
        c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
                  (chat_id, user_id, 'owner'))
        
        conn.commit()
        conn.close()
        
        return jsonify({'id': chat_id, 'name': name, 'invite_link': invite_link})
    except Exception as e:
        conn.close()
        return jsonify({'error': f'Failed to create group: {str(e)}'}), 500

@app.route('/api/chats/channel', methods=['POST'])
def create_channel():
    token = request.headers.get('Authorization')
    data = request.json
    name = data.get('name', '').strip()
    is_public = data.get('is_public', False)
    custom_link = data.get('custom_link', '').strip()
    
    if not validate_name(name):
        return jsonify({'error': 'Channel name must be 5-64 characters'}), 400
    
    if custom_link and not validate_link(custom_link):
        return jsonify({'error': 'Link must be 5-64 characters and contain only letters, numbers, and underscores'}), 400
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    if is_public and custom_link:
        invite_link = custom_link
        c.execute('SELECT id FROM chats WHERE invite_link = ?', (invite_link,))
        if c.fetchone():
            conn.close()
            return jsonify({'error': 'This link is already taken'}), 400
    else:
        invite_link = generate_invite_link()
    
    timestamp = datetime.now().isoformat()
    
    try:
        c.execute('INSERT INTO chats (type, name, invite_link, is_public, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                  ('channel', name, invite_link, 1 if is_public else 0, user_id, timestamp))
        chat_id = c.lastrowid
        
        c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
                  (chat_id, user_id, 'owner'))
        
        conn.commit()
        conn.close()
        
        return jsonify({'id': chat_id, 'name': name, 'invite_link': invite_link})
    except Exception as e:
        conn.close()
        return jsonify({'error': f'Failed to create channel: {str(e)}'}), 500

@app.route('/api/chats/join/<path:invite_link>', methods=['POST'])
def join_chat(invite_link):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('SELECT id, name, type FROM chats WHERE invite_link = ?', (invite_link,))
    chat = c.fetchone()
    
    if not chat:
        conn.close()
        return jsonify({'error': 'Chat not found'}), 404
    
    chat_id, chat_name, chat_type = chat
    
    c.execute('SELECT 1 FROM chat_members WHERE chat_id = ? AND user_id = ?', (chat_id, user_id))
    if c.fetchone():
        conn.close()
        return jsonify({'id': chat_id, 'name': chat_name, 'already_member': True})
    
    c.execute('INSERT INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
              (chat_id, user_id, 'member'))
    
    conn.commit()
    conn.close()
    
    return jsonify({'id': chat_id, 'name': chat_name, 'type': chat_type})

@app.route('/api/chats/<int:chat_id>/leave', methods=['POST'])
def leave_chat(chat_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('SELECT type, created_by FROM chats WHERE id = ?', (chat_id,))
    chat = c.fetchone()
    
    if not chat:
        conn.close()
        return jsonify({'error': 'Chat not found'}), 404
    
    chat_type, created_by = chat
    
    if chat_type == 'favorites':
        conn.close()
        return jsonify({'error': 'Cannot leave favorites'}), 400
    
    if chat_type == 'private':
        c.execute('DELETE FROM chat_members WHERE chat_id = ? AND user_id = ?', (chat_id, user_id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    
    c.execute('DELETE FROM chat_members WHERE chat_id = ? AND user_id = ?', (chat_id, user_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/chats/<int:chat_id>', methods=['DELETE'])
def delete_chat(chat_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('SELECT type FROM chats WHERE id = ?', (chat_id,))
    chat = c.fetchone()
    
    if not chat:
        conn.close()
        return jsonify({'error': 'Chat not found'}), 404
    
    chat_type = chat[0]
    
    if chat_type == 'favorites':
        conn.close()
        return jsonify({'error': 'Cannot delete favorites'}), 400
    
    if chat_type == 'private':
        c.execute('DELETE FROM chat_members WHERE chat_id = ? AND user_id = ?', (chat_id, user_id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    
    conn.close()
    return jsonify({'error': 'Can only delete private chats'}), 400

@app.route('/api/chats', methods=['GET'])
def get_chats():
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('''SELECT c.id, c.type, c.name, c.created_at, c.invite_link, c.is_public, c.created_by, cm.role
                 FROM chats c 
                 JOIN chat_members cm ON c.id = cm.chat_id 
                 WHERE cm.user_id = ?
                 ORDER BY c.created_at DESC''', (user_id,))
    
    chats = [{'id': row[0], 'type': row[1], 'name': row[2], 'created_at': row[3], 
              'invite_link': row[4], 'is_public': bool(row[5]), 'created_by': row[6], 'role': row[7]} 
              for row in c.fetchall()]
    conn.close()
    
    return jsonify(chats)

@app.route('/api/chats/<int:chat_id>/messages', methods=['GET'])
def get_messages(chat_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    c.execute('''SELECT m.id, m.content, m.timestamp, u.username, m.user_id
                 FROM messages m
                 JOIN users u ON m.user_id = u.id
                 WHERE m.chat_id = ?
                 ORDER BY m.timestamp ASC''', (chat_id,))
    
    messages = [{'id': row[0], 'content': row[1], 'timestamp': row[2], 'username': row[3], 'user_id': row[4]} 
                for row in c.fetchall()]
    conn.close()
    
    return jsonify(messages)

@app.route('/api/chats/<int:chat_id>/messages', methods=['POST'])
def send_message(chat_id):
    token = request.headers.get('Authorization')
    data = request.json
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id, username FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id, username = user
    
    c.execute('SELECT type, created_by FROM chats WHERE id = ?', (chat_id,))
    chat = c.fetchone()
    
    if not chat:
        conn.close()
        return jsonify({'error': 'Chat not found'}), 404
    
    chat_type, created_by = chat
    
    # Only owner can post in channels
    if chat_type == 'channel' and user_id != created_by:
        conn.close()
        return jsonify({'error': 'Only owner can post in channels'}), 403
    
    content = data.get('content')
    timestamp = datetime.now().isoformat()
    
    c.execute('INSERT INTO messages (chat_id, user_id, content, timestamp) VALUES (?, ?, ?, ?)',
              (chat_id, user_id, content, timestamp))
    
    # If private chat, ensure both users have it in their list
    if chat_type == 'private':
        c.execute('SELECT user_id FROM chat_members WHERE chat_id = ?', (chat_id,))
        members = [row[0] for row in c.fetchall()]
        
        if len(members) < 2:
            c.execute('SELECT name FROM chats WHERE id = ?', (chat_id,))
            other_username = c.fetchone()[0]
            
            c.execute('SELECT id FROM users WHERE username = ?', (other_username,))
            other_user = c.fetchone()
            
            if other_user:
                other_user_id = other_user[0]
                if other_user_id not in members:
                    c.execute('INSERT OR IGNORE INTO chat_members (chat_id, user_id, role) VALUES (?, ?, ?)',
                              (chat_id, other_user_id, 'member'))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/messages/<int:message_id>', methods=['DELETE'])
def delete_message(message_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('SELECT user_id, chat_id FROM messages WHERE id = ?', (message_id,))
    message = c.fetchone()
    
    if not message:
        conn.close()
        return jsonify({'error': 'Message not found'}), 404
    
    msg_user_id, chat_id = message
    
    if msg_user_id != user_id:
        c.execute('SELECT created_by FROM chats WHERE id = ?', (chat_id,))
        chat = c.fetchone()
        if not chat or chat[0] != user_id:
            conn.close()
            return jsonify({'error': 'You can only delete your own messages'}), 403
    
    c.execute('DELETE FROM messages WHERE id = ?', (message_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/users/<int:other_user_id>/block', methods=['POST'])
def block_user(other_user_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    if user_id == other_user_id:
        conn.close()
        return jsonify({'error': 'Cannot block yourself'}), 400
    
    timestamp = datetime.now().isoformat()
    
    try:
        c.execute('INSERT INTO blocked_users (user_id, blocked_user_id, blocked_at) VALUES (?, ?, ?)',
                  (user_id, other_user_id, timestamp))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'User already blocked'}), 400

@app.route('/api/users/<int:other_user_id>/unblock', methods=['POST'])
def unblock_user(other_user_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('DELETE FROM blocked_users WHERE user_id = ? AND blocked_user_id = ?', (user_id, other_user_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/chats/<int:chat_id>/info', methods=['GET'])
def get_chat_info(chat_id):
    token = request.headers.get('Authorization')
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('SELECT id FROM users WHERE session_token = ?', (token,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = user[0]
    
    c.execute('''SELECT c.type, c.created_by, cm.user_id, u.id, u.username 
                 FROM chats c
                 LEFT JOIN chat_members cm ON c.id = cm.chat_id AND cm.user_id != ?
                 LEFT JOIN users u ON cm.user_id = u.id
                 WHERE c.id = ?''', (user_id, chat_id))
    
    result = c.fetchone()
    
    if not result:
        conn.close()
        return jsonify({'error': 'Chat not found'}), 404
    
    chat_type = result[0]
    created_by = result[1]
    other_user_id = result[3]
    other_username = result[4]
    
    info = {
        'type': chat_type,
        'created_by': created_by,
        'is_owner': created_by == user_id
    }
    
    if chat_type == 'private' and other_user_id:
        c.execute('SELECT 1 FROM blocked_users WHERE user_id = ? AND blocked_user_id = ?', (user_id, other_user_id))
        is_blocked = c.fetchone() is not None
        
        info['other_user_id'] = other_user_id
        info['other_username'] = other_username
        info['is_blocked'] = is_blocked
    
    conn.close()
    return jsonify(info)

if __name__ == '__main__':
    init_db()
    if not os.path.exists(CONFIG_FILE):
        save_config({'app_name': 'FreeGram', 'version': '1.0'})
    app.run(debug=True, host='0.0.0.0', port=5000)
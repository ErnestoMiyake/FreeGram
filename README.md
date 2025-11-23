# FreeGram

A secure, feature-rich messaging application built with Flask and vanilla JavaScript. FreeGram supports private chats, groups, and channels with advanced security features.

## 🌟 Features

### Chat Types
- **⭐ Favorites** - Personal notes space (created automatically)
- **💤 Private Chats** - One-on-one conversations
- **💥 Groups** - Multi-user group discussions
- **📢 Channels** - Broadcast channels (only owner can post)

### Security
- **Password Protection** - 6-64 character passwords with SHA-256 hashing
- **Secret Words** - Required for login from new IP addresses
- **User Blocking** - Block unwanted users from contacting you
- **Session Tokens** - Secure authentication system

### Communication Features
- **Real-time Messaging** - Auto-refresh messages every 2 seconds
- **Message Management**
  - Right-click to copy any message
  - Right-click to delete your own messages
- **Chat Management**
  - Delete private chats
  - Leave groups and channels
  - Custom invite links (5-64 characters)
- **User Search** - Find and start conversations with other users

### Channel-Specific
- **Owner-only Posting** - Only channel creators can send messages
- **Read-only Access** - Members can view but not post
- **Public/Private Options** - Control channel visibility

## 📋 Requirements

- Python 3.7+
- Flask
- Flask-CORS
- SQLite3 (included with Python)

## 🚀 Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd freegram
```

2. **Install dependencies**
```bash
pip install flask flask-cors
```

3. **Run the server**
```bash
python server.py
```

4. **Open in browser**
```
http://localhost:5000
```

## 📁 Project Structure

```
freegram/
├── server.py          # Flask backend API
├── index.html         # Frontend application
├── db.db             # SQLite database (created automatically)
├── ab.json           # App configuration (created automatically)
└── README.md         # This file
```

## 🗄️ Database Schema

### Tables

**users**
- `id` - Primary key
- `username` - Unique username
- `password` - Hashed password (SHA-256)
- `secret_words` - Hashed secret words (SHA-256)
- `registered_ip` - IP address at registration
- `session_token` - Current session token
- `created_at` - Registration timestamp

**chats**
- `id` - Primary key
- `type` - Chat type (favorites/private/group/channel)
- `name` - Chat name
- `invite_link` - Unique invite link
- `is_public` - Public/private flag
- `created_by` - Creator user ID
- `created_at` - Creation timestamp

**chat_members**
- `chat_id` - Chat reference
- `user_id` - User reference
- `role` - User role (owner/member)

**messages**
- `id` - Primary key
- `chat_id` - Chat reference
- `user_id` - Sender user ID
- `content` - Message text
- `timestamp` - Send time

**blocked_users**
- `user_id` - Blocker user ID
- `blocked_user_id` - Blocked user ID
- `blocked_at` - Block timestamp

## 🔌 API Endpoints

### Authentication
- `POST /api/register` - Register new user
- `POST /api/login` - Login user

### Users
- `GET /api/users/search?q=<query>` - Search users
- `POST /api/users/<user_id>/block` - Block user
- `POST /api/users/<user_id>/unblock` - Unblock user

### Chats
- `GET /api/chats` - Get user's chats
- `POST /api/chats/private` - Create private chat
- `POST /api/chats/group` - Create group
- `POST /api/chats/channel` - Create channel
- `POST /api/chats/join/<invite_link>` - Join chat by link
- `POST /api/chats/<chat_id>/leave` - Leave chat
- `DELETE /api/chats/<chat_id>` - Delete chat (private only)
- `GET /api/chats/<chat_id>/info` - Get chat information

### Messages
- `GET /api/chats/<chat_id>/messages` - Get chat messages
- `POST /api/chats/<chat_id>/messages` - Send message
- `DELETE /api/messages/<message_id>` - Delete message

## 💡 Usage Guide

### Registration & Login
1. Click "Реєстрація" (Registration)
2. Enter username, password (6-64 chars), and secret words
3. Password and secret words are hashed for security
4. Secret words required for login from new IP addresses

### Creating Chats

**Private Chat:**
1. Click "💤 Чат"
2. Search for username
3. Click on user to create chat

**Group:**
1. Click "💥 Група"
2. Enter group name (5-64 characters)
3. Optional: Make public and set custom link (5-64 chars, alphanumeric + underscore)
4. Share invite link with others

**Channel:**
1. Click "📢 Канал"
2. Enter channel name (5-64 characters)
3. Optional: Make public and set custom link
4. Only you can post; others can only view

### Joining Chats
1. Click "🔗 Приєднатись"
2. Paste invite link
3. Click "Приєднатись"

### Message Actions
- **Right-click on message** → Context menu
  - 📋 Copy message text
  - 🗑️ Delete (own messages only)

### Chat Actions
- **Right-click on chat header** → Context menu
  - 🚫 Block/Unblock user (private chats)
  - 🗑️ Delete chat (private chats)
  - 🚪 Leave chat (groups/channels)

## 🔒 Security Features

### Password Security
- Minimum 6 characters, maximum 64 characters
- SHA-256 hashing
- Never stored in plain text

### IP Protection
- Secret words required for login from new IP
- Prevents unauthorized access even with password

### User Privacy
- Block unwanted users
- Blocked users cannot create chats with you
- Private chats can be deleted

### Channel Permissions
- Only channel owner can post messages
- Members have read-only access
- Prevents spam and maintains content control

## 🎨 UI Features

### Dark Theme
- Modern dark color scheme
- Blue accent color (#5b9bd5)
- Comfortable for extended use

### Context Menus
- Right-click context menus
- Intuitive actions
- Danger actions highlighted in red

### Visual Indicators
- Character counters with color coding
  - Red: Below minimum (< 5)
  - Orange: Near maximum (> 54)
  - Gray: Normal range
- "Тільки перегляд" badge for read-only channels
- Active chat highlighting

### Responsive Design
- Two-column layout (sidebar + chat area)
- Scrollable message history
- Auto-scroll to newest messages

## 🛠️ Configuration

### Server Settings
Edit `server.py` to change:
- Host: Default `0.0.0.0` (all interfaces)
- Port: Default `5000`
- Debug mode: Default `True`

### Database
- SQLite database: `db.db`
- Automatic table creation on first run
- No manual setup required

## 🐛 Troubleshooting

### "Connection Error"
- Ensure `server.py` is running
- Check firewall settings
- Verify port 5000 is available

### "Unauthorized" Errors
- Clear browser local storage
- Re-login to get new token
- Check if secret words are correct for new IP

### Messages Not Appearing
- Check if you're a member of the chat
- For channels, ensure you have join permission
- Refresh the page

### Cannot Send Messages in Channel
- Only channel owner can post
- Verify you created the channel
- Check for "Тільки перегляд" indicator

## 📝 Development

### Adding New Features
1. Update database schema in `init_db()`
2. Add API endpoint in `server.py`
3. Update frontend in `index.html`
4. Test all user flows

### Code Structure
- **Backend**: Flask REST API with SQLite
- **Frontend**: Vanilla JavaScript (no frameworks)
- **Styling**: Custom CSS with dark theme
- **Authentication**: Token-based sessions

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 🔮 Future Enhancements

Potential features for future versions:
- File sharing (images, documents)
- Voice messages
- Video calls
- End-to-end encryption
- Mobile app versions
- Message editing
- Message reactions
- User profiles with avatars
- Online status indicators
- Typing indicators
- Message search
- Chat archiving
- Admin controls for groups
- Message forwarding
- Multi-device sync

## 📞 Support

For issues, questions, or suggestions:
1. Check existing documentation
2. Review troubleshooting section
3. Open an issue on GitHub
4. Contact the development team

## ⚠️ Important Notes

- **Backup**: Regularly backup `db.db` file
- **Security**: Change default settings for production
- **Privacy**: Users are responsible for shared content
- **IP Tracking**: Used only for security (new IP detection)
- **Data Retention**: Messages stored indefinitely until deleted

---
readme.md - by Claude AI
**Version:** 1.0  
**Last Updated:** 2024  
**Built with:** Flask, SQLite, JavaScript, HTML5, CSS3

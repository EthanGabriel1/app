# MedTech Quest 🎮⚕️

**A Gamified RPG Board Reviewer for Medical Technology Students**

MedTech Quest is an innovative mobile application that transforms medical education into an engaging RPG gaming experience. Students answer medical questions to battle enemies, earn XP, level up, and compete on the leaderboard!

---

## 🎯 Features

### 🔐 Authentication System
- **JWT-based authentication** with secure token management
- **User registration** with email and password
- **Profile avatars** - Upload and update profile pictures (base64 format)
- Automatic token persistence using AsyncStorage

### 🎮 RPG Battle System
- **Turn-based gameplay** similar to Bookworm Adventures
- **Split-screen battle interface**:
  - Top: Battle arena with player and enemy sprites
  - Bottom: Question card with multiple-choice answers
- **Dynamic HP system**: HP persists between battles
- **Animated battle effects**: Screen shake and flash animations
- **Real-time damage calculation**:
  - Correct answers: Damage the enemy
  - Wrong answers: Damage the player
- **10 questions per battle** from selected subject

### 📚 Educational Content
- **5 Medical Technology Subjects**:
  - Hematology
  - Clinical Chemistry
  - Microbiology
  - Immunology
  - Clinical Microscopy
- **50 realistic medical questions** (10 per subject)
- Questions cover real-world medical technology concepts

### 📊 Progression System
- **XP-based leveling**: Progressive XP requirements
  - Level 1 → 2: 100 XP
  - Level 2 → 3: 200 XP
  - Level 3 → 4: 300 XP (scales progressively)
- **HP Persistence**: Your health carries over between battles
- **Level badges and stats tracking**

### 🏆 Leaderboard
- **Top 10 players** ranked by total XP
- **Visual rank badges**: Gold, Silver, Bronze for top 3
- Display player avatars, levels, and XP
- Pull-to-refresh functionality

### 👤 User Profile
- View and edit profile information
- **Avatar management**: Upload new profile pictures
- **Statistics dashboard**:
  - Total XP earned
  - Current HP/Max HP
  - Current level and progress to next level
- Logout functionality

---

## 🏗️ Technical Architecture

### Backend (FastAPI + MongoDB)

**Technology Stack:**
- FastAPI (Python) - High-performance async web framework
- MongoDB with Motor - Async MongoDB driver
- JWT Authentication with `python-jose` and `bcrypt`
- Pydantic for data validation

**Key API Endpoints:**
```
POST   /api/register          - User registration
POST   /api/login             - User login
GET    /api/me                - Get current user
PUT    /api/profile           - Update user profile
GET    /api/subjects          - List all subjects
POST   /api/battle/start      - Start a new battle (get 10 questions)
POST   /api/battle/answer     - Submit and validate answer
POST   /api/battle/end        - End battle, update XP and level
POST   /api/battle/update-hp  - Update player HP during battle
GET    /api/leaderboard       - Get top 10 players
POST   /api/seed-data         - Seed database with sample questions
```

**Database Collections:**
- `users` - User accounts, stats, HP, XP, levels
- `subjects` - Medical technology subjects
- `questions` - Question bank with correct answers
- `battles` - Battle history and results

### Frontend (React Native + Expo)

**Technology Stack:**
- React Native with Expo SDK 54
- Expo Router for file-based navigation
- TypeScript for type safety
- Zustand for state management
- Axios for API communication
- AsyncStorage for local data persistence

**Key Libraries:**
- `@expo/vector-icons` - Icon library
- `expo-image-picker` - Avatar upload
- `expo-linear-gradient` - Gradient backgrounds
- `react-native-safe-area-context` - Safe area handling
- `zustand` - Lightweight state management

**Screen Structure:**
```
app/
├── _layout.tsx               # Root layout with GluestackUI provider
├── index.tsx                 # Initial routing screen
├── auth/
│   ├── login.tsx            # Login screen
│   └── register.tsx         # Registration screen
├── (tabs)/
│   ├── _layout.tsx          # Tab navigation layout
│   ├── home.tsx             # Home screen with subjects
│   ├── leaderboard.tsx      # Leaderboard screen
│   └── profile.tsx          # User profile screen
└── battle/
    └── [id].tsx             # Battle screen (dynamic route)
```

---

## 🚀 Getting Started

### Prerequisites
- Node.js (v16+)
- Python (3.11+)
- MongoDB running on localhost:27017
- Yarn package manager

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd /app/backend
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set environment variables** (`.env` file):
   ```
   MONGO_URL=mongodb://localhost:27017
   DB_NAME=medtech_quest
   SECRET_KEY=your-secret-key-change-in-production
   ```

4. **Start the server:**
   ```bash
   uvicorn server:app --reload --host 0.0.0.0 --port 8001
   ```

5. **Seed the database:**
   ```bash
   curl -X POST http://localhost:8001/api/seed-data
   ```

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd /app/frontend
   ```

2. **Install dependencies:**
   ```bash
   yarn install
   ```

3. **Start Expo:**
   ```bash
   yarn start
   ```

4. **Run on device:**
   - Scan QR code with Expo Go app (iOS/Android)
   - Or press `w` to open in web browser

---

## 🎯 How to Play

1. **Register an Account**
   - Provide name, email, and password
   - Optionally upload a profile avatar

2. **Choose a Subject**
   - Select from 5 medical technology subjects
   - Each subject has 10 unique questions

3. **Battle!**
   - Answer multiple-choice questions
   - Correct answers damage the enemy (10 HP)
   - Wrong answers damage you (10 HP)
   - Battle until one reaches 0 HP

4. **Level Up!**
   - Earn XP for completed battles
   - Progress through levels
   - Compete on the leaderboard

5. **Manage HP**
   - Your HP persists between battles
   - Strategic planning required!

---

## 📱 App Screenshots

### Key Features:
- **Medical-themed color scheme**: Maroon (#8B0000) and Gold (#FFD700)
- **Intuitive navigation**: Tab-based navigation for easy access
- **Smooth animations**: Battle animations and transitions
- **Mobile-first design**: Optimized for touch interactions
- **Dark battle mode**: Immersive battle experience with dark background

---

## 🧪 Testing

### Backend Testing
Test all endpoints using curl or Postman:

```bash
# Register a user
curl -X POST http://localhost:8001/api/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@medtech.com","password":"test123","name":"Test Student"}'

# Login
curl -X POST http://localhost:8001/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@medtech.com","password":"test123"}'

# Get subjects
curl http://localhost:8001/api/subjects

# Start battle (requires auth token)
curl -X POST http://localhost:8001/api/battle/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subjectId":"SUBJECT_ID"}'
```

### Frontend Testing
1. Test registration and login flows
2. Navigate through all tabs
3. Select a subject and start a battle
4. Answer questions and verify HP updates
5. Complete a battle and check XP/level updates
6. View leaderboard
7. Update profile avatar

---

## 🎮 Game Mechanics

### HP System
- **Starting HP**: 100
- **Damage per question**: 10 HP
- **HP Persistence**: Your HP carries over between battles
- **Strategy**: Manage your HP carefully - you can't battle with 0 HP!

### XP and Leveling
- **XP per battle**: Based on questions answered (10 XP per question)
- **Level progression**: Each level requires more XP
  - Level 1: 0 XP
  - Level 2: 100 XP
  - Level 3: 300 XP (100 + 200)
  - Level 4: 600 XP (100 + 200 + 300)
  - Formula: Sum of (100 * level) for each level

### Battle Outcomes
- **Victory**: Defeat the enemy (reduce their HP to 0)
- **Defeat**: Your HP reaches 0
- **Rewards**: XP earned based on questions answered
- **Progress**: Stats updated in real-time

---

## 🔮 Future Enhancements

### Planned Features:
- [ ] Admin panel for adding/editing questions
- [ ] More subjects and question categories
- [ ] HP regeneration items or power-ups
- [ ] Daily challenges and quests
- [ ] Multiplayer battles
- [ ] Achievement system
- [ ] Study mode (practice without HP loss)
- [ ] Question difficulty levels
- [ ] Animated sprite characters
- [ ] Sound effects and background music

---

## 🛠️ Development

### Project Structure
```
/app
├── backend/
│   ├── server.py           # FastAPI application
│   ├── requirements.txt    # Python dependencies
│   └── .env               # Environment variables
├── frontend/
│   ├── app/               # Expo app screens
│   ├── services/          # API service layer
│   ├── store/             # Zustand state management
│   ├── config/            # Configuration files
│   └── package.json       # Node dependencies
└── README.md
```

### Key Design Decisions
- **Base64 for images**: Ensures cross-platform compatibility
- **HP Persistence**: Adds strategic depth to gameplay
- **Progressive XP**: Keeps players engaged with increasing challenges
- **JWT tokens**: Secure, stateless authentication
- **Expo Router**: Modern, file-based navigation
- **Zustand**: Lightweight state management vs Redux

---

## 📄 License

This project is created for educational purposes.

---

## 🤝 Contributing

This is a capstone project for Medical Technology students. Contributions, suggestions, and feedback are welcome!

---

## 📧 Support

For questions or issues, please refer to the documentation or testing protocols in `/app/test_result.md`.

---

**Happy Learning! Study hard, play harder! 🎮⚕️**

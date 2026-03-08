# GlowCare - Smart Skincare App 🌟

A Flask-based web application that uses AI to analyze skin conditions and recommend personalized skincare products.

## 📋 Table of Contents
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation Guide](#installation-guide)
- [Running the Project](#running-the-project)
- [Accessing the Application](#accessing-the-application)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)

---

## ✨ Features

- **User Authentication**: Secure registration and login system
- **Onboarding Quiz**: 4-step personalized skin profile creation
- **AI Skin Scanner**: Real-time facial analysis detecting acne, dark spots, pigmentation
- **Progress Tracking**: Daily photo tracking to monitor skin improvement
- **Product Recommendations**: AI-powered suggestions based on skin type and concerns
- **Dashboard**: Comprehensive view of skin health and recommendations

---

## 🛠 Tech Stack

- **Backend**: Python Flask
- **Database**: MongoDB
- **Frontend**: HTML, Tailwind CSS, JavaScript
- **AI/CV**: OpenCV, NumPy
- **Authentication**: Flask Sessions, Werkzeug Security

---

## 📦 Prerequisites

Before starting, ensure you have the following installed:

1. **Python 3.8 or higher**
   - Check: `python --version` or `python3 --version`
   - Download: [https://www.python.org/downloads/](https://www.python.org/downloads/)

2. **MongoDB**
   - Download: [https://www.mongodb.com/try/download/community](https://www.mongodb.com/try/download/community)

3. **Git** (Optional, for cloning)
   - Download: [https://git-scm.com/downloads](https://git-scm.com/downloads)

4. **Webcam** (Required for skin scanning feature)

---

## 🚀 Installation Guide

### Step 1: Install MongoDB

#### **Windows:**
1. Download MongoDB Community Server from [https://www.mongodb.com/try/download/community](https://www.mongodb.com/try/download/community)
2. Run the installer (.msi file)
3. Choose "Complete" installation
4. Install MongoDB as a Service (check the option)
5. Install MongoDB Compass (optional, but helpful for viewing database)
6. MongoDB will start automatically as a service

**To verify MongoDB is running:**
```bash
# Open Command Prompt and run:
mongosh
# or
mongo
```

#### **Mac:**
```bash
# Install Homebrew if not installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install MongoDB
brew tap mongodb/brew
brew install mongodb-community

# Start MongoDB
brew services start mongodb-community

# Verify MongoDB is running
mongosh
```

#### **Linux (Ubuntu/Debian):**
```bash
# Import MongoDB public GPG key
wget -qO - https://www.mongodb.org/static/pgp/server-6.0.asc | sudo apt-key add -

# Create list file for MongoDB
echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/ubuntu focal/mongodb-org/6.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-6.0.list

# Update package database
sudo apt-get update

# Install MongoDB
sudo apt-get install -y mongodb-org

# Start MongoDB
sudo systemctl start mongod

# Enable MongoDB to start on boot
sudo systemctl enable mongod

# Verify MongoDB is running
sudo systemctl status mongod
```

---

### Step 2: Download/Setup Project Files

#### **Option A: Download Files Manually**
1. Create a new folder on your laptop: `glowcare`
2. Copy all project files into this folder with the following structure:

```
glowcare/
├── app.py
├── requirements.txt
├── README.md
├── static/
│   └── uploads/
└── templates/
    ├── index.html
    ├── register.html
    ├── login.html
    ├── onboarding.html
    ├── dashboard.html
    ├── scanner.html
    ├── progress.html
    └── products.html
```

#### **Option B: Clone from Git (if available)**
```bash
git clone <your-repository-url>
cd glowcare
```

---

### Step 3: Create Folder Structure

If you're setting up manually, create the necessary folders:

```bash
# Navigate to project directory
cd glowcare

# Create folders
mkdir static
mkdir static/uploads
mkdir templates

# On Windows (Command Prompt):
mkdir static
mkdir static\uploads
mkdir templates
```

---

### Step 4: Create Virtual Environment

#### **Windows:**
```bash
# Open Command Prompt in the glowcare folder
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# You should see (venv) at the beginning of your command prompt
```

#### **Mac/Linux:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# You should see (venv) at the beginning of your terminal prompt
```

---

### Step 5: Install Python Dependencies

With virtual environment activated:

```bash
# Install all required packages
pip install -r requirements.txt

# If you get an error, try:
pip install --upgrade pip
pip install -r requirements.txt
```

**What gets installed:**
- Flask (web framework)
- Flask-PyMongo (MongoDB integration)
- PyMongo (MongoDB driver)
- Werkzeug (security utilities)
- OpenCV (image processing)
- NumPy (numerical operations)
- Pillow (image handling)

---

### Step 6: Configure Application (Optional)

Open `app.py` in a text editor and update if needed:

```python
# Line 10-12 in app.py
app.config['SECRET_KEY'] = 'your-secret-key-change-this'  # Change for production
app.config['MONGO_URI'] = 'mongodb://localhost:27017/glowcare'
```

For development, the default settings work fine!

---

## 🎮 Running the Project

### Step 1: Ensure MongoDB is Running

#### **Windows:**
MongoDB should be running automatically as a service. To verify:
```bash
# Open Command Prompt
mongosh
# If it connects, MongoDB is running!
# Type 'exit' to close
```

If not running:
```bash
# Start MongoDB service
net start MongoDB
```

#### **Mac:**
```bash
# Check if MongoDB is running
brew services list

# If not running, start it
brew services start mongodb-community
```

#### **Linux:**
```bash
# Check status
sudo systemctl status mongod

# If not running, start it
sudo systemctl start mongod
```

---

### Step 2: Activate Virtual Environment

Every time you work on the project, activate the virtual environment first:

#### **Windows:**
```bash
cd glowcare
venv\Scripts\activate
```

#### **Mac/Linux:**
```bash
cd glowcare
source venv/bin/activate
```

You should see `(venv)` at the start of your command line.

---

### Step 3: Run the Flask Application

```bash
python app.py
```

**You should see output like:**
```
 * Serving Flask app 'app'
 * Debug mode: on
WARNING: This is a development server. Do not use it in a production deployment.
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

✅ **Success!** Your application is now running!

---

## 🌐 Accessing the Application

### Step 1: Open Your Web Browser

Use any modern web browser:
- Google Chrome (Recommended)
- Firefox
- Microsoft Edge
- Safari

### Step 2: Navigate to the Application

**Type one of these URLs in your browser:**

```
http://127.0.0.1:5000
```
or
```
http://localhost:5000
```

Both URLs point to the same local server.

---

## 🎯 Using the Application

### 1. **Landing Page** (`http://127.0.0.1:5000/`)
- View app features and information
- Click "Download App" buttons or navigation links

### 2. **Register** (`http://127.0.0.1:5000/register`)
- Create a new account
- Enter name, email, and password
- Click "Create Account"

### 3. **Login** (`http://127.0.0.1:5000/login`)
- Enter your email and password
- Click "Sign In"

### 4. **Onboarding Quiz** (First-time login)
- **Step 1**: Enter age and gender
- **Step 2**: Select skin type (with instructions)
- **Step 3**: Choose skin concerns
- **Step 4**: Add allergies and current products
- Get instant product recommendations!

### 5. **Dashboard** (`http://127.0.0.1:5000/dashboard`)
- View your skin profile
- See latest scan results
- Access quick actions
- View progress summary

### 6. **AI Scanner** (`http://127.0.0.1:5000/scanner`)
- Click "Start Camera"
- Allow camera permissions
- Capture your face photo
- Click "Analyze Skin"
- View results and recommendations

### 7. **Progress Tracker** (`http://127.0.0.1:5000/progress`)
- Take daily photos
- Add notes about skin condition
- View timeline of improvements

### 8. **Products** (`http://127.0.0.1:5000/products`)
- View personalized recommendations
- See morning and night routines
- Browse products by category

---

## 📱 Testing the Application

### Test User Flow:
1. **Register**: Create account → john@example.com / password123
2. **Complete Onboarding**: Answer all 4 steps
3. **Take a Scan**: Use webcam to capture face
4. **View Results**: See AI analysis and health score
5. **Track Progress**: Add daily photo with notes
6. **Check Products**: View recommendations

---

## 🔧 Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'flask'"
**Solution:**
```bash
# Make sure virtual environment is activated
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate

# Reinstall requirements
pip install -r requirements.txt
```

---

### Problem: "Connection refused" or "Can't connect to MongoDB"
**Solution:**
```bash
# Windows:
net start MongoDB

# Mac:
brew services start mongodb-community

# Linux:
sudo systemctl start mongod

# Verify MongoDB is running
mongosh
```

---

### Problem: Camera not working in scanner
**Solution:**
1. Ensure browser has camera permissions
2. Use **HTTPS** or **localhost** (camera requires secure context)
3. Close other applications using the camera
4. Try a different browser (Chrome recommended)
5. Check browser console (F12) for error messages

---

### Problem: "Address already in use" (Port 5000 taken)
**Solution:**
```bash
# Option 1: Kill the process using port 5000
# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID_NUMBER> /F

# Mac/Linux:
lsof -ti:5000 | xargs kill -9

# Option 2: Change port in app.py
# Add at the end of app.py:
if __name__ == '__main__':
    app.run(debug=True, port=5001)
```

---

### Problem: Images not saving
**Solution:**
```bash
# Ensure uploads folder exists
mkdir -p static/uploads

# Check folder permissions
# Windows: Right-click folder → Properties → Security
# Mac/Linux:
chmod 755 static/uploads
```

---

### Problem: "No module named 'cv2'"
**Solution:**
```bash
pip install opencv-python
```

---

## 🛑 Stopping the Application

1. **In the terminal where Flask is running**, press:
   ```
   CTRL + C
   ```

2. **Deactivate virtual environment:**
   ```bash
   deactivate
   ```

---

## 🔄 Running on a New Laptop

If you're moving the project to a new laptop:

### Step 1: Copy Project Files
Copy the entire `glowcare` folder to the new laptop

### Step 2: Don't Copy `venv` folder
The virtual environment is system-specific. Create a new one.

### Step 3: Follow Installation Guide
1. Install Python (if not installed)
2. Install MongoDB
3. Navigate to project folder
4. Create new virtual environment: `python -m venv venv`
5. Activate virtual environment
6. Install dependencies: `pip install -r requirements.txt`
7. Run: `python app.py`

---

## 📊 Database Management

### View Database (MongoDB Compass)
1. Open MongoDB Compass
2. Connect to: `mongodb://localhost:27017`
3. View `glowcare` database
4. See collections: `users`, `scans`, `progress`

### Reset Database (if needed)
```bash
mongosh
use glowcare
db.dropDatabase()
exit
```

---

## 🔐 Security Notes

⚠️ **For Production Deployment:**

1. Change `SECRET_KEY` to a strong random value
2. Use environment variables for sensitive data
3. Enable HTTPS
4. Add rate limiting
5. Implement CSRF protection
6. Use strong password requirements
7. Add input validation
8. Set up proper backup system

---

## 📞 Support

For questions or issues:
- Check the Troubleshooting section
- Review Flask documentation: [https://flask.palletsprojects.com/](https://flask.palletsprojects.com/)
- MongoDB documentation: [https://www.mongodb.com/docs/](https://www.mongodb.com/docs/)

---

## 📄 License

© 2025 GlowCare by Team MakeSkilled. All rights reserved.

---

## 🎉 Quick Start Checklist

- [ ] Python 3.8+ installed
- [ ] MongoDB installed and running
- [ ] Project files in `glowcare` folder
- [ ] Virtual environment created
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] `static/uploads/` folder exists
- [ ] All HTML templates in `templates/` folder
- [ ] Run `python app.py`
- [ ] Open browser to `http://127.0.0.1:5000`
- [ ] Register and test the application

**Congratulations! You're ready to Glow! ✨**
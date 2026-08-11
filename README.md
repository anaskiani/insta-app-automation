# 📱 Instagram Android Automation Bot (BlueStacks)

A robust, intelligent Instagram automation bot designed for Android Emulators (such as **BlueStacks 5**, **Nox**, or **LDPlayer**) using `uiautomator2` and `adbutils`.

---

## ✨ Features

- 🔍 **Target Profile Discovery**: Automatically navigates, searches, and opens any public Instagram profile.
- 👤 **Follow & Story Interaction**: Checks follow status and automatically watches/likes active stories.
- 🖼️ **Post & Reel Automation**:
  - Automatically iterates through profile grid items (posts, carousels, reels).
  - Likes posts and reels reliably via native UI selectors and coordinate fallbacks.
  - Generates varied, positive, human-like comments with randomized typing cadence.
- ⏱️ **Flexible Runtime Duration**:
  - Choose run duration in **Minutes** or **Hours** (e.g. `45 minutes`, `1.5 hours`, `2 hours`).
  - Adaptive Anti-Ban Interval: Automatically takes 2-minute pauses after every 10 minutes of active work for extended sessions.
- 🖥️ **Dual User Interface**:
  - **GUI Configuration Window**: A popup window allowing easy selection of username, duration, and time unit (Minutes/Hours).
  - **Command-Line Interface (CLI)**: Full support for scripting and terminal execution.
- 📝 **Live Logging & Analytics**:
  - Real-time logging of all terminal output to `automation.log` with full UTF-8 emoji support.
  - Granular post-by-post performance metrics recorded to `timings.csv`.
- 🔌 **Smart Emulator Connection**:
  - Automatically detects connected BlueStacks ADB instances (handles multiple endpoint duplicates like `127.0.0.1:5555` and `emulator-5554` seamlessly).

---

## 📋 Prerequisites

1. **Python 3.9+** (Tested on Python 3.10 – 3.14)
2. **BlueStacks 5** (or any Android Emulator)
   - Enable **Android Debug Bridge (ADB)** in BlueStacks:
     - Open BlueStacks **Settings** ⚙️ ➔ **Advanced** ➔ Enable **Android Debug Bridge (ADB)**.
   - Install and log into the **Instagram** app inside BlueStacks.

---

## 🚀 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <YOUR_REPOSITORY_URL>
   cd "Week 4"
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify Emulator Connection:**
   Ensure BlueStacks is running, then run:
   ```bash
   adb devices
   ```

---

## 🎮 How to Run

### Option 1: Interactive GUI Mode (Default)
Run the script without arguments to open the setup window:
```bash
python refectored.py
```
A configuration dialog will appear:
1. Enter the target Instagram username (e.g. `ishowspeed`, `neymarjr`).
2. Enter the run duration (e.g. `45` or `2`).
3. Select **Minutes** or **Hours**.
4. Click **Start Bot ▶** (or press `Enter`).

---

### Option 2: Command Line (CLI) Mode
You can bypass the GUI by passing arguments directly in the terminal:

```bash
# Run for 45 minutes on @ishowspeed
python refectored.py ishowspeed 45 minutes

# Run for 2 hours on @neymarjr
python refectored.py neymarjr 2 hours

# Shorthand time formats:
python refectored.py cristiano 1.5h
python refectored.py leomessi 30m
```

---

## 📊 Logs & Metrics

During execution, the bot generates two tracking files in the project root:

| File | Description |
| :--- | :--- |
| **`automation.log`** | Comprehensive log of all terminal outputs, actions, search statuses, and errors with session start timestamps. |
| **`timings.csv`** | CSV tracking post index, item type (Post/Reel), open time, like time, comment typing time, UI return latency, and total duration. |

---

## 📦 Packaging to Standalone `.exe` (Source Code Protection)

To distribute this bot as a standalone Windows executable (`.exe`) without sharing or exposing your Python source code:

### Recommended: Obfuscation + Executable (PyArmor + PyInstaller)

1. **Install packaging tools:**
   ```bash
   pip install pyarmor pyinstaller
   ```

2. **Obfuscate/Encrypt the Python source code:**
   ```bash
   pyarmor gen --output dist_obfuscated refectored.py
   ```

3. **Compile into a standalone `.exe`:**
   ```bash
   pyinstaller --noconfirm --onedir --name "InstagramBot" --collect-all uiautomator2 --collect-all adbutils dist_obfuscated/refectored.py
   ```

4. The standalone application will be built in `dist/InstagramBot/`. You can zip and share this folder with end-users without giving them the source code.

---

## 🛡️ Disclaimer

This automation tool is designed for educational and productivity purposes. Automated interactions on social media should comply with platform terms of service. Use reasonable intervals and avoid aggressive bot behavior.

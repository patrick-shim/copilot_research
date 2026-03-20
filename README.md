# 🤖 M365 Copilot Research Agent Helper

Automatically run research tasks using Microsoft 365 Copilot's Research Agent. This tool can run once or schedule daily research sessions.

**Author:** patrickshim@microsoft.com  
**Purpose:** Demonstration and educational use only

---

## ⚠️ Disclaimer

This tool is provided **as-is for demonstration purposes only** and is not intended for critical, production, or enterprise use. It is an experimental automation tool created to showcase M365 Copilot Research Agent capabilities. Use at your own discretion and risk. No warranties, guarantees, or support are provided.

---

## 🌍 Language Support

This tool supports **multiple languages** for M365 Copilot interface:
- 🇰🇷 **Korean** (한국어)
- 🇺🇸 **English**
- 🇨🇳 **Chinese Simplified** (简体中文)
- 🇯🇵 **Japanese** (日本語)

The script automatically detects and works with M365 Copilot in any of these languages. No configuration needed!

---

## 📋 What You Need

Before starting, make sure you have:

1. **Windows Computer** (Windows 10 or 11)
2. **Microsoft Edge Browser** (already installed on Windows)
3. **Microsoft 365 Account** with Copilot access
4. **Python 3.10 or newer** ([Download here](https://www.python.org/downloads/))

---

## 🚀 Step-by-Step Setup

### Step 1: Install Python

1. Go to [python.org/downloads](https://www.python.org/downloads/)
2. Download Python (version 3.10 or newer)
3. **IMPORTANT**: During installation, check the box that says **"Add Python to PATH"**
4. Click "Install Now"
5. Wait for installation to complete

**How to verify Python is installed:**
- Press `Windows Key + R`
- Type `cmd` and press Enter
- Type `python --version` and press Enter
- You should see something like `Python 3.12.0`

---

### Step 2: Download This Project

**Option A: Using Git (if you have it)**
```bash
git clone https://github.com/YOUR_USERNAME/copilot-research-agent-helper.git
cd copilot-research-agent-helper
```

**Option B: Download ZIP**
1. Click the green "Code" button on GitHub
2. Click "Download ZIP"
3. Extract the ZIP file to a folder (e.g., `C:\Projects\copilot-research-agent-helper`)
4. Remember this folder location!

---

### Step 3: Install Required Software

1. Open **Command Prompt**:
   - Press `Windows Key + R`
   - Type `cmd` and press Enter

2. Navigate to your project folder:
   ```bash
   cd C:\Users\YOUR_USERNAME\Projects\copilot-research-agent-helper
   ```
   *(Replace with your actual folder path)*

3. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```

4. Activate the virtual environment:
   ```bash
   .venv\Scripts\activate
   ```
   *(You should see `(.venv)` appear at the start of your command line)*

5. Install required packages:
   ```bash
   pip install playwright
   ```

6. Install Playwright browsers:
   ```bash
   playwright install chromium
   ```

---

### Step 4: Customize Your Research Topics

1. Open the file `research_topic.conf` in Notepad
2. You'll see a list of research topics (one per line)
3. **Edit the topics** to match what you want to research:
   ```
   Latest trends in artificial intelligence 2025
   Cloud computing security best practices
   Digital transformation in healthcare
   ```
4. Save the file

**Tips:**
- One topic per line
- Lines starting with `#` are ignored (use for comments)
- Be specific with your topics for better results

---

### Step 5: First Time Login

1. Make sure Microsoft Edge is closed
2. Run the tool for the first time:
   ```bash
   python copilot_research.py
   ```

3. Edge will open automatically
4. **Log into your Microsoft 365 account** if prompted
5. Go back to the Command Prompt and press **Enter**
6. The tool will now run your first research session!

---

## 💡 How to Use

### Run Research Once (Right Now)

Open Command Prompt in your project folder and run:

```bash
python copilot_research.py
```

This will:
- Pick a random topic from your `research_topic.conf` file
- Open Edge and connect to M365 Copilot
- Run the research automatically
- Show you the results in Edge

---

### Run Research with a Specific Topic

```bash
python copilot_research.py --topic "Your specific research topic here"
```

Example:
```bash
python copilot_research.py --topic "Latest cybersecurity threats in 2025"
```

---

### Schedule Daily Research (Automatic)

To run research automatically every day at 9:00 AM:

```bash
python copilot_research.py --schedule
```

To run at a different time (e.g., 8:30 AM):

```bash
python copilot_research.py --schedule --time 08:30
```

**To stop the scheduler:**
- Press `Ctrl + C` in the Command Prompt window

---

### Debug Mode (Save Screenshots)

If something goes wrong, run with debug mode to save screenshots:

```bash
python copilot_research.py --debug
```

Screenshots will be saved in the `screenshots` folder.

---

## 📁 What's in This Project

```
copilot-research-agent-helper/
├── copilot_research.py      # Main program
├── research_topic.conf       # Your research topics (edit this!)
├── copilot_research.bat      # Quick launcher for Windows
├── copilot_research.log      # Activity log (auto-created)
├── screenshots/              # Debug screenshots (auto-created)
└── README.md                 # This file
```

---

## 🔧 Troubleshooting

### Problem: "Python is not recognized"
**Solution:** Python is not in your PATH. Reinstall Python and check "Add Python to PATH" during installation.

---

### Problem: "Could not find chat input"
**Solution:** 
1. Make sure you're logged into M365 Copilot in Edge
2. Try running with `--debug` to see screenshots
3. Check that you have access to the Research Agent in Copilot

---

### Problem: Edge closes immediately
**Solution:** 
1. Close all Edge windows manually
2. Run the script again
3. The script will relaunch Edge with the correct settings

---

### Problem: "No topics loaded"
**Solution:** 
1. Make sure `research_topic.conf` exists in the same folder
2. Check that the file has at least one non-empty line
3. Lines starting with `#` are ignored

---

### Problem: Script times out
**Solution:** 
- Research can take 3-5 minutes for complex topics
- Check Edge window - the research might still be running
- Try with a simpler topic first

---

## 🎯 Quick Start Checklist

- [ ] Python 3.10+ installed with PATH enabled
- [ ] Project downloaded and extracted
- [ ] Virtual environment created (`.venv` folder exists)
- [ ] Playwright installed (`pip install playwright`)
- [ ] Playwright browsers installed (`playwright install chromium`)
- [ ] `research_topic.conf` edited with your topics
- [ ] Logged into M365 in Edge (first run)
- [ ] Test run successful (`python copilot_research.py`)

---

## 📝 Advanced: Run on Startup (Windows)

To run research automatically when Windows starts:

1. Press `Windows Key + R`
2. Type `shell:startup` and press Enter
3. Create a new text file called `run_copilot_research.bat`
4. Edit it with Notepad and add:
   ```batch
   @echo off
   cd /d C:\Users\YOUR_USERNAME\Projects\copilot-research-agent-helper
   call .venv\Scripts\activate.bat
   python copilot_research.py --schedule
   ```
5. Save and close
6. This will run the scheduler every time you start Windows

---

## 🤝 Support

If you encounter issues:

1. Check the `copilot_research.log` file for error messages
2. Run with `--debug` flag to capture screenshots
3. Make sure Edge and M365 Copilot are working normally in your browser
4. Verify you have access to the Research Agent in M365 Copilot

---

## 📄 License

MIT License - Feel free to use and modify!

---

## 🎉 You're All Set!

Run your first research session:
```bash
python copilot_research.py
```

Happy researching! 🚀

# 📱 WhatsApp Bulk Messenger Pro

A comprehensive, modern desktop application for sending bulk WhatsApp messages
with full campaign management, media attachments, and real-time monitoring.

---

## 📁 Project Structure

```
WA_Bulk_Messenger/
├── main.py                   ← Entry point
├── requirements.txt          ← Python dependencies
├── wa_messenger.spec         ← PyInstaller build config
├── core/
│   ├── campaign_manager.py   ← Threading, pause/resume/stop
│   ├── data_handler.py       ← Excel / CSV loading (pandas)
│   └── whatsapp_sender.py    ← Selenium / WhatsApp Web automation
├── ui/
│   └── main_window.py        ← Full CustomTkinter GUI
└── utils/
    └── helpers.py            ← Phone cleaning, path utilities
```

---

## ⚙️ Setup & Installation

### Step 1 — Prerequisites
- **Python 3.11+** — https://www.python.org/downloads/
- **Google Chrome** — https://www.google.com/chrome/ (must be installed)
- **VS Code** (recommended) — https://code.visualstudio.com/

### Step 2 — Create a virtual environment
```bash
cd WA_Bulk_Messenger
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Run the application
```bash
python main.py
```

---

## 🚀 How to Use

### 1. Import Data
- Click **Import Data** in the sidebar.
- Click **Browse File** → select your `.xlsx`, `.xls`, or `.csv` file.
- Click **Load & Parse**. Statistics and a 50-row preview will appear.
- Choose the column that contains phone numbers from the dropdown.

> **Phone format:** The app accepts any format — `0300-1234567`,
> `+923001234567`, `923001234567`. Country code is prepended automatically.

### 2. Compose Message
- Click **Compose Message**.
- Type your message in the text area.
- Use `{column_name}` for personalisation — e.g. `Hi {name}, your order is ready!`
- Optionally attach an image, video, or document with **Browse Media**.

### 3. Configure Campaign Settings
- Click **Campaign Settings**.
- Set your **Base Delay** (seconds between messages) — recommend ≥ 10 s.
- Set **Random Variance** (e.g. `5` → each delay is ± 5 s for human-like behavior).
- Set **Batch Size** and **Batch Break** for longer pauses between batches.
- Set the **Default Country Code** (e.g. `92` for Pakistan, `91` for India).
- Click **🌐 Launch Browser & Login** — Chrome opens with WhatsApp Web.
- Scan the QR code on your phone. Wait for the "Login confirmed" log message.

### 4. Start Campaign
- Click **▶ Start Campaign**.
- The app switches to **Live Monitor** automatically.
- Watch real-time sent/failed/skipped counters and the live activity log.
- Use **⏸ Pause** / **▶ Resume** to temporarily halt sending.
- Use **⏹ Stop** to abort the campaign.

---

## 🔨 Build to Windows .exe

```bash
# Make sure you are in the project root with venv activated
pip install pyinstaller

# Option A — Folder build (recommended for Selenium apps)
pyinstaller wa_messenger.spec

# Option B — Single-file build (slower to start, but one file)
pyinstaller --noconfirm --onefile --windowed ^
    --name "WA_Bulk_Messenger" ^
    --collect-all customtkinter ^
    --hidden-import selenium ^
    --hidden-import webdriver_manager ^
    --hidden-import pandas ^
    --hidden-import openpyxl ^
    main.py
```

The compiled output is placed in:
- **Option A:** `dist/WA_Bulk_Messenger/WA_Bulk_Messenger.exe`
- **Option B:** `dist/WA_Bulk_Messenger.exe`

> **Tip:** Copy the entire `dist/WA_Bulk_Messenger/` folder to share.
> The `chrome_profile/` directory (auto-created on first run) stores
> your WhatsApp session so you only scan the QR code once.

---

## ❓ Troubleshooting

| Problem | Solution |
|---|---|
| `ChromeDriver` error on launch | The app auto-downloads the correct ChromeDriver via `webdriver-manager`. Ensure you have an internet connection on first run. |
| QR code keeps reappearing | Delete the `chrome_profile/` folder and re-scan. |
| Messages not sending | WhatsApp may have changed their web-app DOM. Update the CSS selectors in `core/whatsapp_sender.py` → `SEL` dict. |
| App crashes on large files | Ensure you have ≥ 4 GB RAM free. The pandas loader reads all columns as strings for efficiency. |
| `ModuleNotFoundError` after building | Add the missing module to `hiddenimports` in `wa_messenger.spec` and rebuild. |

---

## ⚠️ Disclaimer

This tool automates a browser to interact with WhatsApp Web. Use responsibly:
- Always comply with WhatsApp's Terms of Service.
- Do **not** use this for spam. Only message people who have consented.
- Use reasonable delays (≥ 10 s) to avoid account restrictions.
- The developers assume no responsibility for account bans or misuse.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `customtkinter` | Modern dark-mode GUI |
| `pandas` | Fast Excel / CSV processing |
| `openpyxl` / `xlrd` | Excel file engines |
| `selenium` | Browser automation |
| `webdriver-manager` | Auto-downloads ChromeDriver |
| `Pillow` | Image support for CustomTkinter |
| `pyinstaller` | Compiles to `.exe` |

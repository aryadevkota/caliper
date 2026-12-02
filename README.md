> **Caliper 2 technical migration:** React/TypeScript + FastAPI. See [migration, run and deployment instructions](docs/MIGRATION.md) for the current frontend, agent events, testing and limitations. The original material below is retained as project history.

# Caliper: The Sewing & Calibration Atelier

<div align="center">
  <img src="assets/Logo/Caliper%20Logo.svg" alt="Caliper Logo" width="380"/>
  <p><strong>An AI sewing companion, from pattern to stitch</strong></p>
  <p>
    <em>CIS 4394 Final Term Project</em><br>
    <strong>Arya Devkota</strong> · Georgia State University · Fall 2026
  </p>
  <p>
    <span style="display:inline-block; background:#BFD7EA; color:#1F435B; padding:3px 12px; border-radius:12px; font-weight:700; font-size:12px;">50 SEWING MACHINES</span>
    <span style="display:inline-block; background:#CDE3D0; color:#2F5734; padding:3px 12px; border-radius:12px; font-weight:700; font-size:12px;">FABRIC &amp; NEEDLE SAFETY</span>
    <span style="display:inline-block; background:#FAD2E1; color:#3D1E28; padding:3px 12px; border-radius:12px; font-weight:700; font-size:12px;">ATELIER COMPANION</span>
  </p>
</div>

---

## 🌸 Overview: The Sewing & Calibration Atelier

Caliper turns sewing machine setup from trial-and-error guesswork into a calm, tactile studio experience. Inspired by vintage haberdasheries and neighborhood tailor shops, Caliper pairs real sewing mechanics and needle safety checks with a warm, hand-crafted web interface.

### What Caliper Helps With

- **50 Popular Sewing Machines:** Knows the dial ranges, bobbin styles, needle systems, and presser feet for 50 models across Brother, Singer, Janome, Juki, Baby Lock, and Bernette.
- **Fabric-Specific Dial Settings:** Recommends upper thread tension (tailored to each machine's exact dial scale), stitch length, stitch width, needle gauge, and presser foot based on your fabric's weight and stretch.
- **Gentle Safety Checks:** Catches risky pairings before you sew—like using a fine 70/10 needle on heavy 14oz denim, or a thick needle on delicate silk chiffon.
- **Focused, Predictable Reasoning:** Keeps every calibration clear and concise within a 6-step limit, with an inspectable reasoning drawer if you want to see how it arrived at an answer.
- **A Tactile Workbench Interface:** Built with FastAPI, Uvicorn, and vanilla JavaScript, featuring interactive rotating dials, spiral-bound notebook chat, fabric swatch presets, and subtle mechanical dial clicks via the Web Audio API.
- **Flexible Ways to Run:** Works offline out of the box with a built-in deterministic engine, or connects to Google Gemini 2.5 Flash or local Ollama (`llama3.1:latest`, `qwen2.5:0.5b`).

---

## 🚀 Quick Start: Launch Caliper

### Option 1: 1-Click Launch from .zip (Easiest for Local Testing)

If you downloaded the project .zip from GitHub or Canvas:
1. Extract the .zip folder on your computer.
2. Double-click the launcher for your system:
   - **Windows:** [`START_HERE_WINDOWS.bat`](START_HERE_WINDOWS.bat)
   - **macOS:** [`START_HERE_MAC.command`](START_HERE_MAC.command)
3. The script sets up a local `.venv`, installs `requirements.txt`, starts the server, and opens your browser to: 👉 **http://127.0.0.1:7860**

> [!TIP]
> **macOS Gatekeeper / .zip Note:**  
> If macOS blocks double-clicking `START_HERE_MAC.command` after extracting a .zip, open Terminal inside the extracted folder and run:
> ```bash
> bash START_HERE_MAC.command
> ```

---

### Option 2: Deploy Online on Render (Free Tier)

You can host Caliper online on Render's Free Tier ($0) using the included [`render.yaml`](render.yaml) Blueprint:
1. Push or fork this repository on GitHub.
2. In the [Render Dashboard](https://dashboard.render.com/), click **New +** → **Blueprint**.
3. Select your repository. Render reads `render.yaml`, sets up the Python web service (`caliper-atelier`), installs `requirements.txt`, and checks `/api/machines`.
4. Paste your `GEMINI_API_KEY` when prompted.

---

### Option 3: Manual Developer Setup (Git Clone)

```bash
# Clone the repository
git clone https://github.com/aryadevkota/caliper.git
cd caliper

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the web app
python app.py
```

Open your browser to **http://127.0.0.1:7860**.  
*(To test on another device on your Wi-Fi: `LAN=1 python app.py`)*

---

### 🔑 Offline & Model Options

- **Works With No API Key:** Caliper includes a built-in deterministic rule-based fallback that computes tension curves, stitch settings, and safety checks completely offline.
- **Google Gemini 2.5 Flash:** Choose *Google Gemini 2.5 Flash* in the UI and paste your key into the **`Key:`** field (or set `GEMINI_API_KEY` in `.env` / Render).
- **Local Ollama:** Choose *Local Ollama (llama3.1)* or *Local Ollama (qwen2.5)* if you have Ollama running locally.

---

### 3. Run from the Command Line (CLI)

You can also test Caliper directly in your terminal:

```bash
# Stretch Jersey Calibration on Brother SM3701
python caliper_cli.py "Brother SM3701, polyester spandex jersey knit 200 GSM 50% stretch, side seam"

# Bird-Nesting Defect Troubleshooting on Singer 4423
python caliper_cli.py --defect "Severe bird-nesting and looping on underside of fabric on Singer 4423"

# Safety Check (Fine needle on 14oz denim)
python caliper_cli.py --safety "14oz heavy denim flat-felled seam with 70/10 needle on Brother SM3701"

# Silk Chiffon Rolled Hem on Janome HD1000
python caliper_cli.py "Janome HD1000, silk chiffon 45 GSM rolled hem"
```

---

### 4. Run the Automated Test Suite (56 Tests)

```bash
python3 -m unittest discover -s tests -v
```

All 56 tests covering machine specs, calibration math, multi-turn conversation history, and safety guardrails run in about 0.05 seconds.

---

### 5. Run the pass^k (k = 3) Evaluation Harness

```bash
python3 evals/run_passk_eval.py
```

The restored harness runs three trials per case and writes a provider-specific JSON report. The original 14-case/42-trial spreadsheet is retained as historical evidence.

---

## 🏗️ Project Structure

```
caliper/
├── README.md
├── FIGMA_HANDOFF.md
├── evals/
│   └── run_passk_eval.py
├── app.py                                       # FastAPI Web Server & API Routes (Port 7860)
├── caliper_cli.py                               # Command-Line Interface
├── caliper_eval_results.xlsx                    # Pass^k Evaluation Results (3 Sheets, 42 Trials)
├── render.yaml                                  # Render Cloud Deployment Blueprint
├── Procfile                                     # Cloud Start Command
├── START_HERE_MAC.command                       # 1-Click macOS Launcher
├── START_HERE_WINDOWS.bat                       # 1-Click Windows Launcher
├── requirements.txt                             # Production Dependencies
├── requirements-dev.txt                         # Local Testing Dependencies
├── caliper_sewing_machines_hardware_specs.xlsx  # 50 Sewing Machine Specifications
├── assets/                                      # App Screenshots, Preview Images & Logo
│   └── Logo/                                    # Official Caliper Brand Logo (.svg & .png)
├── caliper/                                     # Core Agent & Sewing Mechanics
│   ├── __init__.py                              # Public Exports
│   ├── hardware_db.py                           # 50-Machine Lookup & Fuzzy Matcher
│   ├── mechanics.py                             # Tension Physics, Diagnostics & Safety Rules
│   ├── guardrails.py                            # Input/Output & Scope Guardrails
│   ├── tools.py                                 # 7 Agent Tools & Schemas (Ollama / Gemini)
│   ├── agent.py                                 # ReAct Loop (MAX_STEPS=6) & Memory Handling
│   ├── studio.py                                # Pattern drafting, fabric and yardage tools
│   └── ui_helpers.py                            # SVG Dials & HTML Helpers
├── static/
│   ├── atelier_assets/                          # Consolidated Brand, Catalog & UI Assets
│   │   ├── brand/                               # Background & Emblems
│   │   ├── catalog/                             # Hero Machine, Gauge & Spec Icons
│   │   ├── dials/                               # Rotary Dial Bezels & Wheels
│   │   ├── folders/                             # Tab & Drawer Graphics
│   │   ├── fonts/                               # 6 Brand Web Fonts (.otf / .ttf)
│   │   ├── icons/                               # Haberdashery Accent SVGs
│   │   └── swatches/                            # Fabric Swatch SVGs
│   ├── css/style.css                            # Atelier Design System & Styling
│   ├── js/workspace.js                          # Interactive agent workspace
│   └── js/app.js                                # Dial Physics, Web Audio & API Calls
├── templates/
│   └── index.html                               # Main Atelier Web Page
└── tests/
    ├── test_mechanics.py                        # Hardware, Physics & Defect Unit Tests
    ├── test_agent.py                            # Agent, Tool & Guardrail Integration Tests
    ├── test_conversational_upgrades.py          # Multi-Turn Context & Clarification Tests
    ├── test_studio.py                           # Pattern and workspace tests
    └── test_guardrails_hardened.py              # Prompt Injection & Input Hardening Tests
```

---

## 🛠️ The 7 Agent Tools

| Tool | What It Does | Inputs | Outputs |
| :--- | :--- | :--- | :--- |
| **`lookup_sewing_machine_specs`** | Looks up dial ranges, hook type, bobbin, and needle system for a machine | Machine brand or model (e.g. Brother SM3701, Singer 4423, Janome HD1000) | Tension range, default tension, needle system, feed dogs, max speed |
| **`calculate_fabric_calibration`** | Computes upper tension, stitch dimensions, needle, and presser foot | Fabric name, GSM weight, stretch %, seam type, machine model | Upper tension setting, stitch length (mm), stitch width (mm), needle gauge, presser foot |
| **`diagnose_stitch_defect`** | Identifies common stitch issues and how to fix them | Symptom (bird-nesting, skipped stitches, puckering, needle breakage) | Root causes, tension adjustments, bobbin & threading checks |
| **`verify_safety_constraints`** | Checks whether a needle and fabric pairing is safe to sew | Needle EU size, fabric GSM weight, fabric type | Safety status (`SAFE`, `WARNING`, `CRITICAL`), risk note, safer needle suggestion |
| **`lookup_fabric`** | Fabric reference | Fabric name | Material guidance |
| **`draft_pattern`** | Circle skirt drafting | Measurements and allowances | Pattern geometry |
| **`estimate_yardage`** | Fabric estimation | Piece dimensions and fabric width | Fabric requirements |

---

## 📊 Sewing Machine Dataset

Caliper reads directly from `caliper_sewing_machines_hardware_specs.xlsx`, which includes:
- **Brands:** Brother, Singer, Janome, Juki, Baby Lock, and Bernette.
- **Machine Types:** Mechanical, Mechanical Heavy Duty, Computerized, and Semi-Industrial Tailoring.
- **Dial Scales:** Dial (0–9), Dial (1–8), Dial (1–9), and Automatic Electronic.
- **Bobbin Systems:** Top Drop-in (Class 15/SA156), Front-Loading Oscillating Shuttle, Rotary Horizontal, and Industrial Class L.
- **Hardware Details:** Needle size limits, presser foot pressure adjustment, feed dogs, drop feed support, and thread cutters.

---

## 📄 Links & Deliverables

- **Current Hosted App:** https://caliper-atelier.onrender.com/
- **GitHub Repository:** [https://github.com/aryadevkota/caliper](https://github.com/aryadevkota/caliper)


## Functional refactor / Figma handoff

See [FIGMA_HANDOFF.md](FIGMA_HANDOFF.md) for the frontend integration contract and manual smoke tests. This refactor adds local fabric lookup, circle skirt drafting, conservative yardage estimation, proposal approval and swatch feedback without changing the existing CSS. The restored evaluation harness measures tool selection and stopping behavior; the original spreadsheet is historical evidence, not a regenerated report.

```bash
python -m unittest discover -s tests -v
python evals/run_passk_eval.py --provider deterministic --k 3 --output deterministic-results.json
# Set GEMINI_API_KEY securely in the environment before the next command.
python evals/run_passk_eval.py --provider gemini --k 3 --output gemini-results.json
```

No new hosting dependencies are required. Keep `GEMINI_API_KEY` in Render environment variables, not in Git. The model tests do not count a deterministic fallback as a successful Gemini execution. Review the JSON results and test physically before relying on the sewing guidance.


## Core Experiences

- **Ask Caliper:** Central conversational sewing agent.
- **Machine Setup:** Interactive dials and setup approval.
- **Stitch Doctor:** Troubleshooting and swatch feedback.
- **Pattern Drafter:** Quarter, half and full circle skirts.
- **Swatchbook:** Eight local fabric profiles.
- **Fabric Yardage:** Conservative material estimates.

## Current Verification

- Python unit tests: 56/56 passed.
- JavaScript syntax checks: passed.
- Deterministic evaluation: 11 cases, 33 trials.
- Deterministic pass@1: 100%.
- Deterministic pass^3: 100%.
- Local application startup: passed.
- Live Gemini evaluation: pending.

Deterministic results do not establish LLM reliability
or physical sewing accuracy.

See FIGMA_HANDOFF.md for frontend redesign requirements.

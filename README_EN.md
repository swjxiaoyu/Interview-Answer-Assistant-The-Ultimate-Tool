[中文](README.md) | [English](README_EN.md)

# Interview Magic · 面试神秘大法

> By Kirishima Sawa

A Windows desktop exam/interview assistant: **select a region on screen, capture it with one click, let a vision model transcribe the question, and a thinking model produce the answer.** Supports mainstream LLM providers, free combination of multiple configs, light/dark themes, Chinese/English UI, global hotkeys, and local history.

## Screenshots

Main window (light theme):

![Light theme](docs/images/main_light.png)

Main window (dark theme):

![Dark theme](docs/images/main_dark.png)

Model settings window:

![Model settings](docs/images/settings.png)

History window:

![History](docs/images/history.png)

Region selection:

![Region selection](docs/images/region.png)

> Note: screenshots above are illustrative; actual appearance may vary.

## Features

- **Screen region selection**: draw a box on the full screen → drag inside to move → drag edges to resize → lock it. The locked region never interferes with other programs, and you can re-edit it anytime via "Modify Region"
- **One-click Q&A**: screenshot → vision model transcription → thinking model answer, executed in a background thread so the UI stays responsive, cancellable anytime
- **Display toggles**: only the final answer is shown by default; you can toggle "Show Vision Transcript" and "Show Thinking" (e.g., DeepSeek reasoning) on the fly
- **Multiple model configs**: OpenAI / Claude / DeepSeek / Kimi / Zhipu / Qwen / ERNIE / Doubao / Groq / SiliconFlow / Ollama presets, just fill in your API Key
- **Independent vision & thinking selection**: two dropdowns on the main window, e.g., vision = Kimi, thinking = DeepSeek
- **Custom frameless window**: self-drawn title bar (drag to move, double-click to maximize, minimize/maximize/close buttons), rounded corners on Windows 11
- **Light/dark themes + Chinese/English**: one-click switching, your choice is remembered
- **Global hotkeys**: customizable for "Capture & Answer" and "Edit Region"; leave empty to disable
- **History**: every answer is archived automatically (with screenshot); view, copy, delete, and clear
- **Always on top**: keep the window above other apps

## Quick Start

### Use the packaged version (recommended)

The packaged output is in the `gggg!` folder — run `InterviewMagic.exe` inside it:

```powershell
E:\my_proj\gggg!\InterviewMagic.exe
```

On first launch, `config.json` (with all provider presets; fill in your API Keys), `history.db` (history) and the `screenshots` folder are created next to the exe. **The whole folder can be copied to another Windows PC and run directly** — all data follows the exe.

### Run from source

```powershell
cd <your project folder>
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

## Usage

### 1. Configure models

Click "Settings…" on the title bar or the main window:

- The left side is the config list; the right side edits the selected config: name, provider preset, Base URL, vision model, thinking model, API Key, temperature
- Provider presets pre-fill the Base URL and common model names; model names are freely editable (always check the provider's official docs after updates)
- Use "New Config", "Duplicate", "Delete", "Save Changes" to manage multiple configs
- Global hotkeys for "Capture & Answer" and "Edit Region" are recorded at the bottom of the settings window (click the field and press the combination; leave empty to disable)

### 2. Choose vision / thinking models

The main window has two dropdowns at the top:

- **Vision Model**: transcribes the screenshot into text
- **Thinking Model**: answers based on the transcription

Each dropdown can pick any config independently — e.g., Moonshot Kimi for vision and DeepSeek for thinking.

### 3. Region selection & Q&A

1. Click "Select Region", draw a box on screen, and lock it
2. Click "Capture & Answer" and watch the status bar: "Vision model transcribing…" → "Thinking model answering…" → "Done"
3. The output box shows the [Answer] by default; toggle "Show Vision Transcript" / "Show Thinking" anytime
4. "Cancel" aborts the in-flight request

### 4. Other features

- **Pin**: the "Pin" button on the title bar keeps the window on top
- **Theme / Language**: "Dark / Light" switches the theme, "EN / 中" switches the language
- **History**: the "History" button opens the archive; copy answers, delete one, or clear all
- **Clear / Copy**: clear the output box, or copy the answer with one click

## Data & Privacy

- Screenshots and conversations are sent only to the model API endpoints you configured — no third-party relay
- API Keys are stored in plain text in the local `config.json` (gitignored — never commit it)
- History is stored in the local `history.db`; screenshots are archived in `screenshots/history`
- In the packaged version, all data lives next to the exe — nothing is written to system directories

## Tech Stack

- Python 3.10 + venv
- PySide6 6.8.2 (Qt6 / Fusion style, QSS light & dark themes)
- requests (model APIs), pynput (global hotkeys)
- SQLite (history), PyInstaller (packaging)

## Project Structure

```text
my_proj
├─ main.py                    # entry point
├─ app
│  ├─ core
│  │  ├─ config.py            # config management (config.json)
│  │  ├─ providers.py         # provider presets
│  │  ├─ api_client.py        # OpenAI-compatible / Anthropic clients
│  │  ├─ pipeline.py          # background Q&A pipeline
│  │  ├─ screenshot.py        # region screenshot
│  │  ├─ history.py           # history (SQLite)
│  │  ├─ hotkey.py            # global hotkeys
│  │  ├─ i18n.py              # Chinese / English
│  │  └─ paths.py             # data directories (dev / packaged)
│  └─ ui
│     ├─ main_window.py       # main window
│     ├─ title_bar.py         # custom title bar
│     ├─ settings_dialog.py   # model settings
│     ├─ history_dialog.py    # history window
│     ├─ region_selector.py   # region overlay
│     └─ theme.py             # light / dark themes
├─ docs\images                # docs screenshots
├─ gggg!                      # packaged output (InterviewMagic.exe)
├─ 需求文档.md
└─ README.md
```

## Version History

| Version | Content | Status |
| --- | --- | --- |
| v0.1 | Main window + model config management | ✅ Done |
| v0.2 | Region selection / editing / locking + screenshot | ✅ Done |
| v0.3 | Vision → thinking pipeline + display toggles + cancel | ✅ Done |
| v0.4 | History + global hotkeys + always-on-top | ✅ Done |
| v0.5 | Light/dark themes + Chinese/English + custom title bar | ✅ Done |
| v0.6 | Package as exe (gggg! folder) | ✅ Done |

## FAQ

- **Model name missing / outdated**: model names change frequently; just edit the model name in Settings
- **Hotkey not working**: check the status bar for a "Hotkey failed to start" message; some environments (e.g., elevated privileges) affect global hooks
- **Packaged exe won't start**: make sure the `_internal` folder sits next to the exe in the `gggg!` folder — don't move the exe alone
- **DLL load failure when running from source**: on Windows 11 21H2 (system ICU 68), PySide6 6.11+ is incompatible — stick to 6.8.2 as pinned in `requirements.txt`

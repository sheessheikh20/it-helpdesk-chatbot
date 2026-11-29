# IT Helpdesk Assistant Chatbot

## Project Overview

This is a rule-based IT Helpdesk Assistant chatbot built with Python and Flask for Task 1 (AI Basics: Intelligent Chatbot). It helps users troubleshoot common computer and network issues by matching their questions against a predefined JSON knowledge base using fuzzy string matching.

## Features

- Answers common IT support questions across 15 topics (Wi-Fi, slow PC, password resets, BSOD, printers, malware, software installation, email, battery, display, peripherals, disk space, audio, Windows Update, and backups)
- Handles typos and different phrasings using fuzzy matching
- Tracks conversation history within the session
- Displays suggested starter questions and follow-up prompts
- Handles unrecognized inputs with a fallback response
- Allows clearing the conversation or exporting it as a text file

## Technologies Used

- Python 3
- Flask (web server and API)
- HTML, Bootstrap 5, and vanilla CSS (frontend interface)
- Vanilla JavaScript (chat interaction via `fetch`)
- RapidFuzz (fuzzy text matching)
- JSON (knowledge base storage)
- pytest (unit testing)

## Installation

1. Open a terminal and navigate to the project folder:

```powershell
cd intelligent-chatbot
```

2. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. Install the required packages:

```powershell
pip install -r requirements.txt
```

## How to Run

Start the Flask web application:

```powershell
python app.py
```

Open your browser and go to `http://127.0.0.1:5000`.

To run the unit tests:

```powershell
pytest tests/ -v
```

You can also test the backend directly in the terminal:

```powershell
python chatbot.py
```

## How It Works

1. **Preprocessing**: User input is converted to lowercase, extra spaces are collapsed, and most punctuation is removed.
2. **Intent Matching**: The cleaned input is compared against all patterns in `knowledge_base.json` using RapidFuzz (`token_set_ratio`). If a pattern is an exact substring of the input, a small score bonus is added.
3. **Response Selection**: If the best score meets the minimum threshold (`55`), the chatbot selects a response from the matched intent, avoiding recently used replies when multiple options exist. Otherwise, it falls back to the `default` intent.
4. **Display**: The Flask backend serves `templates/index.html` and responds to `/api/chat` requests, while `static/app.js` updates the chat interface without reloading the page.

## Project Structure

```text
intelligent-chatbot/
├── app.py
├── chatbot.py
├── knowledge_base.json
├── requirements.txt
├── README.md
├── static/
│   ├── app.js
│   └── style.css
├── templates/
│   └── index.html
└── tests/
    └── test_chatbot.py
```

## Limitations

- The chatbot relies on a static JSON knowledge base and cannot answer questions outside its predefined intents.
- It does not use a large language model or learn from new conversations automatically.
- Troubleshooting steps are focused primarily on Windows systems.

## Screenshots

### Welcome Screen
![Welcome Screen](screenshots/01_welcome_screen.png)

### Chat Response & Follow-up Prompts
![Chat Response](screenshots/02_chat_response.png)

### Typo Tolerance & Fallback Handling
![Typo Tolerance and Fallback](screenshots/03_typo_and_fallback.png)

### Sidebar Topics & Export
![Sidebar Topics](screenshots/04_sidebar_topics.png)

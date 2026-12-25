<p align="center"><img src="static/img/icon-192.png" width="96" alt=""></p>
<h1 align="center">NyayDost</h1>
<p align="center"><b>Indian law in plain words</b><br>by <a href="https://ibtidaatech.com">Ibtidaa Tech</a></p>
<p align="center"><a href="https://ai-legal-advisor-rha6.onrender.com"><b>Open the live site</b></a> (free server: the first load can take a minute)</p>
<p align="center"><img alt="SDG 16" src="https://img.shields.io/badge/SDG%2016-Justice%20for%20all-00689D"> <img alt="Python" src="https://img.shields.io/badge/Python-3.11%20to%203.13-0F4784"> <img alt="License" src="https://img.shields.io/badge/code-All%20rights%20reserved-F2A93B"></p>

![Home](docs/screenshots/home.jpg)

NyayDost helps people in India understand a legal problem and take the next step, in English, Hindi and Urdu. It gives general information, not legal advice. A free lawyer is one call away: **15100**.

## What it does

| | |
|---|---|
| **Ask** | A question in your own words, typed or spoken. The answer rests on our guides and the text of the law, and shows both. Laws that the AI names but our sources do not contain are flagged. |
| **Guides** | 24 problems step by step: what to do, by when, where, with which papers. |
| **Documents** | RTI application and appeal, consumer complaint, legal notice, police complaint, cheque notice, rent agreement and more, in three languages, as Word or PDF. |
| **Law** | BNS, BNSS, BSA, Consumer Protection Act, Constitution and the Limitation Act periods, with our notes. IPC, CrPC and Evidence Act numbers are converted to the new ones. |
| **Judgments** | Reported Supreme Court judgments since 1950 by case number, citation, judge or year; lists of 25 High Courts; 43 landmark cases in simple words; an AI explanation with page numbers. |
| **Papers** | Risky lines in an agreement, a word-by-word comparison of two versions, and a check for fake court and "digital arrest" notices. |
| **Calculators** | Time limits, consumer commission and fee, cheque and RTI dates, gratuity, final dues, default bail. |
| **Case file** | Dates, papers, next steps, bookmarks and calendar export. Works without an account. |
| **Students** | Bare Act quiz, old-to-new drill, case brief practice. |

## How good is it?

The search behind every answer is tested on public questions (`python scripts/run_accuracy.py`):

| Questions | Right section among the sources | Right guide |
|---|---|---|
| 30 fresh questions, written after improvements stopped | **52%** | **50%** |
| 168 questions used while improving | 99% | 90% |

The first row is the fair one. It uses no AI. When a person allows AI, it first helps to understand wording that the search does not know; that step is not measured yet. People can always pick the guide themselves.

## Run it on your computer

```
git clone https://github.com/khurramrashidd/AI_Legal_Advisor
cd AI_Legal_Advisor
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. No key is needed. The Supreme Court list is downloaded in the background the first time.

Tests: `pip install -r requirements-dev.txt` and `pytest`.

## Render

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app` |

Every variable in `.env.example` is optional. With `FIREBASE_SERVICE_ACCOUNT` and `FIREBASE_WEB_CONFIG` (made by `python scripts\firebase_setup.py --project-id ibtidaasdg --apps nyaydost`) people can sign in with Google to sync their case file.

`.github/workflows/judgments.yml` makes one small Supreme Court index every week and publishes it as the release `judgment-index`. The site downloads it when it starts and refreshes the current year itself.

## API and MCP

JSON API without a key: see [/developers](https://ai-legal-advisor-rha6.onrender.com/developers). MCP server for Claude Desktop, Claude Code, VS Code and Cursor: `python mcp_server.py`.

```json
{ "mcpServers": { "nyaydost": { "command": "C:\\path\\to\\AI_Legal_Advisor\\.venv\\Scripts\\python.exe", "args": ["C:\\path\\to\\AI_Legal_Advisor\\mcp_server.py"] } } }
```

## Privacy and care

- Uploaded papers are read in memory and never stored. A paper goes to an AI service only after the person has seen the version with details hidden and pressed the button.
- Judgments cannot be searched by a person's name. Names are shortened in family, child and sexual offence cases and in High Court lists; judgment pages are kept out of search engines; anyone can ask for removal.
- Someone who writes about ending their life is shown Tele-MANAS 14416 first.

## Sources and licences

| Material | Source and terms |
|---|---|
| Acts and Constitution | Government of India (India Code, Gazette, Legislative Department), shown with our own notes. Mistakes we found in the India Code file of the BNSS (sections 33, 53, 58, 215, 219) follow the Gazette. |
| Old-to-new sections | LegalUp, IPC to BNS section finder, https://legalup.in/tools/ipc-to-bns-finder, CC BY 4.0 |
| Judgment lists and PDFs | Dattam Labs, Indian Supreme Court Judgments and Indian High Court Judgments, AWS Open Data, CC BY 4.0 |
| Limitation periods and splitting of the Acts | limitation-calculator and indian-legal-copilot, MIT (see `data/CREDITS.md`) |
| Constitution, machine-readable copy | constitution-of-india by raksidehigh; the text is the Government's |
| Guides, notes, documents, summaries | Ibtidaa Tech. No headnote or summary of any law report is copied. |
| Fonts | Noto, SIL Open Font License |

© 2026 Ibtidaa Tech. All rights reserved. The code is here to read. To use, copy or change it, ask ibtidaatech@gmail.com
first. Parts made by others keep their own licences. See [LICENSE](LICENSE).

SDG 16, target 16.3 (equal access to justice): our own effort, not reviewed by the United Nations.

Made by Khurram Rashid, [Ibtidaa Tech](https://www.linkedin.com/company/ibtidaatech/) · ibtidaatech@gmail.com

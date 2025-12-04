# Pratigo
**Practical English for real situations.**

Pratigo is a desktop-based language learning assistant that helps users communicate in real-life situations with specific professionals such as **doctors, mechanics, and lawyers**.  
Instead of teaching generic grammar rules, Pratigo focuses on **practical phrases, profession-specific vocabulary, and real dialogue scenarios**, supported by **visual memory** and **gamification** techniques.

---

## 🎯 Project Goal

To develop a **desktop learning assistant** that enables users to:

- Explain their problems in everyday situations involving:
  - Health (Doctor / Hospital)
  - Auto (Mechanic / Technical service)
  - Law (Lawyer / Court)
- Understand technical terms and phrases used by professionals.
- Learn using:
  - Visual interactive dictionaries
  - Scenario-based dialogues
  - Short clips from movies/TV series (e.g. medical or legal shows)
  - Gamified exercises (points, levels, streaks)

The main focus is **practical communication**, not traditional grammar teaching.

---

## ✅ In Scope (What the project WILL include)

- **Platform**
  - Desktop application for **Windows** (optionally macOS later).
  - Implemented in **Python** with **PyQt5/PyQt6 or PySide6** for the GUI.

- **Core Modules (Initial version)**
  - `Health` – medical vocabulary & hospital scenarios.
  - `Auto` – car repair & mechanic scenarios.
  - `Law` – legal & courtroom scenarios.

- **Visual Interactive Dictionary**
  - Clickable human body diagrams (e.g. click on the stomach to see “stomach ache”, “nausea”, etc.).
  - Car engine / vehicle diagrams with parts labeled (spark plug, tire, brake pads, etc.).
  - Courtroom layout visuals (judge, defendant, plaintiff, etc.).

- **Gamification**
  - Points and level system.
  - Progress bar / XP.
  - Daily streaks to motivate consistent learning.

- **Exercise Types**
  - Fill-in-the-blank questions.
  - Word–image matching.
  - Scenario-based dialogue choices (like RPG dialogue options).
  - Short clip / GIF based questions (e.g. “What does this line mean?”).

- **User Profile & Local Storage**
  - Local database using **SQLite**.
  - Saves:
    - User progress
    - Unlocked levels/modules
    - Scores and streaks

---

## 🚫 Out of Scope (What the project will NOT include – for now)

To keep the project focused and realistic for a bachelor thesis, the following features are **out of scope**:

- **Mobile applications**
  - No native Android or iOS app in this phase.

- **General English teaching**
  - No traditional grammar lessons (e.g. *“What is Present Perfect Tense?”*).
  - Focus is on **situation-specific phrases and vocabulary**.

- **Real human tutor / live chat**
  - No live teacher interaction or real-time chat with humans.

- **Advanced speech recognition**
  - No AI-based pronunciation evaluation.
  - (Simple audio playback/recording may be added later, but not full analysis.)

---

## 🌟 Key Features & Ideas

### 1. Visual Interactive Dictionary
- Body, car, and courtroom diagrams.
- Hover / click on an element → show word, pronunciation hint, example sentence.

### 2. Scenario Mode (Simulation)
- User selects a mission, e.g.:  
  *“Your car is making a strange noise. Talk to the mechanic and explain the problem.”*
- The app acts like an NPC (non-player character) in an RPG:
  - Shows dialogue options (3 choices).
  - Wrong choices lead to misunderstandings or wrong actions.
  - Correct choices progress the scenario and reward points.

### 3. Panic Button / Cheat Sheet
- An “Emergency Mode” that immediately shows ready-made survival phrases, e.g.:
  - “I have a sharp pain here.”
  - “I am allergic to penicillin.”
- Designed for real-life quick help situations.

### 4. Media Integration (Movies & TV Series)
- Short clips or GIFs from medical/legal/technical scenes.
- User watches a line such as:
  - “We need a crash cart!”
- Then answers:
  - What does this sentence mean?
  - What is the context?

---

## 🧩 Technology Stack (Planned)

- **Programming Language:** Python 3.x  
- **GUI Framework:** PyQt5 / PyQt6 or PySide6 (Qt-based)  
- **Database:** SQLite (file-based, no external server needed)  
- **Media Handling:** Qt Multimedia (QMediaPlayer) for video/audio playback  
- **IDE / Tools:**  
  - VS Code or PyCharm  
  - Qt Designer for designing UI  
  - Git & GitHub for version control and collaboration

---

## 👥 Team & Responsibilities (Draft)

The project is developed by a 3-person team:

- **Yağızhan – Lead Developer & Core Systems**
  - Project structure, navigation between screens, main window.
  - Database connection & user progress logic.
  - Overall integration of modules.

- **Yunus – UI/UX Designer & Gamification**
  - Screen layouts, colors, buttons (Qt Designer).
  - Gamification logic (points, levels, streaks, feedback messages).
  - Visual assets: body diagrams, car schemes, courtroom layout.

- **Buğra – Content & Media Specialist**
  - Vocabulary lists and scenario scripts for Health/Auto/Law.
  - Selecting, cutting and preparing movie/series clips.
  - Creating quiz questions and inserting them into the database.

*(Roles are flexible and can be adjusted as the project grows.)*

---

## 🏁 Project Status

- ✅ Idea & scope defined  
- ✅ GitHub repository created  
- 🔄 Setting up project structure and environment (in progress)  
- ⏳ GUI design, database schema, and core modules to be implemented

This README will be updated as the project evolves.

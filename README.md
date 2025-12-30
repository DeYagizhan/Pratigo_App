# Pratigo  
**Practical English for Real-Life Professional Situations**

Pratigo is a **desktop-based language learning application** designed to help users communicate effectively in **real-life professional situations**, particularly when interacting with **doctors, lawyers, and technical service professionals**.

Rather than teaching traditional grammar rules, Pratigo focuses on **practical vocabulary, profession-specific phrases, and contextual understanding**, supported by **visual learning**, **gamification**, and **scenario-based interaction**.

---

## 🎯 Project Objective

The main objective of Pratigo is to enable users to:

- Clearly explain their problems in everyday professional situations such as:
  - Medical environments (doctor, hospital, emergency cases)
  - Technical services (mechanic, car repair, maintenance)
  - Legal contexts (lawyer, court, legal procedures)
- Understand commonly used professional terminology and expressions
- Learn through:
  - Interactive and visual content
  - Context-aware quiz systems
  - Gamified progress and level mechanics

The project prioritizes **practical communication skills** over theoretical language instruction.

---

## 🚀 Current Project Status

✅ **Project finalized and fully functional**  
✅ **All core modules implemented**  
✅ **UI/UX design finalized**  
✅ **Legacy code removed, architecture cleaned**  
✅ **Windows executable (.exe) successfully built and tested**

Pratigo is no longer a prototype; it is a **ready-to-run desktop application** that can be executed **without requiring Python or an IDE**.

---

## 🧩 Core Modules

Pratigo is built on a **shared and unified architecture**, ensuring consistency across all modules:

- **Medical Module**
  - Health-related vocabulary
  - Hospital and doctor–patient scenarios
- **Law Module**
  - Legal terminology
  - Courtroom and lawyer interaction scenarios
- **Technical Services Module**
  - Vehicle parts and repair terminology
  - Mechanic–customer communication scenarios

Each module follows the same navigation, level, and quiz logic to ensure a consistent learning experience.

---

## 🎮 Quiz & Gamification System

### Question System
- Multiple question types supported:
  - Multiple Choice
  - True / False
  - Fill in the Blank
  - Word-based matching
- All question types share a **single stable and scalable layout**
- Dynamic UI resizing:
  - No scrolling required
  - Layout adapts to different window sizes

### Feedback System
- Instant feedback after each answer:
  - Only the selected wrong answer is highlighted
  - Correct answers remain visually neutral
- Floating feedback card:
  - Correct / Wrong status
  - Correct answer information
  - Short explanation
- Feedback card does not break layout or visual balance

### Level & Progress System
- Level progression bugs fixed and stabilized
- Module-based level unlocking
- Progress stored locally and persists between sessions

---

## 🎨 UI / UX Design

- Visual design **fully finalized**
- No placeholder or experimental UI elements remain
- Consistent:
  - Color palette
  - Button styles
  - Layout ratios
- Mascot integrated into quiz screens:
  - Scales dynamically with window size
  - Maintains visual balance across modules

---

## 🗄️ Data & Persistence

- **SQLite** used as a local database
- Stores:
  - User progress
  - Level status
  - Quiz results
- No external server or internet connection required

---

## ⚙️ Technology Stack

- **Programming Language:** Python 3.x  
- **GUI Framework:** PyQt6 (Qt-based)  
- **Database:** SQLite  
- **Audio & Media:** Qt Multimedia  
- **Build Tool:** PyInstaller (Windows executable)  
- **Version Control:** Git & GitHub  

---

## 🪟 Windows Executable

- Application is packaged as a **single-file Windows executable**
- No Python or IDE installation required
- Mini application icon integrated:
  - Window title bar
  - Windows taskbar
- Reproducible build process via script:
  - `build_exe.ps1`

> Note: Executable files are **not stored in the repository**.  
> The build script is included to allow reproducible builds.

---

## 👥 Team

This project was developed as a **bachelor-level software engineering project** by a 3-person team:

- **Yağızhan – Lead Developer & System Architecture**
  - Core application flow
  - Database and level logic
  - Navigation and module integration

- **Yunus – UI/UX & Gamification**
  - Screen layouts and visual consistency
  - Gamification mechanics (levels, feedback)
  - UI refinement and user experience

- **Buğra – Content & Scenario Design**
  - Vocabulary creation
  - Scenario and quiz content
  - Domain-specific language resources

---

## 🏁 Conclusion

Pratigo demonstrates how **domain-specific language learning** can be enhanced through:
- practical context,
- visual support,
- and gamified interaction.

The project delivers a **stable, scalable, and user-ready desktop application**, suitable for academic evaluation and further real-world expansion.

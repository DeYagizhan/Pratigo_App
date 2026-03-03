# PRATIGO  
### Desktop-Based Professional English Vocabulary Learning System  

---

## 1. Project Overview

Pratigo is a desktop-based educational application designed to support intermediate-level English learners in acquiring professional vocabulary within structured domain-specific contexts.

The system addresses a common gap identified in English for Specific Purposes (ESP): learners who can communicate in general English often struggle to use industry-specific terminology accurately and confidently in professional environments.

Pratigo provides a structured, mastery-based, and context-driven learning environment focused on professional vocabulary acquisition rather than comprehensive language instruction.

The application operates entirely offline and is distributed as a Windows executable.

---

## 2. Educational Foundation

Pratigo is grounded in established principles of:

- English for Specific Purposes (ESP)
- Context-based vocabulary acquisition
- Active recall and feedback-driven learning
- Mastery-based progression
- Gamification-supported motivation

The instructional model integrates:

- Repetition in meaningful context
- Controlled exposure (5 vocabulary items per level)
- Active retrieval through multi-format assessments
- Immediate corrective feedback
- Structured progression through levels

The system emphasizes active use of vocabulary in professional contexts, not passive recognition.

---

## 3. Target Users

Pratigo is designed for:

- Intermediate-level English learners
- Individuals preparing for professional careers in:
  - Healthcare
  - Law
  - Technical services
- Professionals seeking to improve domain-specific English terminology

The application does not aim to replace full language education.  
It focuses specifically on professional vocabulary acquisition.

---

## 4. Scope of the System

### Included

- Three professional modules:
  - Medical
  - Law
  - Technical Services
- 10 structured levels per module
- 5 vocabulary items per level
- Context-based vocabulary presentation
- Multi-format assessment system
- Mastery-based level unlocking
- Local user profile system
- Offline desktop environment
- Progress tracking via SQLite database
- Packaged Windows executable (.exe)

### Excluded

- Grammar instruction
- Pronunciation training
- Speaking recognition
- Cloud synchronization
- Multi-user collaboration
- AI-driven adaptive personalization
- Web or mobile versions

The project is intentionally limited in scope to maintain instructional clarity and feasibility.

---

## 5. System Architecture

Pratigo follows a layered architecture based on separation of concerns.

### 5.1 Layered Structure

#### 1. User Interface Layer (UI)

- Built with PyQt6
- Manages navigation and visual interaction
- Handles module selection, vocabulary display, assessments, and progress view

#### 2. Core Logic Layer

- Level progression rules
- Mastery threshold validation
- Score calculation
- Question generation logic
- Response validation

#### 3. Data Management Layer

- SQLite database
- Vocabulary storage
- Question storage
- User profile management
- Assessment result tracking
- Progress persistence

Each layer operates independently, ensuring maintainability and system stability.

---

## 6. Instructional Structure

### 6.1 Module Structure

Each module (Medical, Law, Technical Services) follows an identical structure:

- 10 levels
- 5 vocabulary items per level
- Structured vocabulary study phase
- Assessment phase
- Mastery-based progression

Modules operate independently. Progress in one module does not affect others.

---

### 6.2 Vocabulary Study Phase

Each vocabulary item includes:

- Term
- Definition
- Context-based example
- Supporting visual aid

Learners must complete the study phase before entering assessment.

The fixed structure minimizes cognitive overload and ensures instructional consistency.

---

### 6.3 Assessment System

Each level includes a structured assessment designed to promote active recall.

Supported question formats:

- Multiple Choice
- True / False
- Fill in the Blank
- Word Bank
- Dialogue-based questions

Assessment characteristics:

- One question displayed at a time
- Immediate feedback after response
- Percent-based mastery evaluation
- Retake option if mastery threshold not met

Progression depends on demonstrated comprehension.

---

## 7. Gamification and Progression

Pratigo integrates gamification principles through:

- Level-based structure
- Sequential unlocking
- Progress tracking
- Visual feedback
- Achievement through mastery

The system promotes intrinsic motivation by:

- Making progression visible
- Requiring demonstrated understanding
- Providing immediate corrective feedback

---

## 8. Technical Stack

| Component | Technology |
|------------|------------|
| Programming Language | Python 3.x |
| GUI Framework | PyQt6 |
| Database | SQLite |
| Multimedia | Qt Multimedia |
| Packaging | PyInstaller |
| Version Control | Git & GitHub |

---

## 9. Installation (Windows)

### System Requirements

- Windows Operating System
- Ability to extract ZIP files
- Local storage space for application folder

### Installation Steps

1. Download the project archive.
2. Extract the ZIP file.
3. Open the extracted folder.
4. Run `Pratigo.exe`.

No Python installation or IDE is required.

The application operates fully offline.  
All user data is stored locally.

---

## 10. Data and Privacy

- All user data is stored locally via SQLite.
- No internet connection is required.
- No cloud storage or remote authentication.
- Each user profile is assigned a unique local identifier.
- Users maintain full control over their data.

---

## 11. Development Methodology

The project followed a hybrid methodological approach combining:

- Instructional Design principles
- Incremental software development
- Layered architecture design
- Iterative testing
- Modular implementation

Development phases included:

- Educational model design
- UI framework implementation
- Core logic integration
- Database integration
- Assessment engine development
- Testing and refinement
- Executable packaging

Each component was tested incrementally to ensure reliability and instructional consistency.

---

## 12. Limitations

Pratigo is not a comprehensive English learning platform.

It does not:

- Teach grammar
- Provide pronunciation training
- Support speaking practice
- Offer conversational AI
- Provide cross-device synchronization

The system is intentionally focused on professional vocabulary acquisition within three domains.

---

## 13. Academic Context

Pratigo was developed as a bachelor-level software engineering thesis project integrating:

- Educational theory
- Instructional system design
- Desktop application engineering
- Layered software architecture

The system demonstrates how domain-specific language acquisition can be implemented through a stable, structured, and offline desktop environment.

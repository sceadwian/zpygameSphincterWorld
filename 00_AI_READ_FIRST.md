# AI PROJECT COLLABORATION PROTOCOL

**Applies to:** Claude, ChatGPT, and all other AI development assistants.

**Priority:** Read this document before beginning development work.

**Purpose:** Maintain an organized, documented, and consistent project when multiple AI assistants contribute to its development.

---

## 1. MULTI-AI DEVELOPMENT ENVIRONMENT

This project is developed collaboratively using multiple AI assistants, primarily:

- Claude (Anthropic)
- ChatGPT (OpenAI)
- Potential future AI development tools

Different assistants may work on the project at different times.

**No AI assistant should assume it has complete knowledge of the project's development history.**

The files in this directory establish a shared record of project structure, development decisions, and recent changes.

Every AI assistant must:

1. Read this document.
2. Read `PROJECT_BRIEF.md`.
3. Review recent entries in `AI_CHANGELOG.md`.
4. Inspect relevant existing code before modifying it.
5. Preserve established functionality unless changes are explicitly requested.
6. Document significant changes after completing development work.

The objective is seamless continuity between AI development sessions.

---

## 2. PROJECT ORGANIZATION — MANDATORY

**Keep the project's root directory clean, concise, and logically organized.**

The project root must not become a dumping ground for scripts, experimental files, temporary data, documentation, or obsolete versions.

### Root directory principles

- Maintain only essential entry points and high-level documentation.
- Group related files into clearly named subdirectories.
- Place experimental and development scripts in dedicated folders.
- Separate source code, application data, assets, tests, and archived material.
- Avoid creating multiple files with ambiguous or redundant names.
- Avoid unnecessary proliferation of Markdown documentation.
- Never leave temporary debugging files scattered throughout the project.
- Avoid unnecessary duplication of databases and other shared resources.
- Archive obsolete material only when appropriate and authorized.
- Never delete potentially valuable files without user authorization.

**The root directory should remain understandable to a new developer within approximately 30 seconds of opening it.**

### Recommended structure

```text
PROJECT_NAME/
│
├── 00_AI_READ_FIRST.md
├── PROJECT_BRIEF.md
├── AI_CHANGELOG.md
├── START.bat
├── README.md
│
├── src/
├── data/
├── assets/
├── config/
├── tests/
├── tools/
└── archive/
```

This is a suggested structure, not a requirement to create every directory.

Only introduce directories when justified by actual project requirements.

---

## 3. APPLICATION LAUNCHING

Every executable project should have an obvious, convenient startup method.

**Windows-based Python projects should preferably provide a clearly named `START.bat` file in the project root.**

Requirements:

- The launch method must be immediately recognizable.
- A user should not need to search through Python files to identify the main application.
- Use project-relative paths whenever possible.
- Avoid hardcoded machine-specific directory locations.
- Support launching the application by double-clicking whenever practical.
- Provide useful error messages when dependencies are missing.
- Avoid unnecessary command windows or setup steps.
- Update the launcher when application entry points change.

For projects where a batch file is inappropriate, provide an equivalent clearly documented entry point.

The root README should briefly explain how to launch the project.

---

## 4. CHANGE LOGGING — MANDATORY

All significant development changes must be recorded in:

`AI_CHANGELOG.md`

The changelog serves as the shared development history between AI assistants.

### When to log changes

Record changes involving:

- New features
- Existing feature modifications
- Bug fixes
- Database or schema changes
- User interface modifications
- Architectural changes
- New dependencies
- Changes to startup procedures
- Significant refactoring
- Changes that affect compatibility with other components

Minor formatting changes and trivial edits may be grouped into a single entry.

### Required information

Each entry must identify:

**Timestamp:** Date and time, including timezone.

**Version:** Updated project version, when applicable.

**AI Assistant:** Claude, ChatGPT, or another assistant.

**Model:** Specific model identifier, if reliably available.

**Component:** Area of the application modified.

**Changes:** Concise explanation of the work performed.

**Files:** Principal files added or modified.

**Validation:** What was tested and whether it passed.

**Outstanding issues:** Any unresolved problems or recommended follow-up work.

### Logging rules

- Add new entries at the top of the changelog.
- Never fabricate model identifiers or timestamps.
- Never claim functionality was tested unless testing actually occurred.
- Document incomplete or unsuccessful modifications when they affect project state.
- Do not rewrite historical entries merely to make the log shorter.
- Use timestamps in ISO 8601 format, preferably with an explicit UTC offset.
- Do not increment the project version for every trivial edit.
- When practical, associate updates with Git commits.

**Every assistant is responsible for documenting its own changes.**

---

## 5. PROJECT VERSION MANAGEMENT

Use a consistent versioning convention.

Recommended format:

`MAJOR.MINOR.PATCH`

Examples:

- `0.1.0` — Initial working prototype
- `0.2.0` — New feature added
- `0.2.1` — Bug fix
- `1.0.0` — First stable release
- `2.0.0` — Major incompatible redesign

Version increments should reflect meaningful project changes.

Avoid increasing the version unnecessarily for minor documentation edits.

The current project version should be recorded in `PROJECT_BRIEF.md`.

For shared character databases, distinguish the database/schema version from the application's version.

---

## 6. SHARED PROJECT BRIEF

Maintain:

`PROJECT_BRIEF.md`

This file is a concise technical reference describing the project.

It should contain:

1. Project purpose
2. Current development status
3. Core functionality
4. Technical architecture
5. Important files and directories
6. Database structure and dependencies
7. Important design decisions
8. Known limitations
9. Immediate development priorities

### Critical requirement

**This document must remain concise.**

It is not a development diary.

Detailed historical changes belong in `AI_CHANGELOG.md`.

The brief should describe the project's CURRENT state rather than repeating its entire history.

Update it whenever major changes affect project architecture, capabilities, or development priorities.

---

## 7. CHARACTER DATABASE INTEGRATION

Some Zpy projects contain a reusable universal character database.

When present, the character database may contain many attributes that are not relevant to the current application.

AI assistants must:

- Read the associated character schema documentation before modifying character data.
- Preserve compatibility with the established character structure.
- Use only the character attributes required by the current application.
- Avoid removing unused attributes merely because the current project does not require them.
- Preserve stable character identifiers.
- Distinguish canonical character attributes from simulation-specific state.
- Document any changes to the character schema.
- Identify whether the database is a shared canonical source, synchronized copy, or independent project snapshot.

**A project should not modify the universal character schema solely to accommodate a local game mechanic without explicit authorization.**

---

## 8. DEVELOPMENT CONTINUITY AND AI HANDOFF

At the beginning of a development session:

1. Read the project brief.
2. Review recent changelog entries.
3. Inspect the relevant source code.
4. Identify any outstanding issues from previous sessions.
5. Confirm the current architecture before introducing changes.

At the end of a development session:

1. Update the changelog.
2. Update the project brief if necessary.
3. Identify incomplete work.
4. Record any important decisions or compatibility concerns.
5. Leave the project in a coherent, understandable state.

When switching between AI assistants, the next assistant should be able to understand what changed without relying on previous chat history.

If documentation conflicts with the actual code, investigate the discrepancy rather than blindly trusting either source.

---

## 9. DEVELOPMENT SAFETY

AI assistants must not:

- Delete or overwrite substantial existing work without authorization.
- Introduce unnecessary dependencies.
- Create redundant versions of existing scripts without justification.
- Perform large architectural rewrites without an explicit development reason.
- Change database schemas without evaluating compatibility.
- Claim successful testing without evidence.
- Modify unrelated components unnecessarily.
- Overwrite another assistant's unfinished work without investigating its status.

Prefer small, understandable, reversible changes.

For substantial changes, use version control where available.

---

## 10. OVERARCHING DEVELOPMENT PRINCIPLE

**BUILD DELIBERATELY. DOCUMENT CONCISELY. PRESERVE CONTINUITY. KEEP THE PROJECT CLEAN.**

The purpose of this protocol is not to create administrative overhead.

It is to ensure that multiple AI assistants can contribute to the same project without losing context, duplicating effort, damaging existing functionality, or creating an unnecessarily complicated directory structure.

Every assistant should leave the project more organized, understandable, and maintainable than it found it.

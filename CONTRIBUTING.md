# Contributing to AIOS

Welcome to the AIOS project! This document outlines the guidelines and branching strategy for contributing to our next-generation modular AI operating system.

---

## 🌿 Git Branching Strategy

We follow a structured branching workflow to ensure main stability:

1. **`main`**: Production-ready code. Always stable.
2. **`develop`**: The primary integration branch. All active development feature branches are merged here first.
3. **`feature/*`**: Short-lived feature branches for specific tasks (e.g., `feature/memory-service`). These branch from and merge back into `develop`.
4. **`release/*`**: Release candidate branches used to prepare new versions (e.g., `release/v2.0.0-alpha`). These are merged into both `main` and `develop`.

---

## 🛠️ Local Development Flow

1. **Branch out**:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/your-feature-name
   ```
2. **Implement and Test**:
   Ensure all changes are validated locally. Run the unified test runner:
   ```bash
   python scripts/run_tests.py
   ```
3. **Commit**:
   Use structured commit messages (e.g., `feat(auth): add API key validation`).

---

## 📝 Code Style Guidelines

- **Python**: Follow PEP 8 styles. Use absolute imports or relative imports where explicit packages are defined.
- **Pydantic**: Use v2 models matching `shared/schemas.py`.
- **FastAPI**: Ensure endpoints are documented with precise request/response schemas.
- **Logging**: Use the unified structured logger `shared.utils.get_logger`.

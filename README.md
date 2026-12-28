# Autowerkstatt

Web application for appointment scheduling in a private car repair shop.
The website is bilingual (German and Persian) and optimized for mobile devices.

## Status

Under development.

## Technologies

- Python 3.13
- Django
- MySQL
- uv (package management)
- Ruff (linting and formatting)

## Project Structure

```text
autowerkstatt/
├── backend/
│   ├── config/        # Django configuration
│   ├── templates/     # HTML templates (base, partials, errors)
│   ├── static/        # CSS, JavaScript, images
│   ├── locale/        # Translations (de, fa)
│   └── manage.py
├── .env.example       # Template for environment variables
├── .gitignore
└── README.md
```

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- MySQL

## Installation

```bash
git clone <repository-url>
cd autowerkstatt
cp .env.example .env
cd backend
uv sync
```

Enter the real values in the `.env` file. This file is never committed.

## Start the Development Server

```bash
cd backend
uv run python manage.py runserver
```

The application is then available at `http://127.0.0.1:8000/`.

## Code Quality

Run before every commit:

```bash
uv run ruff check .
uv run ruff format .
```

## Rules

- Always run commands with `uv run`.
- Never commit `.env` or `.venv`.

# AI Fake News Detector

Full-stack academic project using Flask, SQLite, Bootstrap 5, TF-IDF, Logistic
Regression and Naive Bayes evaluation.

## Requirements

- Python 3.12
- VS Code
- Git
- Internet access for Bootstrap CDN, Google Fonts and initial dataset download

## Local setup in VS Code

1. Open this folder in VS Code.
2. Open Terminal and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Copy `.env.example` to `.env` and replace the development secret:

```powershell
Copy-Item .env.example .env
```

The application reads `SECRET_KEY`, `DATABASE`, `MODEL_PATH`,
`SESSION_COOKIE_SECURE`, `UNCERTAIN_THRESHOLD`, and `FLASK_DEBUG` from
environment variables or `.env`.

3. Train the model:

```powershell
python train_model.py
```

The command performs a stratified 80/20 split, trains Logistic Regression and
Naive Bayes pipelines, and writes `models/fake_news_model.joblib` plus
`models/fake_news_model.metrics.json`. The metrics file contains real measured
accuracy, precision, recall, F1 and confusion matrices; do not claim results
before training.

4. Initialize the database and create an administrator:

```powershell
python create_admin.py --name "Project Admin" --email admin@example.com
```

Enter a password when prompted.

5. Start the application:

```powershell
python app.py
```

Open http://127.0.0.1:5000.

## Tests

```powershell
python -m pytest -q
```

Tests cover public pages, registration/login, authentication, input validation,
history clearing, text preprocessing and trained-model loading.

## Dataset

The project includes a genuine, public labelled dataset from
https://github.com/GeorgeMcIntire/fake_real_news_dataset. See
`dataset/README.md`. The dataset owner has not stated an explicit software
license in the repository, so confirm permissions for commercial redistribution.

## URL limitations and safety

Optional URL analysis only accepts public HTTP/HTTPS HTML pages. It rejects
private, loopback, link-local and reserved addresses before requesting a page,
and disables redirects. Pages with JavaScript rendering, login requirements,
paywalls or anti-bot controls may not be readable.

## Deployment

### Vercel frontend

The repository contains a Flask/Jinja frontend and a separate Vite/React
frontend in `frontend/`. Vercel must use the repository root as its project
root and build from `frontend/` using `vercel.json`. Set
`VITE_API_BASE_URL=https://ai-fake-news-detector.onrender.com` in Vercel
environment variables, or leave it unset only for same-origin development.

The Vercel output directory is `frontend/dist`.

### Render backend

Render must keep the Flask/Gunicorn start command:

```text
gunicorn --bind 0.0.0.0:$PORT app:app
```

Set `ALLOWED_ORIGINS` to the exact Vercel frontend URL, including scheme and
without a trailing slash:

```text
ALLOWED_ORIGINS=https://ai-fake-news-detector-qy9br0c33-techai8.vercel.app
MONGODB_DATABASE=ai_fake_news_detector
SESSION_COOKIE_SECURE=1
SESSION_COOKIE_SAMESITE=None
MODEL_PATH=models/fake_news_model.joblib
```

### Render

1. Push this repository to GitHub.
2. Create a Render Web Service linked to the repository.
3. Set build command:

```text
pip install -r requirements.txt && python train_model.py
```

4. Set start command:

```text
gunicorn app:app
```

5. Add environment variables:
   - `SECRET_KEY`: a long random value
   - `SESSION_COOKIE_SECURE=1`
   - `MONGODB_URI`: the rotated MongoDB Atlas connection string
   - `MONGODB_DATABASE=ai_fake_news_detector`
   - `MODEL_PATH=models/fake_news_model.joblib`
   - `SESSION_COOKIE_SECURE=1`

SQLite data is ephemeral on most free hosting instances. For persistent
production use, deploy to a host with persistent disk or migrate to a managed
database. Never commit `SECRET_KEY` or database files.

### GitHub

```powershell
git init
git add .
git commit -m "Build AI Fake News Detector"
git branch -M main
git remote add origin https://github.com/arepalliprashanth690-sudo/AI-FAKE-NEWS-DEDECTER.git
git push -u origin main
```

If GitHub authentication is required, create a GitHub personal access token
and use it as the HTTPS password, or configure GitHub CLI/VS Code authentication.

## Security notes

- Passwords are hashed with Werkzeug PBKDF2-based password hashing.
- Sessions are HTTP-only and SameSite=Lax.
- SQLite foreign keys are enabled.
- Input length and URL destination safety are validated.
- Set `SECRET_KEY` and `SESSION_COOKIE_SECURE=1` in production.
- AI confidence is not proof of truth.

## Academic documentation

The project structure and methodology support an academic report covering
abstract, problem statement, existing/proposed system, objectives, literature
survey, requirements, architecture, DFD, use case and ER diagrams,
algorithm, implementation, results, testing, advantages, limitations,
future scope, conclusion and references.

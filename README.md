# HRMDO Recruitment & Personnel Dashboard

## Project Overview

The HRMDO Recruitment & Personnel Dashboard is a web application designed and built end-to-end around practical human-resources workflows. Its design was informed by needs observed during a four-month on-the-job training experience with the Human Resource Management and Development Office (HRMDO) of the Provincial Government of Pangasinan.

The application brings recruitment activity and employee directory information together in one dashboard. It supports job posting management, applicant screening and pipeline tracking, employee directory maintenance, and report downloads.

## Key Features

- **Dashboard Analytics & KPIs** - View recruitment and personnel summaries, pipeline activity, and employee distribution.
- **Job Postings Management** - Create, review, close, and reopen recruitment postings.
- **Applicant Tracking & Screening Evaluation** - Search and filter applications, review candidate details, update application stages, and record screening scores.
- **Horizontal Kanban Pipeline** - View applicants in horizontal stage swimlanes and advance candidates through the recruitment process.
- **Employee Directory Portal** - Search and filter employee records and add employee entries with department, employment type, and status.
- **CSV Report Exports** - Download applicant recruitment data and the employee masterlist.

## Tech Stack

- Python
- Flask
- SQLite
- HTML5
- CSS3
- Vanilla JavaScript

## Local Setup

1. Install Python and ensure the `python` command is available.
2. From the project root, create and activate a virtual environment (recommended):

   ```bash
   python -m venv .venv
   ```

   On Windows:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   On macOS or Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install the project dependency:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python app.py
   ```

5. Open [http://127.0.0.1:8080](http://127.0.0.1:8080) in your browser.

The SQLite database is initialized by the application when it starts. Local database files, Python cache files, editor settings, and `.env` are excluded from Git by `.gitignore`.

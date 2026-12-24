import csv
import io
import os
import sqlite3
from flask import Flask, Response, render_template, request, redirect, url_for, jsonify

app = Flask(__name__)
DB_NAME = "hrmdo.db"
PIPELINE_STAGES = ("Applied", "Screened", "Interviewed", "Offered", "Appointed")
EMPLOYMENT_TYPES = ("Permanent", "Contractual", "Job Order", "Consultant")
EMPLOYEE_STATUSES = ("Active", "On Leave")

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS postings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            status TEXT DEFAULT 'Open'
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            applicant_name TEXT NOT NULL,
            email TEXT NOT NULL,
            position_applied TEXT NOT NULL,
            stage TEXT NOT NULL,
            date_applied TEXT NOT NULL,
            screening_score INTEGER
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            position TEXT NOT NULL,
            department TEXT NOT NULL,
            employment_type TEXT NOT NULL
                CHECK (employment_type IN ('Permanent', 'Contractual', 'Job Order', 'Consultant')),
            status TEXT NOT NULL
                CHECK (status IN ('Active', 'On Leave'))
        )
    ''')
    
    # Seed sample records when the applications table is empty.
    cursor.execute("SELECT COUNT(*) FROM applications")
    if cursor.fetchone()[0] == 0:
        sample_postings = [
            ("Admin Aide III", "HRMO", "Open"),
            ("HR Assistant I", "HRMO", "Open"),
            ("Records Officer", "Administrative", "Open")
        ]
        cursor.executemany("INSERT INTO postings (title, department, status) VALUES (?, ?, ?)", sample_postings)
        
        sample_apps = [
            ("Marissa Ocampo", "marissa.ocampo@mail.com", "Admin Aide III", "Appointed", "Aug 04, 2026", 92),
            ("Ronald Manalo", "r.manalo@mail.com", "Admin Aide III", "Offered", "Aug 06, 2026", 88),
            ("Divine Grace Tolentino", "dgtolentino@mail.com", "HR Assistant I", "Interviewed", "Aug 09, 2026", 81),
            ("Christian Buenaventura", "c.buenaventura@mail.com", "Records Officer", "Interviewed", "Aug 04, 2026", 79),
            ("Angelica Reyes", "angelica.reyes@mail.com", "Admin Aide III", "Screened", "Aug 09, 2026", 74),
            ("Noel Fajardo", "noel.fajardo@mail.com", "Admin Aide III", "Applied", "Aug 14, 2026", None),
            ("Mark Anthony Cruz", "ma.cruz@mail.com", "HR Assistant I", "Not shortlisted", "Aug 07, 2026", 52)
        ]
        cursor.executemany('''
            INSERT INTO applications (applicant_name, email, position_applied, stage, date_applied, screening_score)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', sample_apps)

    cursor.execute("SELECT COUNT(*) FROM employees")
    if cursor.fetchone()[0] == 0:
        sample_employees = [
            ("HRMDO-001", "Reynaldo M. Santos", "Human Resource Officer", "HRMO", "Permanent", "Active"),
            ("HRMDO-002", "Jenelyn P. Ramos", "HR Assistant III", "HRMO", "Permanent", "Active"),
            ("HRMDO-003", "Carlo D. Bautista", "Administrative Officer II", "Administrative Services", "Permanent", "Active"),
            ("HRMDO-004", "Maria Lourdes C. Fernandez", "Records Officer I", "Records Management", "Contractual", "Active"),
            ("HRMDO-005", "Jose Miguel A. Villanueva", "Information Systems Aide", "IT / MIS", "Job Order", "Active"),
            ("HRMDO-006", "Rochelle T. Mendoza", "Training Specialist", "HRMO", "Consultant", "Active"),
            ("HRMDO-007", "Adrianne F. De Guzman", "Budget Officer I", "Budget Office", "Permanent", "On Leave"),
            ("HRMDO-008", "Mark Anthony L. Soriano", "Administrative Aide IV", "General Services", "Job Order", "Active"),
        ]
        cursor.executemany('''
            INSERT INTO employees
                (employee_id, full_name, position, department, employment_type, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', sample_employees)
        
    conn.commit()
    conn.close()

@app.route("/")
def dashboard():
    conn = get_db()
    
    vacant_count = conn.execute("SELECT COUNT(*) FROM postings WHERE status = 'Open'").fetchone()[0]
    
    stages = ["Applied", "Screened", "Interviewed", "Offered", "Appointed"]
    pipeline = {}
    for stage in stages:
        count = conn.execute("SELECT COUNT(*) FROM applications WHERE stage = ?", (stage,)).fetchone()[0]
        pipeline[stage] = count
        
    total_applicants = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    conn.close()
    
    return render_template(
        "dashboard.html",
        vacant_count=vacant_count,
        pipeline=pipeline,
        total_applicants=total_applicants
    )

@app.route("/applications")
def applications():
    search = request.args.get("search", "")
    position = request.args.get("position", "")
    stage = request.args.get("stage", "")
    
    query = "SELECT * FROM applications WHERE 1=1"
    params = []
    
    if search:
        query += " AND (applicant_name LIKE ? OR position_applied LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
    if position:
        query += " AND position_applied = ?"
        params.append(position)
    if stage:
        query += " AND stage = ?"
        params.append(stage)
        
    conn = get_db()
    apps = conn.execute(query, params).fetchall()
    postings = conn.execute("SELECT DISTINCT title FROM postings").fetchall()
    conn.close()
    
    return render_template("applications.html", apps=apps, postings=postings, search=search, selected_pos=position, selected_stage=stage)

@app.route("/pipeline")
def pipeline():
    position = request.args.get("position", "").strip()
    search = request.args.get("search", "").strip()
    query = "SELECT * FROM applications WHERE stage IN (?, ?, ?, ?, ?)"
    params = list(PIPELINE_STAGES)
    if position:
        query += " AND position_applied = ?"
        params.append(position)
    if search:
        query += " AND applicant_name LIKE ?"
        params.append(f"%{search}%")
    query += " ORDER BY applicant_name"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    postings = conn.execute(
        "SELECT DISTINCT title FROM postings WHERE status = 'Open' ORDER BY title"
    ).fetchall()
    conn.close()

    applications_by_stage = {stage: [] for stage in PIPELINE_STAGES}
    for application in rows:
        applications_by_stage[application["stage"]].append(application)

    return render_template(
        "pipeline.html",
        stages=PIPELINE_STAGES,
        applications_by_stage=applications_by_stage,
        next_stage=dict(zip(PIPELINE_STAGES, PIPELINE_STAGES[1:] + ("",))),
        postings=postings,
        selected_position=position,
        search=search,
        error=request.args.get("error", ""),
        updated=request.args.get("updated") == "1",
    )

@app.route("/move-stage/<int:app_id>", methods=["POST"])
def move_stage(app_id):
    next_stage = dict(zip(PIPELINE_STAGES, PIPELINE_STAGES[1:] + ("",)))
    position = request.form.get("position", "").strip()
    search = request.form.get("search", "").strip()
    filters = {"position": position, "search": search}
    conn = get_db()
    application = conn.execute(
        "SELECT stage FROM applications WHERE id = ?", (app_id,)
    ).fetchone()
    if application is None:
        conn.close()
        return redirect(url_for("pipeline", error="not-found", **filters))

    stage = next_stage.get(application["stage"], "")
    if not stage:
        conn.close()
        return redirect(url_for("pipeline", error="no-next-stage", **filters))

    conn.execute("UPDATE applications SET stage = ? WHERE id = ?", (stage, app_id))
    conn.commit()
    conn.close()
    return redirect(url_for("pipeline", updated="1", **filters))

@app.route("/employees")
def employees():
    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()
    employment_type = request.args.get("employment_type", "").strip()

    query = "SELECT * FROM employees WHERE 1=1"
    params = []
    if search:
        query += " AND (full_name LIKE ? OR department LIKE ?)"
        params.extend((f"%{search}%", f"%{search}%"))
    if department:
        query += " AND department = ?"
        params.append(department)
    if employment_type in EMPLOYMENT_TYPES:
        query += " AND employment_type = ?"
        params.append(employment_type)

    conn = get_db()
    employee_rows = conn.execute(query + " ORDER BY full_name", params).fetchall()
    departments = conn.execute(
        "SELECT DISTINCT department FROM employees ORDER BY department"
    ).fetchall()
    total_count = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    active_count = conn.execute(
        "SELECT COUNT(*) FROM employees WHERE status = 'Active'"
    ).fetchone()[0]
    on_leave_count = conn.execute(
        "SELECT COUNT(*) FROM employees WHERE status = 'On Leave'"
    ).fetchone()[0]
    conn.close()

    return render_template(
        "employees.html",
        employees=employee_rows,
        departments=departments,
        employment_types=EMPLOYMENT_TYPES,
        search=search,
        selected_department=department,
        selected_employment_type=employment_type,
        total_count=total_count,
        active_count=active_count,
        on_leave_count=on_leave_count,
        message=request.args.get("message", ""),
    )

@app.route("/add-employee", methods=["POST"])
def add_employee():
    employee = {
        "employee_id": request.form.get("employee_id", "").strip(),
        "full_name": request.form.get("full_name", "").strip(),
        "position": request.form.get("position", "").strip(),
        "department": request.form.get("department", "").strip(),
        "employment_type": request.form.get("employment_type", "").strip(),
        "status": request.form.get("status", "").strip(),
    }
    if not all(employee.values()):
        return redirect(url_for("employees", message="required"))
    if employee["employment_type"] not in EMPLOYMENT_TYPES or employee["status"] not in EMPLOYEE_STATUSES:
        return redirect(url_for("employees", message="invalid"))

    conn = get_db()
    try:
        conn.execute('''
            INSERT INTO employees
                (employee_id, full_name, position, department, employment_type, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', tuple(employee.values()))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return redirect(url_for("employees", message="duplicate-id"))
    conn.close()
    return redirect(url_for("employees", message="added"))

@app.route("/reports")
def reports():
    conn = get_db()
    application_total = conn.execute(
        "SELECT COUNT(*) FROM applications"
    ).fetchone()[0]
    application_stage_rows = conn.execute(
        "SELECT stage, COUNT(*) AS count FROM applications GROUP BY stage"
    ).fetchall()
    applications_by_stage = {row["stage"]: row["count"] for row in application_stage_rows}
    posting_total = conn.execute(
        "SELECT COUNT(*) FROM postings WHERE status = 'Open'"
    ).fetchone()[0]
    employee_total = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    employee_type_rows = conn.execute('''
        SELECT employment_type, COUNT(*) AS count
        FROM employees
        GROUP BY employment_type
    ''').fetchall()
    employee_type_counts = {row["employment_type"]: row["count"] for row in employee_type_rows}
    conn.close()

    employee_distribution = [
        {"type": employment_type, "count": employee_type_counts.get(employment_type, 0)}
        for employment_type in EMPLOYMENT_TYPES
    ]
    return render_template(
        "reports.html",
        application_total=application_total,
        applications_by_stage=applications_by_stage,
        stages=PIPELINE_STAGES,
        posting_total=posting_total,
        employee_total=employee_total,
        employee_distribution=employee_distribution,
    )

@app.route("/add-posting", methods=["POST"])
def add_posting():
    title = request.form.get("title")
    department = request.form.get("department")
    if title and department:
        conn = get_db()
        conn.execute("INSERT INTO postings (title, department, status) VALUES (?, ?, 'Open')", (title, department))
        conn.commit()
        conn.close()
    return redirect(url_for("dashboard"))

@app.route("/update-applicant/<int:app_id>", methods=["POST"])
def update_applicant(app_id):
    new_stage = request.form.get("stage")
    score = request.form.get("screening_score")
    score_val = int(score) if score else None
    
    conn = get_db()
    conn.execute("UPDATE applications SET stage = ?, screening_score = ? WHERE id = ?", (new_stage, score_val, app_id))
    conn.commit()
    conn.close()
    return redirect(url_for("applications"))

@app.route("/postings")
def postings():
    conn = get_db()
    all_postings = conn.execute("SELECT * FROM postings ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("postings.html", postings=all_postings)

@app.route("/export-report")
def export_report():
    conn = get_db()
    rows = conn.execute("""
        SELECT id, applicant_name, email, position_applied, stage,
               date_applied, screening_score
        FROM applications
        ORDER BY id
    """).fetchall()
    conn.close()

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "ID",
        "Applicant Name",
        "Email",
        "Position Applied",
        "Stage",
        "Date Applied",
        "Screening Score",
    ])
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=hrmdo_applications_report.csv"},
    )

@app.route("/export-employees")
def export_employees():
    conn = get_db()
    rows = conn.execute("""
        SELECT employee_id, full_name, position, department, employment_type, status
        FROM employees
        ORDER BY full_name
    """).fetchall()
    conn.close()

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "Employee ID",
        "Full Name",
        "Position",
        "Department",
        "Employment Type",
        "Status",
    ])
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=hrmdo_employee_masterlist.csv"},
    )

@app.route("/toggle-posting/<int:posting_id>", methods=["POST"])
def toggle_posting(posting_id):
    conn = get_db()
    current = conn.execute("SELECT status FROM postings WHERE id = ?", (posting_id,)).fetchone()
    if current:
        new_status = "Closed" if current["status"] == "Open" else "Open"
        conn.execute("UPDATE postings SET status = ? WHERE id = ?", (new_status, posting_id))
        conn.commit()
    conn.close()
    return redirect(url_for("postings"))


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)

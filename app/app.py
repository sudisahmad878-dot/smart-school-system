"""
Advanced 3-Dimensional School Management System
Flask Application — Complete & Production-Ready
Dimensions: Academic | Administrative | Financial & Communication
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
import MySQLdb
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, date
import os

# Load .env so os.environ.get() picks up the correct values from config.py
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    load_dotenv(_env_path)
except ImportError:
    pass

from app.config import config

# ── App Initialization ───────────────────────────────────────────────────────
app = Flask(__name__)
app.config.from_object(config['development'])
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ── Database ─────────────────────────────────────────────────────────────────
mysql = MySQL(app)

# ── Context Processor ────────────────────────────────────────────────────────
@app.context_processor
def inject_globals():
    unread_notifs = 0
    try:
        if 'user_id' in session:
            cur = mysql.connection.cursor()
            cur.execute("SELECT COUNT(*) AS cnt FROM notifications WHERE is_read=0 AND created_at > DATE_SUB(NOW(), INTERVAL 7 DAY)")
            unread_notifs = cur.fetchone()['cnt']
            cur.close()
    except Exception:
        pass
    return dict(
        school_name=app.config.get('SCHOOL_NAME', 'School Management System'),
        school_tagline=app.config.get('SCHOOL_TAGLINE', ''),
        academic_year=app.config.get('ACADEMIC_YEAR', '2024-25'),
        school_email=app.config.get('SCHOOL_EMAIL', ''),
        school_phone=app.config.get('SCHOOL_PHONE', ''),
        school_address=app.config.get('SCHOOL_ADDRESS', ''),
        current_year=datetime.now().year,
        unread_notifs=unread_notifs,
        now=datetime.now(),
        # Safe pagination defaults — overridden by individual routes when needed
        page=1,
        total_pages=1,
        total=0,
        class_filter='',
        status_filter='',
        classes=[],
    )

# ── Helpers ──────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def log_activity(user_id, action, module, description=''):
    try:
        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO activity_logs (user_id, action, module, description, ip_address) VALUES (%s,%s,%s,%s,%s)",
            (user_id, action, module, description, request.remote_addr))
        mysql.connection.commit()
        cur.close()
    except Exception:
        pass

def get_dashboard_stats():
    try:
        cur = mysql.connection.cursor()
    except Exception:
        return {k: 0 for k in ['total_students','total_teachers','total_classes',
                                'total_subjects','pending_fees','upcoming_events',
                                'pending_complaints','today_present','available_books',
                                'scheduled_classes','active_scholarships','monthly_collection']}
    stats = {}
    queries = {
        'total_students':    "SELECT COUNT(*) AS cnt FROM students WHERE status='Active'",
        'total_teachers':    "SELECT COUNT(*) AS cnt FROM teachers WHERE status='Active'",
        'total_classes':     "SELECT COUNT(*) AS cnt FROM classes",
        'total_subjects':    "SELECT COUNT(*) AS cnt FROM subjects",
        'pending_fees':      "SELECT COUNT(*) AS cnt FROM fees WHERE status IN ('Pending','Overdue')",
        'upcoming_events':   "SELECT COUNT(*) AS cnt FROM events WHERE status='Upcoming'",
        'pending_complaints':"SELECT COUNT(*) AS cnt FROM complaints_feedback WHERE status='Pending'",
        'today_present':     "SELECT COUNT(*) AS cnt FROM attendance WHERE attendance_date=CURDATE() AND status='Present'",
        'available_books':   "SELECT COUNT(*) AS cnt FROM library_books WHERE available_copies>0",
        'scheduled_classes': "SELECT COUNT(*) AS cnt FROM online_classes WHERE status='Scheduled'",
        'active_scholarships':"SELECT COUNT(*) AS cnt FROM scholarships WHERE is_active=1",
    }
    for key, q in queries.items():
        cur.execute(q)
        stats[key] = cur.fetchone()['cnt']
    cur.execute("SELECT COALESCE(SUM(amount_paid),0) AS total FROM fees WHERE MONTH(payment_date)=MONTH(CURDATE())")
    stats['monthly_collection'] = cur.fetchone()['total']
    cur.close()
    return stats

# ── Auth Decorators ───────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('user_role') not in roles:
                flash('Access denied. Insufficient permissions.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ════════════════════════════════════════════════════════════════════════════
# AUTH
# ════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return redirect(url_for('dashboard')) if 'user_id' in session else redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        session.clear()
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE (username=%s OR email=%s) AND is_active=1", (username, username))
        user = cur.fetchone()
        cur.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id']      = user['user_id']
            session['user_role']    = user['role']
            session['username']     = user['username']
            session['profile_photo'] = user.get('profile_photo', '')
            cur2 = mysql.connection.cursor()
            cur2.execute("UPDATE users SET last_login=NOW() WHERE user_id=%s", (user['user_id'],))
            mysql.connection.commit()
            cur2.close()
            log_activity(user['user_id'], 'LOGIN', 'Auth', f"User {username} logged in")
            flash(f"Welcome back, {user['username']}!", 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('auth/login.html')

@app.route('/logout')
@login_required
def logout():
    log_activity(session.get('user_id'), 'LOGOUT', 'Auth', 'User logged out')
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current = request.form.get('current_password')
        new_pw  = request.form.get('new_password')
        confirm = request.form.get('confirm_password')
        if new_pw != confirm:
            flash('New passwords do not match.', 'danger')
            return redirect(url_for('change_password'))
        if len(new_pw) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return redirect(url_for('change_password'))
        cur = mysql.connection.cursor()
        cur.execute("SELECT password_hash FROM users WHERE user_id=%s", (session['user_id'],))
        user = cur.fetchone()
        if not check_password_hash(user['password_hash'], current):
            flash('Current password is incorrect.', 'danger')
            cur.close()
            return redirect(url_for('change_password'))
        new_hash = generate_password_hash(new_pw)
        cur.execute("UPDATE users SET password_hash=%s WHERE user_id=%s", (new_hash, session['user_id']))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'CHANGE_PASSWORD', 'Auth', 'Password changed')
        flash('Password changed successfully.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('auth/change_password.html')

# ════════════════════════════════════════════════════════════════════════════
# DASHBOARD  ← FIXED: today_att added
# ════════════════════════════════════════════════════════════════════════════

@app.route('/dashboard')
@login_required
def dashboard():
    try:
        stats = get_dashboard_stats()
        cur = mysql.connection.cursor()

        # Recent students
        cur.execute("""SELECT s.*, c.class_name, c.section
                       FROM students s LEFT JOIN classes c ON s.class_id=c.class_id
                       ORDER BY s.created_at DESC LIMIT 5""")
        recent_students = cur.fetchall()

        # Latest notifications
        cur.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 5")
        notifications = cur.fetchall()

        # Upcoming events
        cur.execute("SELECT * FROM events WHERE status='Upcoming' ORDER BY event_date ASC LIMIT 5")
        upcoming_events = cur.fetchall()

        # Pending fees (with student names)
        cur.execute("""SELECT f.*, s.first_name, s.last_name
                       FROM fees f JOIN students s ON f.student_id=s.student_id
                       WHERE f.status IN ('Pending','Overdue') ORDER BY f.due_date ASC LIMIT 5""")
        pending_fees = cur.fetchall()

        # Recent assignments (for dashboard widget)
        cur.execute("""SELECT a.*, c.class_name, c.section, s.subject_name,
                              CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                       FROM assignments a
                       LEFT JOIN classes c ON a.class_id=c.class_id
                       LEFT JOIN subjects s ON a.subject_id=s.subject_id
                       LEFT JOIN teachers t ON a.teacher_id=t.teacher_id
                       WHERE a.status='Active'
                       ORDER BY a.due_date ASC LIMIT 5""")
        recent_assignments = cur.fetchall()

        # Today's attendance counts
        cur.execute("""SELECT
            COALESCE(SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END), 0) AS present,
            COALESCE(SUM(CASE WHEN status='Absent'  THEN 1 ELSE 0 END), 0) AS absent,
            COALESCE(SUM(CASE WHEN status='Late'    THEN 1 ELSE 0 END), 0) AS late,
            COUNT(*) AS total
            FROM attendance WHERE attendance_date = CURDATE()""")
        today_att = cur.fetchone()
        if not today_att or today_att['total'] is None:
            today_att = {'present': 0, 'absent': 0, 'late': 0, 'total': 0}

        # Fee collection — last 6 months for bar chart
        cur.execute("""SELECT
            DATE_FORMAT(payment_date, '%b %Y') AS month,
            COALESCE(SUM(amount_paid), 0)      AS total
            FROM fees
            WHERE payment_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
              AND status = 'Paid'
            GROUP BY DATE_FORMAT(payment_date, '%Y-%m')
            ORDER BY MIN(payment_date) ASC""")
        rows = cur.fetchall()
        fee_chart = [{'month': r['month'], 'total': float(r['total'])} for r in rows]
        # Always send at least one entry so the chart renders
        if not fee_chart:
            fee_chart = [{'month': 'No Data', 'total': 0}]

        cur.close()
    except Exception as e:
        flash(f'Dashboard warning: {e}', 'warning')
        # Don't clear session — show empty dashboard instead
        stats = {k: 0 for k in ['total_students','total_teachers','total_classes',
                                  'total_subjects','pending_fees','upcoming_events',
                                  'pending_complaints','today_present','available_books',
                                  'scheduled_classes','active_scholarships','monthly_collection']}
        recent_students = []
        notifications = []
        upcoming_events = []
        pending_fees = []
        recent_assignments = []
        today_att = {'present': 0, 'absent': 0, 'late': 0, 'total': 0}
        fee_chart = [{'month': 'No Data', 'total': 0}]

    return render_template('dashboard/index.html',
                           stats=stats,
                           recent_students=recent_students,
                           notifications=notifications,
                           upcoming_events=upcoming_events,
                           pending_fees=pending_fees,
                           recent_assignments=recent_assignments,
                           today_att=today_att,
                           fee_chart=fee_chart,
                           today=date.today().isoformat(),
                           present=int(today_att['present']),
                           absent=int(today_att['absent']),
                           late=int(today_att['late']))

# ════════════════════════════════════════════════════════════════════════════
# DIMENSION 1 — ACADEMIC
# ════════════════════════════════════════════════════════════════════════════

# ── STUDENTS ─────────────────────────────────────────────────────────────────
@app.route('/students')
@login_required
def students():
    search       = request.args.get('search', request.args.get('q', ''))
    status_filter = request.args.get('status', '')
    class_filter  = request.args.get('class_id', '')
    page          = int(request.args.get('page', 1))
    per_page      = 15
    cur = mysql.connection.cursor()
    query = """SELECT s.*, c.class_name, c.section
               FROM students s LEFT JOIN classes c ON s.class_id=c.class_id WHERE 1=1"""
    params = []
    if search:
        query += " AND (s.first_name LIKE %s OR s.last_name LIKE %s OR s.roll_number LIKE %s)"
        params += [f'%{search}%', f'%{search}%', f'%{search}%']
    if status_filter:
        query += " AND s.status=%s"
        params.append(status_filter)
    if class_filter:
        query += " AND s.class_id=%s"
        params.append(class_filter)
    # Count total
    count_query = query.replace("SELECT s.*, c.class_name, c.section", "SELECT COUNT(*) AS cnt", 1)
    cur.execute(count_query, params)
    total = cur.fetchone()['cnt']
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    query += " ORDER BY s.first_name LIMIT %s OFFSET %s"
    params += [per_page, (page - 1) * per_page]
    cur.execute(query, params)
    data = cur.fetchall()
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.close()
    return render_template('students/index.html', students=data, search=search,
                           status=status_filter, status_filter=status_filter,
                           class_filter=class_filter, classes=classes,
                           page=page, total_pages=total_pages, total=total)

@app.route('/students/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_student():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        photo_filename = None
        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            if file and file.filename and allowed_file(file.filename):
                photo_filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], photo_filename))
        try:
            cur.execute("""INSERT INTO students
                (roll_number, first_name, last_name, date_of_birth, gender, blood_group,
                 class_id, admission_date, admission_number, profile_photo, address, city,
                 phone, email, parent_name, parent_phone, parent_email, nationality, religion, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (f['roll_number'], f['first_name'], f['last_name'], f.get('date_of_birth') or None,
                 f['gender'], f.get('blood_group') or None, f.get('class_id') or None,
                 f['admission_date'], f.get('admission_number') or None, photo_filename,
                 f.get('address'), f.get('city'), f.get('phone'), f.get('email') or None,
                 f.get('parent_name'), f.get('parent_phone'), f.get('parent_email') or None,
                 f.get('nationality', 'Pakistani'), f.get('religion'), f.get('status', 'Active')))
            mysql.connection.commit()
            log_activity(session['user_id'], 'CREATE', 'Students', f"Added student {f['first_name']} {f['last_name']}")
            flash('Student added successfully!', 'success')
            cur.close()
            return redirect(url_for('students'))
        except MySQLdb.IntegrityError as e:
            mysql.connection.rollback()
            err_msg = str(e)
            if 'admission_number' in err_msg:
                flash(f"Error: Admission number '{f.get('admission_number')}' already exists. Please use a unique admission number.", 'danger')
            elif 'roll_number' in err_msg:
                flash(f"Error: Roll number '{f.get('roll_number')}' already exists in this class.", 'danger')
            elif 'email' in err_msg:
                flash(f"Error: Email '{f.get('email')}' is already registered.", 'danger')
            else:
                flash(f"Error: A student with these details already exists. Please check for duplicates.", 'danger')
            cur2 = mysql.connection.cursor()
            cur2.execute("SELECT * FROM classes ORDER BY class_name, section")
            classes = cur2.fetchall()
            cur2.close()
            cur.close()
            return render_template('students/add.html', classes=classes, form_data=f)
        except Exception as e:
            mysql.connection.rollback()
            flash(f"An unexpected error occurred: {str(e)}", 'danger')
            cur2 = mysql.connection.cursor()
            cur2.execute("SELECT * FROM classes ORDER BY class_name, section")
            classes = cur2.fetchall()
            cur2.close()
            cur.close()
            return render_template('students/add.html', classes=classes, form_data=f)
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.close()
    return render_template('students/add.html', classes=classes)

@app.route('/students/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_student(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE students SET roll_number=%s, first_name=%s, last_name=%s,
            date_of_birth=%s, gender=%s, blood_group=%s, class_id=%s, address=%s, city=%s,
            phone=%s, email=%s, parent_name=%s, parent_phone=%s, parent_email=%s,
            nationality=%s, religion=%s, status=%s WHERE student_id=%s""",
            (f['roll_number'], f['first_name'], f['last_name'], f.get('date_of_birth') or None,
             f['gender'], f.get('blood_group') or None, f.get('class_id') or None,
             f.get('address'), f.get('city'), f.get('phone'), f.get('email') or None,
             f.get('parent_name'), f.get('parent_phone'), f.get('parent_email') or None,
             f.get('nationality', 'Pakistani'), f.get('religion'), f.get('status', 'Active'), id))
        mysql.connection.commit()
        log_activity(session['user_id'], 'UPDATE', 'Students', f"Updated student ID {id}")
        flash('Student updated successfully!', 'success')
        cur.close()
        return redirect(url_for('students'))
    cur.execute("SELECT * FROM students WHERE student_id=%s", (id,))
    student = cur.fetchone()
    if not student:
        flash('Student not found.', 'danger')
        cur.close()
        return redirect(url_for('students'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.close()
    return render_template('students/edit.html', student=student, classes=classes)

@app.route('/students/view/<int:id>')
@login_required
def view_student(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT s.*, c.class_name, c.section FROM students s LEFT JOIN classes c ON s.class_id=c.class_id WHERE s.student_id=%s", (id,))
    student = cur.fetchone()
    if not student:
        flash('Student not found.', 'danger')
        cur.close()
        return redirect(url_for('students'))
    cur.execute("SELECT a.*, c.class_name FROM attendance a JOIN classes c ON a.class_id=c.class_id WHERE a.student_id=%s ORDER BY a.attendance_date DESC LIMIT 10", (id,))
    attendance = cur.fetchall()
    cur.execute("SELECT r.*, e.exam_name, s.subject_name FROM results r JOIN exams e ON r.exam_id=e.exam_id JOIN subjects s ON r.subject_id=s.subject_id WHERE r.student_id=%s ORDER BY r.created_at DESC", (id,))
    results = cur.fetchall()
    cur.execute("SELECT f.* FROM fees f WHERE f.student_id=%s ORDER BY f.due_date DESC LIMIT 10", (id,))
    fees = cur.fetchall()
    cur.execute("SELECT mr.* FROM medical_records mr WHERE mr.student_id=%s", (id,))
    medical = cur.fetchone()
    cur.close()
    # Attendance summary
    cur3 = mysql.connection.cursor()
    cur3.execute("""SELECT
        COUNT(*) AS total_days,
        SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) AS present_days,
        ROUND(SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END)*100.0/NULLIF(COUNT(*),0),1) AS pct
        FROM attendance WHERE student_id=%s""", (id,))
    att_summary = cur3.fetchone() or {'total_days':0,'present_days':0,'pct':0}
    cur3.close()
    return render_template('students/view.html', student=student, attendance=attendance,
                           results=results, fees=fees, medical=medical, att_summary=att_summary)

@app.route('/students/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_student(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM students WHERE student_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    log_activity(session['user_id'], 'DELETE', 'Students', f"Deleted student ID {id}")
    flash('Student deleted.', 'info')
    return redirect(url_for('students'))

# ── TEACHERS ──────────────────────────────────────────────────────────────────
@app.route('/teachers')
@login_required
def teachers():
    search = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    cur = mysql.connection.cursor()
    query = "SELECT * FROM teachers WHERE 1=1"
    params = []
    if search:
        query += " AND (first_name LIKE %s OR last_name LIKE %s OR employee_id LIKE %s OR specialization LIKE %s)"
        params += [f'%{search}%', f'%{search}%', f'%{search}%', f'%{search}%']
    query += " ORDER BY first_name LIMIT 15 OFFSET %s"
    params.append((page - 1) * 15)
    cur.execute(query, params)
    data = cur.fetchall()
    cur.execute("SELECT COUNT(*) AS cnt FROM teachers")
    total = cur.fetchone()['cnt']
    cur.close()
    return render_template('teachers/index.html', teachers=data, search=search, page=page, total=total)

@app.route('/teachers/view/<int:id>')
@login_required
def view_teacher(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM teachers WHERE teacher_id=%s", (id,))
    teacher = cur.fetchone()
    if not teacher:
        flash('Teacher not found.', 'danger')
        cur.close()
        return redirect(url_for('teachers'))
    cur.execute("""SELECT s.subject_name, c.class_name, c.section
                   FROM subjects s LEFT JOIN classes c ON s.class_id=c.class_id
                   WHERE s.teacher_id=%s""", (id,))
    subjects = cur.fetchall()
    cur.execute("""SELECT p.* FROM payroll p WHERE p.teacher_id=%s
                   ORDER BY p.created_at DESC LIMIT 12""", (id,))
    payroll_records = cur.fetchall()
    cur.close()
    return render_template('teachers/view.html', teacher=teacher,
                           subjects=subjects, payroll_records=payroll_records)

@app.route('/teachers/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_teacher():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        try:
            cur.execute("""INSERT INTO teachers
                (employee_id, first_name, last_name, date_of_birth, gender, qualification,
                 specialization, experience_years, joining_date, phone, email, address, salary, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (f['employee_id'], f['first_name'], f['last_name'], f.get('date_of_birth') or None,
                 f['gender'], f.get('qualification'), f.get('specialization'),
                 f.get('experience_years', 0) or 0, f['joining_date'], f.get('phone'),
                 f['email'], f.get('address'), f.get('salary', 0) or 0, f.get('status', 'Active')))
            mysql.connection.commit()
            cur.close()
            log_activity(session['user_id'], 'CREATE', 'Teachers', f"Added teacher {f['first_name']} {f['last_name']}")
            flash('Teacher added successfully!', 'success')
            return redirect(url_for('teachers'))
        except MySQLdb.IntegrityError as e:
            mysql.connection.rollback()
            err_msg = str(e)
            if 'employee_id' in err_msg:
                flash(f"Error: Employee ID '{f.get('employee_id')}' already exists. Please use a unique Employee ID.", 'danger')
            elif 'email' in err_msg:
                flash(f"Error: Email '{f.get('email')}' is already registered for another teacher.", 'danger')
            else:
                flash("Error: A teacher with these details already exists. Please check for duplicates.", 'danger')
            cur.close()
            return render_template('teachers/add.html', teacher=None, form_data=f)
        except Exception as e:
            mysql.connection.rollback()
            flash(f"An unexpected error occurred: {str(e)}", 'danger')
            cur.close()
            return render_template('teachers/add.html', teacher=None, form_data=f)
    return render_template('teachers/add.html', teacher=None)

@app.route('/teachers/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_teacher(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE teachers SET employee_id=%s, first_name=%s, last_name=%s,
            date_of_birth=%s, gender=%s, qualification=%s, specialization=%s,
            experience_years=%s, phone=%s, email=%s, address=%s, salary=%s, status=%s
            WHERE teacher_id=%s""",
            (f['employee_id'], f['first_name'], f['last_name'], f.get('date_of_birth') or None,
             f['gender'], f.get('qualification'), f.get('specialization'),
             f.get('experience_years', 0) or 0, f.get('phone'), f['email'],
             f.get('address'), f.get('salary', 0) or 0, f.get('status', 'Active'), id))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'UPDATE', 'Teachers', f"Updated teacher ID {id}")
        flash('Teacher updated!', 'success')
        return redirect(url_for('teachers'))
    cur.execute("SELECT * FROM teachers WHERE teacher_id=%s", (id,))
    teacher = cur.fetchone()
    cur.close()
    if not teacher:
        flash('Teacher not found.', 'danger')
        return redirect(url_for('teachers'))
    return render_template('teachers/add.html', teacher=teacher)

@app.route('/teachers/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_teacher(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM teachers WHERE teacher_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Teacher deleted.', 'info')
    return redirect(url_for('teachers'))

# ── CLASSES ───────────────────────────────────────────────────────────────────
@app.route('/classes')
@login_required
def classes():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT c.*, t.first_name, t.last_name,
                   (SELECT COUNT(*) FROM students s WHERE s.class_id=c.class_id AND s.status='Active') AS student_count
                   FROM classes c LEFT JOIN teachers t ON c.class_teacher_id=t.teacher_id
                   ORDER BY c.class_name, c.section""")
    data = cur.fetchall()
    cur.close()
    return render_template('classes/index.html', classes=data)

@app.route('/classes/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_class():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO classes (class_name, section, room_number, capacity, academic_year, class_teacher_id)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (f['class_name'], f['section'], f.get('room_number'),
                     f.get('capacity', 40) or 40, f['academic_year'], f.get('class_teacher_id') or None))
        mysql.connection.commit()
        cur.close()
        flash('Class added successfully!', 'success')
        return redirect(url_for('classes'))
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('classes/add.html', teachers=teachers)

@app.route('/classes/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_class(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM classes WHERE class_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Class deleted.', 'info')
    return redirect(url_for('classes'))

@app.route('/classes/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_class(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE classes SET class_name=%s, section=%s, room_number=%s,
                       capacity=%s, academic_year=%s, class_teacher_id=%s WHERE class_id=%s""",
                    (f['class_name'], f['section'], f.get('room_number') or None,
                     f.get('capacity', 40) or 40, f['academic_year'],
                     f.get('class_teacher_id') or None, id))
        mysql.connection.commit()
        cur.close()
        flash('Class updated successfully!', 'success')
        return redirect(url_for('classes'))
    cur.execute("SELECT * FROM classes WHERE class_id=%s", (id,))
    cls = cur.fetchone()
    if not cls:
        cur.close()
        flash('Class not found.', 'danger')
        return redirect(url_for('classes'))
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('classes/edit.html', cls=cls, teachers=teachers)

# ── SUBJECTS ──────────────────────────────────────────────────────────────────
@app.route('/subjects')
@login_required
def subjects():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT sub.*, c.class_name, c.section,
                          CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                   FROM subjects sub
                   LEFT JOIN classes c ON sub.class_id=c.class_id
                   LEFT JOIN teachers t ON sub.teacher_id=t.teacher_id
                   ORDER BY sub.subject_name""")
    data = cur.fetchall()
    cur.close()
    return render_template('subjects/index.html', subjects=data)

@app.route('/subjects/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_subject():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO subjects (subject_name, subject_code, class_id, teacher_id,
                       total_marks, passing_marks, subject_type) VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (f['subject_name'], f['subject_code'], f.get('class_id') or None,
                     f.get('teacher_id') or None, f.get('total_marks', 100) or 100,
                     f.get('passing_marks', 33) or 33, f.get('subject_type', 'Theory')))
        mysql.connection.commit()
        cur.close()
        flash('Subject added!', 'success')
        return redirect(url_for('subjects'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('subjects/add.html', classes=classes, teachers=teachers)

@app.route('/subjects/delete/<int:subject_id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_subject(subject_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM subjects WHERE subject_id=%s", (subject_id,))
    mysql.connection.commit()
    cur.close()
    flash('Subject deleted.', 'info')
    return redirect(url_for('subjects'))

@app.route('/subjects/view/<int:subject_id>')
@login_required
def view_subject(subject_id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT sub.*, c.class_name, c.section,
                          CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                   FROM subjects sub
                   LEFT JOIN classes c ON sub.class_id=c.class_id
                   LEFT JOIN teachers t ON sub.teacher_id=t.teacher_id
                   WHERE sub.subject_id=%s""", (subject_id,))
    subject = cur.fetchone()
    if not subject:
        cur.close()
        flash('Subject not found.', 'danger')
        return redirect(url_for('subjects'))
    # Assignments linked to this subject
    cur.execute("""SELECT a.*, c.class_name, c.section
                   FROM assignments a
                   LEFT JOIN classes c ON a.class_id=c.class_id
                   WHERE a.subject_id=%s ORDER BY a.due_date DESC""", (subject_id,))
    assignments = cur.fetchall()
    # Exams linked to this subject
    cur.execute("""SELECT e.*, c.class_name, c.section
                   FROM exams e
                   LEFT JOIN classes c ON e.class_id=c.class_id
                   WHERE e.subject_id=%s ORDER BY e.exam_date DESC""", (subject_id,))
    exams = cur.fetchall()
    cur.close()
    return render_template('subjects/view.html', subject=subject,
                           assignments=assignments, exams=exams,
                           today=date.today().isoformat())

@app.route('/subjects/edit/<int:subject_id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_subject(subject_id):
    id = subject_id
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE subjects SET subject_name=%s, subject_code=%s, class_id=%s,
                       teacher_id=%s, total_marks=%s, passing_marks=%s, subject_type=%s
                       WHERE subject_id=%s""",
                    (f['subject_name'], f['subject_code'], f.get('class_id') or None,
                     f.get('teacher_id') or None, f.get('total_marks', 100) or 100,
                     f.get('passing_marks', 33) or 33, f.get('subject_type', 'Theory'), id))
        mysql.connection.commit()
        cur.close()
        flash('Subject updated successfully!', 'success')
        return redirect(url_for('subjects'))
    cur.execute("SELECT * FROM subjects WHERE subject_id=%s", (id,))
    subject = cur.fetchone()
    if not subject:
        cur.close()
        flash('Subject not found.', 'danger')
        return redirect(url_for('subjects'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('subjects/edit.html', subject=subject, classes=classes, teachers=teachers)

# ── ATTENDANCE ────────────────────────────────────────────────────────────────
@app.route('/attendance', methods=['GET', 'POST'])
@login_required
def attendance():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        class_id  = request.form.get('class_id')
        att_date  = request.form.get('attendance_date')
        students  = request.form.getlist('student_id')
        statuses  = request.form.getlist('status')
        remarks_l = request.form.getlist('remarks')
        for sid, stat, rem in zip(students, statuses, remarks_l):
            cur.execute("""INSERT INTO attendance (student_id, class_id, attendance_date, status, remarks, recorded_by)
                           VALUES (%s,%s,%s,%s,%s,%s)
                           ON DUPLICATE KEY UPDATE status=%s, remarks=%s""",
                        (sid, class_id, att_date, stat, rem, session['user_id'], stat, rem))
        mysql.connection.commit()
        log_activity(session['user_id'], 'RECORD', 'Attendance', f"Attendance for class {class_id} on {att_date}")
        flash('Attendance saved successfully!', 'success')
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    selected_class = request.args.get('class_id') or request.form.get('class_id')
    selected_date  = request.args.get('date', date.today().isoformat())
    students_list  = []
    existing_att   = {}
    if selected_class:
        cur.execute("""SELECT s.student_id, s.first_name, s.last_name, s.roll_number
                       FROM students s WHERE s.class_id=%s AND s.status='Active'
                       ORDER BY s.roll_number""", (selected_class,))
        students_list = cur.fetchall()
        cur.execute("""SELECT student_id, status, remarks FROM attendance
                       WHERE class_id=%s AND attendance_date=%s""", (selected_class, selected_date))
        for row in cur.fetchall():
            existing_att[row['student_id']] = row
    cur.close()
    # Merge existing attendance status into student list for template
    students_att = []
    for st in students_list:
        rec = existing_att.get(st['student_id'], {})
        students_att.append({**st, 'att_status': rec.get('status', ''), 'att_remarks': rec.get('remarks', '')})
    return render_template('attendance/index.html', classes=classes,
                           students=students_list, students_att=students_att,
                           selected_class=selected_class,
                           selected_date=selected_date, att_date=selected_date,
                           existing_att=existing_att)

# ── EXAMS ─────────────────────────────────────────────────────────────────────
@app.route('/exams')
@login_required
def exams():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT e.*, c.class_name, c.section, s.subject_name
                   FROM exams e LEFT JOIN classes c ON e.class_id=c.class_id
                   LEFT JOIN subjects s ON e.subject_id=s.subject_id
                   ORDER BY e.exam_date DESC""")
    data = cur.fetchall()
    cur.close()
    return render_template('exams/index.html', exams=data)

@app.route('/exams/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def add_exam():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO exams (exam_name, exam_type, class_id, subject_id, exam_date,
                       start_time, end_time, total_marks, passing_marks, exam_hall, academic_year, status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['exam_name'], f['exam_type'], f.get('class_id') or None,
                     f.get('subject_id') or None, f['exam_date'], f.get('start_time') or None,
                     f.get('end_time') or None, f['total_marks'], f['passing_marks'],
                     f.get('exam_hall'), f.get('academic_year', app.config['ACADEMIC_YEAR']),
                     f.get('status', 'Scheduled')))
        mysql.connection.commit()
        cur.close()
        flash('Exam scheduled successfully!', 'success')
        return redirect(url_for('exams'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.close()
    return render_template('exams/add.html', classes=classes, subjects=subjects)

@app.route('/exams/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_exam(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM exams WHERE exam_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Exam deleted.', 'info')
    return redirect(url_for('exams'))

@app.route('/exams/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def edit_exam(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE exams SET exam_name=%s, exam_type=%s, class_id=%s, subject_id=%s,
                       exam_date=%s, start_time=%s, end_time=%s, total_marks=%s, passing_marks=%s,
                       exam_hall=%s, academic_year=%s, status=%s WHERE exam_id=%s""",
                    (f['exam_name'], f['exam_type'], f.get('class_id') or None,
                     f.get('subject_id') or None, f['exam_date'], f.get('start_time') or None,
                     f.get('end_time') or None, f['total_marks'], f['passing_marks'],
                     f.get('exam_hall'), f.get('academic_year', app.config['ACADEMIC_YEAR']),
                     f.get('status', 'Scheduled'), id))
        mysql.connection.commit()
        cur.close()
        flash('Exam updated successfully!', 'success')
        return redirect(url_for('exams'))
    cur.execute("SELECT * FROM exams WHERE exam_id=%s", (id,))
    exam = cur.fetchone()
    if not exam:
        cur.close()
        flash('Exam not found.', 'danger')
        return redirect(url_for('exams'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.close()
    return render_template('exams/edit.html', exam=exam, classes=classes, subjects=subjects)

# ── RESULTS ───────────────────────────────────────────────────────────────────
@app.route('/results')
@login_required
def results():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT r.*, e.exam_name, e.exam_type, e.total_marks,
                   s.first_name, s.last_name, s.roll_number, sub.subject_name
                   FROM results r
                   JOIN exams e ON r.exam_id=e.exam_id
                   JOIN students s ON r.student_id=s.student_id
                   JOIN subjects sub ON r.subject_id=sub.subject_id
                   ORDER BY r.created_at DESC""")
    data = cur.fetchall()
    cur.close()
    return render_template('results/index.html', results=data)

@app.route('/results/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def add_result():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        marks   = float(f.get('marks_obtained', 0) or 0)
        total   = float(f.get('total_marks', 100) or 100)
        passing = float(f.get('passing_marks', 33) or 33)
        pct = (marks / total * 100) if total > 0 else 0
        if pct >= 80:   grade = 'A+'
        elif pct >= 70: grade = 'A'
        elif pct >= 60: grade = 'B'
        elif pct >= 50: grade = 'C'
        elif pct >= 40: grade = 'D'
        else:           grade = 'F'
        is_pass = marks >= passing
        cur.execute("""INSERT INTO results (exam_id, student_id, subject_id, marks_obtained, grade, remarks, is_pass)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)
                       ON DUPLICATE KEY UPDATE marks_obtained=%s, grade=%s, remarks=%s, is_pass=%s""",
                    (f['exam_id'], f['student_id'], f['subject_id'], marks, grade,
                     f.get('remarks'), is_pass, marks, grade, f.get('remarks'), is_pass))
        mysql.connection.commit()
        cur.close()
        flash('Result saved successfully!', 'success')
        return redirect(url_for('results'))
    cur.execute("SELECT * FROM exams ORDER BY exam_date DESC")
    exams = cur.fetchall()
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.close()
    return render_template('results/add.html', exams=exams, students=students, subjects=subjects)

@app.route('/results/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_result(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM results WHERE result_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Result deleted.', 'info')
    return redirect(url_for('results'))

# ── ASSIGNMENTS ───────────────────────────────────────────────────────────────
@app.route('/assignments')
@login_required
def assignments():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT a.*, c.class_name, c.section, s.subject_name, t.first_name, t.last_name
                   FROM assignments a
                   LEFT JOIN classes c ON a.class_id=c.class_id
                   LEFT JOIN subjects s ON a.subject_id=s.subject_id
                   LEFT JOIN teachers t ON a.teacher_id=t.teacher_id
                   ORDER BY a.due_date DESC""")
    data = cur.fetchall()
    cur.close()
    return render_template('assignments/index.html', assignments=data, today=date.today())

@app.route('/assignments/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def add_assignment():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        attachment = None
        if 'file_attachment' in request.files:
            file = request.files['file_attachment']
            if file and file.filename and allowed_file(file.filename):
                attachment = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], attachment))
        cur.execute("""INSERT INTO assignments (title, description, subject_id, class_id, teacher_id,
                       assigned_date, due_date, total_marks, file_attachment, status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['title'], f.get('description'), f.get('subject_id') or None,
                     f['class_id'], f.get('teacher_id') or None, f['assigned_date'],
                     f['due_date'], f.get('total_marks', 10) or 10, attachment, f.get('status', 'Active')))
        mysql.connection.commit()
        cur.close()
        flash('Assignment added!', 'success')
        return redirect(url_for('assignments'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT sub.*, c.class_name, c.section FROM subjects sub LEFT JOIN classes c ON sub.class_id=c.class_id ORDER BY sub.subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('assignments/add.html', classes=classes, subjects=subjects, teachers=teachers,
                           today=date.today().isoformat())

@app.route('/assignments/view/<int:id>')
@login_required
def view_assignment(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT a.*, c.class_name, c.section, s.subject_name, t.first_name, t.last_name
                   FROM assignments a LEFT JOIN classes c ON a.class_id=c.class_id
                   LEFT JOIN subjects s ON a.subject_id=s.subject_id
                   LEFT JOIN teachers t ON a.teacher_id=t.teacher_id
                   WHERE a.assignment_id=%s""", (id,))
    assignment = cur.fetchone()
    if not assignment:
        flash('Assignment not found.', 'danger')
        cur.close()
        return redirect(url_for('assignments'))
    cur.execute("""SELECT sub.*, st.first_name, st.last_name, st.roll_number
                   FROM assignment_submissions sub
                   JOIN students st ON sub.student_id=st.student_id
                   WHERE sub.assignment_id=%s ORDER BY sub.submission_date""", (id,))
    submissions = cur.fetchall()
    cur.close()
    return render_template('assignments/view.html', assignment=assignment, submissions=submissions,
                           today=date.today().isoformat())

@app.route('/assignments/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_assignment(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM assignments WHERE assignment_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Assignment deleted.', 'info')
    return redirect(url_for('assignments'))

@app.route('/assignments/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def edit_assignment(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        attachment = None
        if 'file_attachment' in request.files:
            file = request.files['file_attachment']
            if file and file.filename and allowed_file(file.filename):
                attachment = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], attachment))
        if attachment:
            cur.execute("""UPDATE assignments SET title=%s, description=%s, subject_id=%s,
                           class_id=%s, teacher_id=%s, assigned_date=%s, due_date=%s,
                           total_marks=%s, file_attachment=%s, status=%s
                           WHERE assignment_id=%s""",
                        (f['title'], f.get('description'), f.get('subject_id') or None,
                         f['class_id'], f.get('teacher_id') or None, f['assigned_date'],
                         f['due_date'], f.get('total_marks', 10) or 10, attachment,
                         f.get('status', 'Active'), id))
        else:
            cur.execute("""UPDATE assignments SET title=%s, description=%s, subject_id=%s,
                           class_id=%s, teacher_id=%s, assigned_date=%s, due_date=%s,
                           total_marks=%s, status=%s
                           WHERE assignment_id=%s""",
                        (f['title'], f.get('description'), f.get('subject_id') or None,
                         f['class_id'], f.get('teacher_id') or None, f['assigned_date'],
                         f['due_date'], f.get('total_marks', 10) or 10,
                         f.get('status', 'Active'), id))
        mysql.connection.commit()
        cur.close()
        flash('Assignment updated successfully!', 'success')
        return redirect(url_for('assignments'))
    cur.execute("""SELECT a.*, c.class_name, c.section, s.subject_name
                   FROM assignments a
                   LEFT JOIN classes c ON a.class_id=c.class_id
                   LEFT JOIN subjects s ON a.subject_id=s.subject_id
                   WHERE a.assignment_id=%s""", (id,))
    assignment = cur.fetchone()
    if not assignment:
        cur.close()
        flash('Assignment not found.', 'danger')
        return redirect(url_for('assignments'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT sub.*, c.class_name, c.section FROM subjects sub LEFT JOIN classes c ON sub.class_id=c.class_id ORDER BY sub.subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('assignments/add.html', assignment=assignment,
                           classes=classes, subjects=subjects, teachers=teachers,
                           today=date.today().isoformat())

# ── TIMETABLE ─────────────────────────────────────────────────────────────────
@app.route('/timetable')
@login_required
def timetable():
    cur = mysql.connection.cursor()
    class_filter = request.args.get('class_id', '').strip()

    # Always load classes for the dropdown
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()

    if class_filter:
        cur.execute("""SELECT tt.*, c.class_name, c.section, s.subject_name,
                              CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                       FROM timetable tt
                       LEFT JOIN classes c ON tt.class_id=c.class_id
                       LEFT JOIN subjects s ON tt.subject_id=s.subject_id
                       LEFT JOIN teachers t ON tt.teacher_id=t.teacher_id
                       WHERE tt.class_id=%s
                       ORDER BY FIELD(tt.day_of_week,'Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'), tt.start_time""",
                    (class_filter,))
    else:
        cur.execute("""SELECT tt.*, c.class_name, c.section, s.subject_name,
                              CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                       FROM timetable tt
                       LEFT JOIN classes c ON tt.class_id=c.class_id
                       LEFT JOIN subjects s ON tt.subject_id=s.subject_id
                       LEFT JOIN teachers t ON tt.teacher_id=t.teacher_id
                       ORDER BY FIELD(tt.day_of_week,'Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'), tt.start_time""")

    raw = cur.fetchall()
    cur.close()

    # Convert timedelta start_time/end_time to HH:MM strings for display
    import datetime
    items = []
    for row in raw:
        row = dict(row) if hasattr(row, 'keys') else dict(zip(
            ['timetable_id','class_id','subject_id','teacher_id','day_of_week',
             'start_time','end_time','room_number','academic_year',
             'class_name','section','subject_name','teacher_name'], row))
        for field in ('start_time', 'end_time'):
            val = row.get(field)
            if isinstance(val, datetime.timedelta):
                total = int(val.total_seconds())
                row[field] = '{:02d}:{:02d}'.format(total // 3600, (total % 3600) // 60)
            elif hasattr(val, 'strftime'):
                row[field] = val.strftime('%H:%M')
        items.append(row)

    return render_template('timetable/index.html',
                           items=items,
                           classes=classes,
                           class_filter=class_filter)

@app.route('/timetable/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_timetable():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO timetable (class_id, subject_id, teacher_id, day_of_week,
                       start_time, end_time, room_number, academic_year) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['class_id'], f['subject_id'], f.get('teacher_id') or None,
                     f['day_of_week'], f['start_time'], f['end_time'],
                     f.get('room_number'), f.get('academic_year', app.config['ACADEMIC_YEAR'])))
        mysql.connection.commit()
        cur.close()
        flash('Timetable entry added!', 'success')
        return redirect(url_for('timetable'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('timetable/add.html', classes=classes, subjects=subjects, teachers=teachers)

@app.route('/timetable/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_timetable(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM timetable WHERE timetable_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Timetable entry deleted.', 'info')
    return redirect(url_for('timetable'))

@app.route('/timetable/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_timetable(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE timetable SET class_id=%s, subject_id=%s, teacher_id=%s,
                       day_of_week=%s, start_time=%s, end_time=%s, room_number=%s, academic_year=%s
                       WHERE timetable_id=%s""",
                    (f['class_id'], f.get('subject_id') or None, f.get('teacher_id') or None,
                     f['day_of_week'], f['start_time'], f['end_time'],
                     f.get('room_number') or None, f.get('academic_year') or None, id))
        mysql.connection.commit()
        cur.close()
        flash('Timetable entry updated!', 'success')
        return redirect(url_for('timetable'))
    cur.execute("SELECT * FROM timetable WHERE timetable_id=%s", (id,))
    entry = cur.fetchone()
    if not entry:
        cur.close()
        flash('Entry not found.', 'danger')
        return redirect(url_for('timetable'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('timetable/edit.html', entry=entry, classes=classes, subjects=subjects, teachers=teachers)

# ── ONLINE CLASSES ────────────────────────────────────────────────────────────
@app.route('/online-classes')
@login_required
def online_classes():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT oc.*, c.class_name, c.section, s.subject_name, t.first_name, t.last_name
                   FROM online_classes oc
                   LEFT JOIN classes c ON oc.class_id=c.class_id
                   LEFT JOIN subjects s ON oc.subject_id=s.subject_id
                   LEFT JOIN teachers t ON oc.teacher_id=t.teacher_id
                   ORDER BY oc.scheduled_datetime DESC""")
    data = cur.fetchall()
    cur.close()
    return render_template('online_classes/index.html', sessions=data)

@app.route('/online-classes/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def add_online_class():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO online_classes (title, class_id, subject_id, teacher_id,
                       meeting_link, platform, scheduled_datetime, duration_minutes, status, notes)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['title'], f.get('class_id') or None, f.get('subject_id') or None,
                     f.get('teacher_id') or None, f.get('meeting_link'), f.get('platform', 'Zoom'),
                     f['scheduled_datetime'], f.get('duration_minutes', 60) or 60,
                     f.get('status', 'Scheduled'), f.get('notes')))
        mysql.connection.commit()
        cur.close()
        flash('Online class scheduled!', 'success')
        return redirect(url_for('online_classes'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('online_classes/add.html', classes=classes, subjects=subjects, teachers=teachers, session_obj=None)

@app.route('/online-classes/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def edit_online_class(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE online_classes SET title=%s, class_id=%s, subject_id=%s, teacher_id=%s,
                       meeting_link=%s, recording_link=%s, platform=%s, scheduled_datetime=%s,
                       duration_minutes=%s, status=%s, notes=%s
                       WHERE session_id=%s""",
                    (f['title'], f.get('class_id') or None, f.get('subject_id') or None,
                     f.get('teacher_id') or None, f.get('meeting_link'), f.get('recording_link'),
                     f.get('platform', 'Zoom'), f['scheduled_datetime'],
                     f.get('duration_minutes', 60) or 60, f.get('status', 'Scheduled'),
                     f.get('notes'), id))
        mysql.connection.commit()
        cur.close()
        flash('Online class updated!', 'success')
        return redirect(url_for('online_classes'))
    cur.execute("SELECT * FROM online_classes WHERE session_id=%s", (id,))
    session_obj = cur.fetchone()
    if not session_obj:
        cur.close()
        flash('Class not found.', 'danger')
        return redirect(url_for('online_classes'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.execute("SELECT * FROM subjects ORDER BY subject_name")
    subjects = cur.fetchall()
    cur.execute("SELECT * FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    return render_template('online_classes/add.html', classes=classes, subjects=subjects, teachers=teachers, session_obj=session_obj)

@app.route('/online-classes/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_online_class(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM online_classes WHERE session_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Session deleted.', 'info')
    return redirect(url_for('online_classes'))

# ════════════════════════════════════════════════════════════════════════════
# DIMENSION 2 — ADMINISTRATIVE
# ════════════════════════════════════════════════════════════════════════════

# ── PARENTS ───────────────────────────────────────────────────────────────────
@app.route('/parents')
@login_required
def parents():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT p.*, GROUP_CONCAT(CONCAT(s.first_name,' ',s.last_name) SEPARATOR ', ') AS children
                   FROM parents p
                   LEFT JOIN student_parent sp ON p.parent_id=sp.parent_id
                   LEFT JOIN students s ON sp.student_id=s.student_id
                   GROUP BY p.parent_id ORDER BY p.first_name""")
    data = cur.fetchall()
    cur.close()
    return render_template('parents/index.html', parents=data)

@app.route('/parents/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_parent():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO parents (first_name, last_name, relation, phone, email,
                       occupation, annual_income, address, national_id)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['first_name'], f['last_name'], f['relation'], f['phone'],
                     f.get('email') or None, f.get('occupation'),
                     f.get('annual_income') or None, f.get('address'), f.get('national_id')))
        parent_id = cur.lastrowid
        for sid in request.form.getlist('student_ids'):
            if sid:
                cur.execute("INSERT IGNORE INTO student_parent (student_id, parent_id) VALUES (%s,%s)", (sid, parent_id))
        mysql.connection.commit()
        cur.close()
        flash('Parent added successfully!', 'success')
        return redirect(url_for('parents'))
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.close()
    return render_template('parents/add.html', students=students)

@app.route('/parents/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_parent(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM parents WHERE parent_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Parent record deleted.', 'info')
    return redirect(url_for('parents'))

@app.route('/parents/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_parent(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE parents SET first_name=%s, last_name=%s, relation=%s,
                       phone=%s, email=%s, occupation=%s, annual_income=%s, national_id=%s, address=%s
                       WHERE parent_id=%s""",
                    (f['first_name'], f['last_name'], f['relation'], f['phone'],
                     f.get('email') or None, f.get('occupation') or None,
                     f.get('annual_income') or None, f.get('national_id') or None,
                     f.get('address') or None, id))
        # Update student links: remove old, insert new
        cur.execute("DELETE FROM student_parent WHERE parent_id=%s", (id,))
        for sid in request.form.getlist('student_ids'):
            if sid:
                cur.execute("INSERT IGNORE INTO student_parent (student_id, parent_id) VALUES (%s,%s)", (sid, id))
        mysql.connection.commit()
        cur.close()
        flash('Parent record updated!', 'success')
        return redirect(url_for('parents'))
    cur.execute("SELECT * FROM parents WHERE parent_id=%s", (id,))
    parent = cur.fetchone()
    if not parent:
        cur.close()
        flash('Parent not found.', 'danger')
        return redirect(url_for('parents'))
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.execute("SELECT student_id FROM student_parent WHERE parent_id=%s", (id,))
    linked = [r['student_id'] for r in cur.fetchall()]
    cur.close()
    return render_template('parents/edit.html', parent=parent, students=students, linked=linked)

# ── LIBRARY ───────────────────────────────────────────────────────────────────
@app.route('/library')
@login_required
def library():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM library_books ORDER BY title")
    data = cur.fetchall()
    cur.close()
    search = request.args.get('search', '')
    return render_template('library/index.html', books=data, items=data, search=search,
                           total=len(data))

@app.route('/library/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def add_book():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        total = int(f.get('total_copies', 1) or 1)
        avail = int(f.get('available_copies', total) or total)
        try:
            cur.execute("""INSERT INTO library_books (isbn, title, author, publisher, edition,
                           publication_year, category, total_copies, available_copies, location, price, added_date, status)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (f.get('isbn') or None, f['title'], f.get('author'), f.get('publisher'),
                         f.get('edition'), f.get('publication_year') or None, f.get('category'),
                         total, avail, f.get('location'), f.get('price') or None,
                         date.today(), f.get('status', 'Available')))
            mysql.connection.commit()
            cur.close()
            flash('Book added to library!', 'success')
            return redirect(url_for('library'))
        except MySQLdb.IntegrityError as e:
            mysql.connection.rollback()
            err_msg = str(e)
            if 'isbn' in err_msg:
                flash(f"Error: A book with ISBN '{f.get('isbn')}' already exists in the library. Please use a different ISBN or leave it blank.", 'danger')
            else:
                flash("Error: This book entry already exists. Please check for duplicates.", 'danger')
            cur.close()
            return render_template('library/add.html', form_data=f)
        except Exception as e:
            mysql.connection.rollback()
            flash(f"An unexpected error occurred: {str(e)}", 'danger')
            cur.close()
            return render_template('library/add.html', form_data=f)
    return render_template('library/add.html')

@app.route('/library/issue', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def issue_book():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        issue_to = f.get('issue_to', 'user')
        book_id = f['book_id']
        issue_date = f['issue_date']
        due_date = f['due_date']
        if issue_to == 'student':
            student_id = f.get('student_id')
            # Try to find linked user account
            cur.execute("SELECT user_id FROM users WHERE reference_id=%s AND role='Student' LIMIT 1", (student_id,))
            row = cur.fetchone()
            if row:
                uid = row['user_id']
            else:
                # No linked user — check if book_issues has a student_id column
                cur.execute("SHOW COLUMNS FROM book_issues LIKE 'student_id'")
                has_col = cur.fetchone()
                if has_col:
                    cur.execute("""INSERT INTO book_issues (book_id, student_id, issue_date, due_date, issued_by, status)
                                   VALUES (%s,%s,%s,%s,%s,'Issued')""",
                                (book_id, student_id, issue_date, due_date, session['user_id']))
                    cur.execute("UPDATE library_books SET available_copies=GREATEST(0,available_copies-1) WHERE book_id=%s", (book_id,))
                    mysql.connection.commit()
                    cur.close()
                    flash('Book allocated to student successfully!', 'success')
                    return redirect(url_for('issued_books'))
                else:
                    cur.close()
                    flash('Student has no linked user account. Cannot allocate book.', 'warning')
                    return redirect(url_for('issue_book'))
            cur.execute("""INSERT INTO book_issues (book_id, user_id, issue_date, due_date, issued_by, status)
                           VALUES (%s,%s,%s,%s,%s,'Issued')""",
                        (book_id, uid, issue_date, due_date, session['user_id']))
        elif issue_to == 'teacher':
            teacher_id = f.get('teacher_id')
            if not teacher_id:
                cur.close()
                flash('Please select a teacher.', 'warning')
                return redirect(url_for('issue_book'))
            cur.execute("""INSERT INTO book_issues (book_id, teacher_id, issue_date, due_date, issued_by, status)
                           VALUES (%s,%s,%s,%s,%s,'Issued')""",
                        (book_id, teacher_id, issue_date, due_date, session['user_id']))
        else:
            uid = f.get('user_id')
            cur.execute("""INSERT INTO book_issues (book_id, user_id, issue_date, due_date, issued_by, status)
                           VALUES (%s,%s,%s,%s,%s,'Issued')""",
                        (book_id, uid, issue_date, due_date, session['user_id']))
        cur.execute("UPDATE library_books SET available_copies=GREATEST(0,available_copies-1) WHERE book_id=%s", (book_id,))
        mysql.connection.commit()
        cur.close()
        flash('Book issued successfully!', 'success')
        return redirect(url_for('issued_books'))
    cur.execute("SELECT * FROM library_books WHERE available_copies>0 ORDER BY title")
    books = cur.fetchall()
    cur.execute("SELECT * FROM users WHERE is_active=1 ORDER BY username")
    users = cur.fetchall()
    cur.execute("SELECT student_id, first_name, last_name, roll_number FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.execute("SELECT teacher_id, first_name, last_name, employee_id, specialization FROM teachers WHERE status='Active' ORDER BY first_name")
    teachers = cur.fetchall()
    cur.close()
    from datetime import date, timedelta
    today_str = date.today().isoformat()
    due_str = (date.today() + timedelta(days=14)).isoformat()
    return render_template('library/issue.html', books=books, users=users,
                           students=students, teachers=teachers, today=today_str, due_default=due_str)

@app.route('/library/delete/<int:book_id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def delete_book(book_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM library_books WHERE book_id=%s", (book_id,))
    mysql.connection.commit()
    cur.close()
    flash('Book deleted.', 'info')
    return redirect(url_for('library'))

@app.route('/library/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def edit_book(book_id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        total = int(f.get('total_copies', 1) or 1)
        cur.execute("""UPDATE library_books SET isbn=%s, title=%s, author=%s, publisher=%s,
                       edition=%s, publication_year=%s, category=%s, total_copies=%s,
                       available_copies=%s, location=%s, price=%s, status=%s WHERE book_id=%s""",
                    (f.get('isbn') or None, f['title'], f.get('author'), f.get('publisher'),
                     f.get('edition'), f.get('publication_year') or None, f.get('category'),
                     total, f.get('available_copies', total),
                     f.get('location'), f.get('price') or None,
                     f.get('status', 'Available'), book_id))
        mysql.connection.commit()
        cur.close()
        flash('Book updated successfully!', 'success')
        return redirect(url_for('library'))
    cur.execute("SELECT * FROM library_books WHERE book_id=%s", (book_id,))
    book = cur.fetchone()
    cur.close()
    if not book:
        flash('Book not found.', 'danger')
        return redirect(url_for('library'))
    return render_template('library/edit.html', book=book)

# ── HOSTEL ────────────────────────────────────────────────────────────────────
@app.route('/hostel')
@login_required
def hostel():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM hostel ORDER BY hostel_name")
    data = cur.fetchall()
    cur.close()
    return render_template('hostel/index.html', hostels=data, items=data)

@app.route('/hostel/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_hostel():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO hostel (hostel_name, hostel_type, total_rooms, total_capacity,
                       warden_name, warden_phone, facilities, monthly_fee)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['hostel_name'], f['hostel_type'], f['total_rooms'], f['total_capacity'],
                     f.get('warden_name'), f.get('warden_phone'), f.get('facilities'),
                     f.get('monthly_fee') or None))
        mysql.connection.commit()
        cur.close()
        flash('Hostel added!', 'success')
        return redirect(url_for('hostel'))
    return render_template('hostel/add.html')

@app.route('/hostel/rooms/<int:hostel_id>')
@login_required
def hostel_rooms(hostel_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM hostel WHERE hostel_id=%s", (hostel_id,))
    hostel = cur.fetchone()
    cur.execute("SELECT * FROM hostel_rooms WHERE hostel_id=%s ORDER BY room_number", (hostel_id,))
    rooms = cur.fetchall()
    cur.close()
    return render_template('hostel/rooms.html', hostel=hostel, hostel_info=hostel, rooms=rooms)

@app.route('/hostel/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_hostel(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM hostel WHERE hostel_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Hostel deleted.', 'info')
    return redirect(url_for('hostel'))

@app.route('/hostel/edit/<int:hostel_id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_hostel(hostel_id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE hostel SET hostel_name=%s, hostel_type=%s, total_rooms=%s,
                       total_capacity=%s, warden_name=%s, warden_phone=%s, facilities=%s, monthly_fee=%s
                       WHERE hostel_id=%s""",
                    (f['hostel_name'], f['hostel_type'], f['total_rooms'], f['total_capacity'],
                     f.get('warden_name'), f.get('warden_phone'), f.get('facilities'),
                     f.get('monthly_fee') or None, hostel_id))
        mysql.connection.commit()
        cur.close()
        flash('Hostel updated!', 'success')
        return redirect(url_for('hostel'))
    cur.execute("SELECT * FROM hostel WHERE hostel_id=%s", (hostel_id,))
    hostel = cur.fetchone()
    cur.close()
    if not hostel:
        flash('Hostel not found.', 'danger')
        return redirect(url_for('hostel'))
    return render_template('hostel/edit.html', hostel=hostel)

# ── TRANSPORT ─────────────────────────────────────────────────────────────────
@app.route('/transport')
@login_required
def transport():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM transport ORDER BY route_name")
    data = cur.fetchall()
    cur.close()
    return render_template('transport/index.html', vehicles=data, items=data)

@app.route('/transport/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_transport():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO transport (vehicle_number, vehicle_type, route_name, route_details,
                       capacity, driver_name, driver_phone, driver_license, conductor_name,
                       conductor_phone, gps_tracking_id, monthly_fee, status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['vehicle_number'], f.get('vehicle_type', 'Bus'), f['route_name'],
                     f.get('route_details'), f['capacity'], f.get('driver_name'),
                     f.get('driver_phone'), f.get('driver_license'), f.get('conductor_name'),
                     f.get('conductor_phone'), f.get('gps_tracking_id'),
                     f.get('monthly_fee') or None, f.get('status', 'Active')))
        mysql.connection.commit()
        cur.close()
        flash('Vehicle/Route added!', 'success')
        return redirect(url_for('transport'))
    return render_template('transport/add.html')

@app.route('/transport/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_transport(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM transport WHERE vehicle_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Vehicle deleted.', 'info')
    return redirect(url_for('transport'))

# ── EVENTS ────────────────────────────────────────────────────────────────────
@app.route('/events')
@login_required
def events():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM events ORDER BY event_date DESC")
    data = cur.fetchall()
    cur.close()
    return render_template('events/index.html', events=data, items=data)

@app.route('/events/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_event():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO events (event_name, event_type, description, event_date, end_date,
                       start_time, end_time, venue, organizer, is_public, status, created_by)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['event_name'], f['event_type'], f.get('description'), f['event_date'],
                     f.get('end_date') or None, f.get('start_time') or None, f.get('end_time') or None,
                     f.get('venue'), f.get('organizer'), 1 if f.get('is_public') else 0,
                     f.get('status', 'Upcoming'), session['user_id']))
        mysql.connection.commit()
        cur.close()
        flash('Event added!', 'success')
        return redirect(url_for('events'))
    return render_template('events/add.html')

@app.route('/events/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_event(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM events WHERE event_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Event deleted.', 'info')
    return redirect(url_for('events'))

@app.route('/events/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_event(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE events SET event_name=%s, event_type=%s, event_date=%s,
                       venue=%s, organizer=%s, description=%s, status=%s WHERE event_id=%s""",
                    (f['event_name'], f.get('event_type', 'Academic'), f['event_date'],
                     f.get('venue') or None, f.get('organizer') or None,
                     f.get('description') or None, f.get('status', 'Upcoming'), id))
        mysql.connection.commit()
        cur.close()
        flash('Event updated successfully!', 'success')
        return redirect(url_for('events'))
    cur.execute("SELECT * FROM events WHERE event_id=%s", (id,))
    event = cur.fetchone()
    if not event:
        cur.close()
        flash('Event not found.', 'danger')
        return redirect(url_for('events'))
    cur.close()
    return render_template('events/edit.html', event=event)

# ── INVENTORY ─────────────────────────────────────────────────────────────────
@app.route('/inventory')
@login_required
def inventory():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM inventory ORDER BY item_name")
    data = cur.fetchall()
    cur.close()
    return render_template('inventory/index.html', items=data)

@app.route('/inventory/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_inventory():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO inventory (item_name, item_code, category, quantity, unit,
                       unit_price, supplier, purchase_date, condition_status, location, notes)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['item_name'], f.get('item_code') or None, f.get('category'),
                     f.get('quantity', 0) or 0, f.get('unit'), f.get('unit_price') or None,
                     f.get('supplier'), f.get('purchase_date') or None,
                     f.get('condition_status', 'Good'), f.get('location'), f.get('notes')))
        mysql.connection.commit()
        cur.close()
        flash('Inventory item added!', 'success')
        return redirect(url_for('inventory'))
    return render_template('inventory/add.html')

@app.route('/inventory/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_inventory(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM inventory WHERE item_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Item deleted.', 'info')
    return redirect(url_for('inventory'))

@app.route('/inventory/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_inventory(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""UPDATE inventory SET item_name=%s, item_code=%s, category=%s,
                       quantity=%s, unit=%s, unit_price=%s, condition_status=%s, location=%s, notes=%s
                       WHERE item_id=%s""",
                    (f['item_name'], f.get('item_code') or None, f.get('category') or None,
                     f.get('quantity', 0) or 0, f.get('unit') or None,
                     f.get('unit_price') or None, f.get('condition_status', 'Good'),
                     f.get('location') or None, f.get('notes') or None, id))
        mysql.connection.commit()
        cur.close()
        flash('Inventory item updated!', 'success')
        return redirect(url_for('inventory'))
    cur.execute("SELECT * FROM inventory WHERE item_id=%s", (id,))
    item = cur.fetchone()
    if not item:
        cur.close()
        flash('Item not found.', 'danger')
        return redirect(url_for('inventory'))
    cur.close()
    return render_template('inventory/edit.html', item=item)

# ── CCTV ──────────────────────────────────────────────────────────────────────
@app.route('/cctv')
@login_required
@role_required('Admin', 'SuperAdmin')
def cctv():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM cctv_monitoring ORDER BY location")
    data = cur.fetchall()
    cur.close()
    return render_template('cctv/index.html', cameras=data, items=data)

@app.route('/cctv/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_cctv():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO cctv_monitoring (camera_name, location, ip_address, camera_type,
                       resolution, status, installed_date, last_maintenance, notes) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['camera_name'], f['location'], f.get('ip_address'),
                     f.get('camera_type', 'Indoor'), f.get('resolution', '1080p'),
                     f.get('status', 'Active'), f.get('installed_date') or None,
                     f.get('last_maintenance') or None, f.get('notes')))
        mysql.connection.commit()
        cur.close()
        flash('Camera added!', 'success')
        return redirect(url_for('cctv'))
    return render_template('cctv/add.html')

@app.route('/cctv/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_cctv(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM cctv_monitoring WHERE camera_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Camera deleted.', 'info')
    return redirect(url_for('cctv'))

# ── COMPLAINTS & FEEDBACK ─────────────────────────────────────────────────────
@app.route('/complaints')
@login_required
def complaints():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT c.*, u.username FROM complaints_feedback c
                   LEFT JOIN users u ON c.user_id=u.user_id ORDER BY c.submitted_at DESC""")
    data = cur.fetchall()
    cur.close()
    return render_template('complaints/index.html', complaints=data, items=data)

@app.route('/complaints/add', methods=['GET', 'POST'])
@login_required
def add_complaint():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO complaints_feedback (user_id, subject, description, type,
                       category, priority, status) VALUES (%s,%s,%s,%s,%s,%s,'Pending')""",
                    (session['user_id'], f['subject'], f['description'],
                     f.get('type', 'Complaint'), f.get('category', 'Other'), f.get('priority', 'Medium')))
        mysql.connection.commit()
        cur.close()
        flash('Complaint/Feedback submitted!', 'success')
        return redirect(url_for('complaints'))
    return render_template('complaints/add.html')

@app.route('/complaints/view/<int:id>')
@login_required
def view_complaint(id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT c.*, u.username FROM complaints_feedback c
                   LEFT JOIN users u ON c.user_id=u.user_id WHERE c.complaint_id=%s""", (id,))
    complaint = cur.fetchone()
    cur.close()
    if not complaint:
        flash('Complaint not found.', 'danger')
        return redirect(url_for('complaints'))
    return render_template('complaints/view.html', complaint=complaint)

@app.route('/complaints/resolve/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def resolve_complaint(id):
    resolution = request.form.get('resolution', '')
    cur = mysql.connection.cursor()
    cur.execute("""UPDATE complaints_feedback SET status='Resolved', resolution=%s, resolved_at=NOW()
                   WHERE complaint_id=%s""", (resolution, id))
    mysql.connection.commit()
    cur.close()
    flash('Complaint resolved!', 'success')
    return redirect(url_for('complaints'))

# ── PAYROLL ───────────────────────────────────────────────────────────────────
@app.route('/payroll')
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def payroll():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT t.teacher_id, t.employee_id, t.first_name, t.last_name,
                   t.salary, t.status, t.specialization
                   FROM teachers t WHERE t.status='Active' ORDER BY t.first_name""")
    teachers = cur.fetchall()
    cur.execute("""SELECT p.*, t.first_name, t.last_name, t.employee_id
                   FROM payroll p JOIN teachers t ON p.teacher_id=t.teacher_id
                   ORDER BY p.created_at DESC LIMIT 30""")
    payroll_records = cur.fetchall()
    total_payroll = sum(float(t['salary'] or 0) for t in teachers)
    cur.close()
    return render_template('payroll/index.html', teachers=teachers,
                           payroll_records=payroll_records, total_payroll=total_payroll)

@app.route('/payroll/process/<int:teacher_id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def process_payroll(teacher_id):
    f = request.form
    cur = mysql.connection.cursor()
    cur.execute("SELECT salary, first_name, last_name FROM teachers WHERE teacher_id=%s", (teacher_id,))
    teacher = cur.fetchone()
    if not teacher:
        flash('Teacher not found.', 'danger')
        cur.close()
        return redirect(url_for('payroll'))
    basic = float(teacher['salary'] or 0)
    allowances = float(f.get('allowances', 0) or 0)
    deductions = float(f.get('deductions', 0) or 0)
    net = basic + allowances - deductions
    month_year = f.get('month_year', date.today().strftime('%m-%Y'))
    cur.execute("""INSERT INTO payroll (teacher_id, month_year, basic_salary, allowances, deductions,
                   net_salary, payment_date, payment_method, status, remarks, processed_by)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON DUPLICATE KEY UPDATE allowances=%s, deductions=%s, net_salary=%s,
                   payment_date=%s, payment_method=%s, status=%s, remarks=%s, processed_by=%s""",
                (teacher_id, month_year, basic, allowances, deductions, net,
                 f.get('payment_date') or None, f.get('payment_method', 'Bank Transfer'),
                 f.get('status', 'Paid'), f.get('remarks'), session['user_id'],
                 allowances, deductions, net,
                 f.get('payment_date') or None, f.get('payment_method', 'Bank Transfer'),
                 f.get('status', 'Paid'), f.get('remarks'), session['user_id']))
    mysql.connection.commit()
    cur.close()
    log_activity(session['user_id'], 'PAYROLL', 'Payroll',
                 f"Processed salary for {teacher['first_name']} {teacher['last_name']} — {month_year}")
    flash(f"Salary processed for {teacher['first_name']} {teacher['last_name']}.", 'success')
    return redirect(url_for('payroll'))

# ════════════════════════════════════════════════════════════════════════════
# DIMENSION 3 — FINANCIAL & COMMUNICATION
# ════════════════════════════════════════════════════════════════════════════

# ── FEES ──────────────────────────────────────────────────────────────────────
@app.route('/fees')
@login_required
def fees():
    cur = mysql.connection.cursor()
    status_filter = request.args.get('status', '')
    query = """SELECT f.*, s.first_name, s.last_name, s.roll_number, c.class_name
               FROM fees f JOIN students s ON f.student_id=s.student_id
               LEFT JOIN classes c ON s.class_id=c.class_id WHERE 1=1"""
    params = []
    if status_filter:
        query += " AND f.status=%s"
        params.append(status_filter)
    query += " ORDER BY f.due_date DESC"
    cur.execute(query, params)
    data = cur.fetchall()
    cur.close()
    # Compute summary stats
    cur2 = mysql.connection.cursor()
    cur2.execute("""SELECT COALESCE(SUM(amount_paid),0) AS mc FROM fees
                     WHERE MONTH(payment_date)=MONTH(CURDATE()) AND status='Paid'""")
    monthly_collected = float(cur2.fetchone()['mc'] or 0)
    cur2.execute("SELECT COALESCE(SUM(amount_due-amount_paid),0) AS os FROM fees WHERE status IN ('Pending','Overdue')")
    outstanding = float(cur2.fetchone()['os'] or 0)
    cur2.execute("SELECT COUNT(*) AS cnt FROM fees WHERE 1=1" + (" AND status=%s" if status_filter else ""),
                 ([status_filter] if status_filter else []))
    total = cur2.fetchone()['cnt']
    cur2.close()
    per_page = 15
    total_pages = max(1, (total + per_page - 1) // per_page)
    search = request.args.get('search', '')
    return render_template('fees/index.html', fees=data, status_filter=status_filter,
                           monthly_collected=monthly_collected, outstanding=outstanding,
                           search=search, total=total, total_pages=total_pages,
                           page=int(request.args.get('page', 1)))

@app.route('/fees/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def add_fee():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO fees (student_id, fee_type, amount_due, amount_paid, discount,
                       fine, due_date, payment_date, payment_method, transaction_id, receipt_number,
                       month_year, status, remarks, collected_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['student_id'], f['fee_type'], f['amount_due'],
                     f.get('amount_paid', 0) or 0, f.get('discount', 0) or 0,
                     f.get('fine', 0) or 0, f['due_date'], f.get('payment_date') or None,
                     f.get('payment_method', 'Cash'), f.get('transaction_id') or None,
                     f.get('receipt_number') or None, f.get('month_year'),
                     f.get('status', 'Pending'), f.get('remarks'), session['user_id']))
        mysql.connection.commit()
        cur.close()
        flash('Fee record added!', 'success')
        return redirect(url_for('fees'))
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.close()
    return render_template('fees/add.html', students=students)

@app.route('/fees/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_fee(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM fees WHERE fee_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Fee record deleted.', 'info')
    return redirect(url_for('fees'))

# ── SCHOLARSHIPS ──────────────────────────────────────────────────────────────
@app.route('/scholarships')
@login_required
def scholarships():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM scholarships ORDER BY scholarship_name")
    data = cur.fetchall()
    # Fetch all awarded scholarships with student and scholarship details
    cur.execute("""
        SELECT ss.id, ss.awarded_date, ss.valid_until, ss.status, ss.remarks,
               s.student_id, s.first_name, s.last_name, s.roll_number,
               sc.scholarship_name, sc.scholarship_type,
               sc.amount, sc.percentage, sc.funded_by
        FROM student_scholarships ss
        JOIN students s ON ss.student_id = s.student_id
        JOIN scholarships sc ON ss.scholarship_id = sc.scholarship_id
        ORDER BY ss.awarded_date DESC
    """)
    awarded = cur.fetchall()
    cur.close()
    return render_template('scholarships/index.html', scholarships=data, awarded=awarded)

@app.route('/scholarships/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_scholarship():
    if request.method == 'POST':
        f = request.form
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO scholarships (scholarship_name, description, criteria,
                       scholarship_type, amount, percentage, funded_by, academic_year, is_active)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['scholarship_name'], f.get('description'), f.get('criteria'),
                     f['scholarship_type'], f.get('amount') or None,
                     f.get('percentage') or None, f.get('funded_by'),
                     f.get('academic_year', app.config['ACADEMIC_YEAR']),
                     1 if f.get('is_active', '1') == '1' else 0))
        mysql.connection.commit()
        cur.close()
        flash('Scholarship added!', 'success')
        return redirect(url_for('scholarships'))
    return render_template('scholarships/add.html')

@app.route('/scholarships/award', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def award_scholarship():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO student_scholarships (scholarship_id, student_id, awarded_date,
                       valid_until, status, remarks) VALUES (%s,%s,%s,%s,'Active',%s)""",
                    (f['scholarship_id'], f['student_id'], f['awarded_date'],
                     f.get('valid_until') or None, f.get('remarks')))
        mysql.connection.commit()
        cur.close()
        flash('Scholarship awarded!', 'success')
        return redirect(url_for('scholarships'))
    cur.execute("SELECT * FROM scholarships WHERE is_active=1 ORDER BY scholarship_name")
    scholarships = cur.fetchall()
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.close()
    return render_template('scholarships/award.html', scholarships=scholarships, students=students)

@app.route('/scholarships/delete/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_scholarship(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM scholarships WHERE scholarship_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Scholarship deleted.', 'info')
    return redirect(url_for('scholarships'))

# ── NOTIFICATIONS ─────────────────────────────────────────────────────────────
@app.route('/notifications')
@login_required
def notifications():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT n.*, u.username AS sent_by_name,
               c.class_name, c.section
        FROM notifications n
        LEFT JOIN users u ON n.sent_by = u.user_id
        LEFT JOIN classes c ON n.class_id = c.class_id
        ORDER BY n.created_at DESC
    """)
    data = cur.fetchall()
    cur.close()
    return render_template('notifications/index.html', notifications=data)

@app.route('/notifications/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Teacher')
def add_notification():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO notifications (title, message, notification_type, target_audience,
                       class_id, priority, scheduled_at, sent_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['title'], f['message'], f['notification_type'],
                     f.get('target_audience', 'All'), f.get('class_id') or None,
                     f.get('priority', 'Normal'), f.get('scheduled_at') or None, session['user_id']))
        mysql.connection.commit()
        cur.close()
        flash('Notification sent!', 'success')
        return redirect(url_for('notifications'))
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.close()
    return render_template('notifications/add.html', classes=classes)

@app.route('/notifications/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_notification(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM notifications WHERE notification_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Notification deleted.', 'info')
    return redirect(url_for('notifications'))

# ── MEDICAL RECORDS ───────────────────────────────────────────────────────────
@app.route('/medical')
@login_required
def medical():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT mr.*, s.first_name, s.last_name, s.roll_number, c.class_name
                   FROM medical_records mr JOIN students s ON mr.student_id=s.student_id
                   LEFT JOIN classes c ON s.class_id=c.class_id ORDER BY s.first_name""")
    data = cur.fetchall()
    cur.close()
    return render_template('medical/index.html', records=data)

@app.route('/medical/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_medical():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        import re as _re
        def clean_decimal(val):
            if not val:
                return None
            cleaned = _re.sub(r'[^\d.]', '', str(val))
            return cleaned if cleaned else None
        height = clean_decimal(f.get('height'))
        weight = clean_decimal(f.get('weight'))
        cur.execute("""INSERT INTO medical_records (student_id, blood_group, height, weight,
                       allergies, chronic_diseases, current_medications, emergency_contact,
                       emergency_phone, doctor_name, doctor_phone, medical_notes, last_checkup)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON DUPLICATE KEY UPDATE blood_group=%s, height=%s, weight=%s,
                       allergies=%s, chronic_diseases=%s, current_medications=%s,
                       emergency_contact=%s, emergency_phone=%s, doctor_name=%s,
                       doctor_phone=%s, medical_notes=%s, last_checkup=%s""",
                    (f['student_id'], f.get('blood_group'), height,
                     weight, f.get('allergies'), f.get('chronic_diseases'),
                     f.get('current_medications'), f.get('emergency_contact'), f.get('emergency_phone'),
                     f.get('doctor_name'), f.get('doctor_phone'), f.get('medical_notes'),
                     f.get('last_checkup') or None,
                     f.get('blood_group'), height, weight,
                     f.get('allergies'), f.get('chronic_diseases'), f.get('current_medications'),
                     f.get('emergency_contact'), f.get('emergency_phone'), f.get('doctor_name'),
                     f.get('doctor_phone'), f.get('medical_notes'), f.get('last_checkup') or None))
        mysql.connection.commit()
        cur.close()
        flash('Medical record saved!', 'success')
        return redirect(url_for('medical'))
    cur.execute("SELECT * FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.close()
    return render_template('medical/add.html', students=students)

@app.route('/medical/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_medical(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM medical_records WHERE record_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Medical record deleted.', 'info')
    return redirect(url_for('medical'))

# ── BIOMETRIC ATTENDANCE ──────────────────────────────────────────────────────
@app.route('/biometric')
@login_required
@role_required('Admin', 'SuperAdmin')
def biometric():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT b.bio_id, b.user_type, b.scan_datetime, b.scan_type,
               b.device_id, b.location, b.fingerprint_id,
               b.status, b.remarks,
               u.username,
               COALESCE(
                   CONCAT(st.first_name,' ',st.last_name),
                   CONCAT(tc.first_name,' ',tc.last_name),
                   u.username
               ) AS full_name
        FROM biometric_attendance b
        JOIN users u ON b.user_id = u.user_id
        LEFT JOIN students st ON u.username = st.roll_number
        LEFT JOIN teachers tc ON u.email = tc.email
        ORDER BY b.scan_datetime DESC
        LIMIT 200
    """)
    data = cur.fetchall()
    cur.close()
    return render_template('biometric/index.html', records=data)

@app.route('/biometric/add', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_biometric():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO biometric_attendance
                       (user_id, user_type, scan_datetime, scan_type,
                        device_id, location, fingerprint_id, status, remarks)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (f['user_id'], f['user_type'], f['scan_datetime'],
                     f['scan_type'], f.get('device_id'), f.get('location'),
                     f.get('fingerprint_id'), f.get('status', 'Verified'),
                     f.get('remarks')))
        mysql.connection.commit()
        cur.close()
        flash('Biometric record added!', 'success')
        return redirect(url_for('biometric'))
    cur.execute("SELECT * FROM users WHERE is_active=1 ORDER BY username")
    users = cur.fetchall()
    cur.close()
    return render_template('biometric/add.html', users=users)

# ── AI ANALYTICS ──────────────────────────────────────────────────────────────
@app.route('/analytics')
@login_required
def analytics():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT a.*, s.first_name, s.last_name, s.roll_number, c.class_name
                   FROM ai_analytics a JOIN students s ON a.student_id=s.student_id
                   LEFT JOIN classes c ON s.class_id=c.class_id ORDER BY a.last_analyzed DESC""")
    analytics_data = cur.fetchall()
    cur.execute("SELECT COALESCE(AVG(average_marks),0) AS avg_marks FROM ai_analytics")
    avg_marks = float(cur.fetchone()['avg_marks'] or 0)
    cur.execute("SELECT risk_level, COUNT(*) AS cnt FROM ai_analytics GROUP BY risk_level")
    risk_distribution = {row['risk_level']: row['cnt'] for row in cur.fetchall()}
    cur.execute("SELECT performance_trend, COUNT(*) AS cnt FROM ai_analytics GROUP BY performance_trend")
    trend_distribution = {row['performance_trend']: row['cnt'] for row in cur.fetchall()}
    cur.close()
    return render_template('analytics/index.html', analytics=analytics_data, avg_marks=avg_marks,
                           risk_distribution=risk_distribution, trend_distribution=trend_distribution)

@app.route('/analytics/generate', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def generate_analytics():
    cur = mysql.connection.cursor()
    cur.execute("SELECT student_id FROM students WHERE status='Active'")
    students = cur.fetchall()
    for s in students:
        sid = s['student_id']
        cur.execute("""SELECT ROUND(SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END)*100.0/NULLIF(COUNT(*),0),2) AS att_pct
                       FROM attendance WHERE student_id=%s""", (sid,))
        att_pct = float(cur.fetchone()['att_pct'] or 0)
        cur.execute("SELECT COALESCE(AVG(marks_obtained),0) AS avg_m FROM results WHERE student_id=%s", (sid,))
        avg_m = float(cur.fetchone()['avg_m'] or 0)
        trend = 'Stable'; risk = 'Low'
        if avg_m < 40 or att_pct < 60:    risk = 'High';   trend = 'Declining'
        elif avg_m < 60 or att_pct < 75:  risk = 'Medium'
        elif avg_m >= 75:                  trend = 'Improving'
        if avg_m >= 80:   grade = 'A+'
        elif avg_m >= 70: grade = 'A'
        elif avg_m >= 60: grade = 'B'
        elif avg_m >= 50: grade = 'C'
        else:             grade = 'F'
        cur.execute("""INSERT INTO ai_analytics (student_id, academic_year, attendance_percentage,
                       average_marks, performance_trend, risk_level, predicted_grade)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)
                       ON DUPLICATE KEY UPDATE attendance_percentage=%s, average_marks=%s,
                       performance_trend=%s, risk_level=%s, predicted_grade=%s""",
                    (sid, app.config['ACADEMIC_YEAR'], att_pct, avg_m, trend, risk, grade,
                     att_pct, avg_m, trend, risk, grade))
    mysql.connection.commit()
    cur.close()
    flash('AI Analytics generated for all active students!', 'success')
    return redirect(url_for('analytics'))

# ── REPORTS ───────────────────────────────────────────────────────────────────
@app.route('/reports')
@login_required
def reports():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT f.status, COUNT(*) AS count, SUM(f.amount_due) AS total_due, SUM(f.amount_paid) AS total_paid
                   FROM fees f GROUP BY f.status""")
    fees_summary = cur.fetchall()
    cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE status='Active'")
    total_students = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) AS cnt FROM teachers WHERE status='Active'")
    total_teachers = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) AS cnt FROM complaints_feedback WHERE status='Pending'")
    pending_complaints = cur.fetchone()['cnt']
    cur.close()
    return render_template('reports/index.html', fees_summary=fees_summary,
                           total_students=total_students, total_teachers=total_teachers,
                           pending_complaints=pending_complaints)

@app.route('/reports/attendance')
@login_required
def attendance_report_main():
    cur = mysql.connection.cursor()
    class_id   = request.args.get('class_id')
    start_date = request.args.get('start_date', date.today().replace(day=1).isoformat())
    end_date   = request.args.get('end_date', date.today().isoformat())
    query = """SELECT s.first_name, s.last_name, s.roll_number, c.class_name,
               COUNT(*) AS total_days,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present_days,
               SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) AS absent_days,
               ROUND(SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END)*100.0/NULLIF(COUNT(*),0),2) AS attendance_pct
               FROM attendance a JOIN students s ON a.student_id=s.student_id
               LEFT JOIN classes c ON s.class_id=c.class_id
               WHERE a.attendance_date BETWEEN %s AND %s"""
    params = [start_date, end_date]
    if class_id:
        query += " AND a.class_id=%s"
        params.append(class_id)
    query += " GROUP BY s.student_id ORDER BY s.first_name"
    cur.execute(query, params)
    report_data = cur.fetchall()
    cur.execute("SELECT * FROM classes ORDER BY class_name, section")
    classes = cur.fetchall()
    cur.close()
    return render_template('reports/attendance.html', data=report_data, classes=classes,
                           start_date=start_date, end_date=end_date, selected_class=class_id)

@app.route('/reports/results')
@login_required
def report_results():
    cur = mysql.connection.cursor()
    exam_id = request.args.get('exam_id')
    cur.execute("SELECT * FROM exams ORDER BY exam_date DESC")
    exams = cur.fetchall()
    data, exam_info = [], None
    if exam_id:
        cur.execute("""SELECT r.*, s.first_name, s.last_name, s.roll_number
                       FROM results r JOIN students s ON r.student_id=s.student_id
                       WHERE r.exam_id=%s ORDER BY s.first_name""", (exam_id,))
        data = cur.fetchall()
        cur.execute("SELECT * FROM exams WHERE exam_id=%s", (exam_id,))
        exam_info = cur.fetchone()
    cur.close()
    return render_template('reports/results.html', exams=exams, data=data,
                           exam_info=exam_info, selected_exam=exam_id)

@app.route('/reports/fees')
@login_required
def report_fees():
    cur = mysql.connection.cursor()
    month = request.args.get('month', date.today().strftime('%Y-%m'))
    fees, summary = [], None
    if month:
        cur.execute("""SELECT f.*, s.first_name, s.last_name
                       FROM fees f JOIN students s ON f.student_id=s.student_id
                       WHERE f.month_year=%s OR DATE_FORMAT(f.due_date,'%%Y-%%m')=%s
                       ORDER BY s.first_name""", (month, month))
        fees = cur.fetchall()
        cur.execute("""SELECT
            COALESCE(SUM(CASE WHEN status='Paid' THEN amount_paid ELSE 0 END),0) AS paid,
            COALESCE(SUM(CASE WHEN status='Pending' THEN amount_due-amount_paid ELSE 0 END),0) AS pending,
            COALESCE(SUM(CASE WHEN status='Overdue' THEN amount_due-amount_paid ELSE 0 END),0) AS overdue
            FROM fees WHERE month_year=%s OR DATE_FORMAT(due_date,'%%Y-%%m')=%s""", (month, month))
        summary = cur.fetchone()
    cur.close()
    return render_template('reports/fees.html', fees=fees, summary=summary, month=month)

@app.route('/reports/students')
@login_required
def report_students():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE status='Active'")
    total_students = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE status='Active' AND gender='Male'")
    male_count = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE status='Active' AND gender='Female'")
    female_count = cur.fetchone()['cnt']
    cur.execute("""SELECT c.class_name, c.section, c.room_number,
        COUNT(s.student_id) AS student_count,
        SUM(CASE WHEN s.gender='Male' THEN 1 ELSE 0 END) AS male_count,
        SUM(CASE WHEN s.gender='Female' THEN 1 ELSE 0 END) AS female_count
        FROM classes c LEFT JOIN students s ON c.class_id=s.class_id AND s.status='Active'
        GROUP BY c.class_id ORDER BY c.class_name, c.section""")
    class_data = cur.fetchall()
    cur.close()
    return render_template('reports/students.html', total_students=total_students,
                           male_count=male_count, female_count=female_count, class_data=class_data)

# ── SETTINGS ──────────────────────────────────────────────────────────────────
@app.route('/settings')
@login_required
@role_required('Admin', 'SuperAdmin')
def settings():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cur.fetchall()
    cur.execute("SELECT * FROM activity_logs ORDER BY created_at DESC LIMIT 50")
    logs = cur.fetchall()
    cur.close()
    return render_template('settings/index.html', users=users, logs=logs)

@app.route('/settings/add-user', methods=['GET', 'POST'])
@login_required
@role_required('SuperAdmin')
def add_user():
    if request.method == 'POST':
        f = request.form
        if f.get('password') != f.get('confirm_password'):
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('add_user'))
        hashed = generate_password_hash(f['password'])
        cur = mysql.connection.cursor()
        cur.execute("""INSERT INTO users (username, email, password_hash, role, is_active)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (f['username'], f['email'], hashed, f.get('role', 'Teacher'),
                     1 if f.get('is_active', '1') == '1' else 0))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'CREATE_USER', 'Settings', f"Created user {f['username']}")
        flash('User account created!', 'success')
        return redirect(url_for('settings'))
    return render_template('settings/add_user.html')

@app.route('/settings/toggle-user/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def toggle_user(id):
    if id == session.get('user_id'):
        flash('You cannot deactivate your own account.', 'danger')
        return redirect(url_for('settings'))
    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET is_active = NOT is_active WHERE user_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('User status updated.', 'info')
    return redirect(url_for('settings'))

@app.route('/settings/delete-user/<int:id>', methods=['POST'])
@login_required
@role_required('SuperAdmin')
def delete_user(id):
    if id == session.get('user_id'):
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('settings'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE user_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('User deleted.', 'info')
    return redirect(url_for('settings'))

# ── JSON API ENDPOINTS ────────────────────────────────────────────────────────
@app.route('/api/students-by-class/<int:class_id>')
@login_required
def api_students_by_class(class_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT student_id, first_name, last_name, roll_number FROM students WHERE class_id=%s AND status='Active'", (class_id,))
    data = cur.fetchall()
    cur.close()
    return jsonify(data)

@app.route('/api/subjects-by-class/<int:class_id>')
@login_required
def api_subjects_by_class(class_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT subject_id, subject_name FROM subjects WHERE class_id=%s", (class_id,))
    data = cur.fetchall()
    cur.close()
    return jsonify(data)

@app.route('/api/dashboard-stats')
@login_required
def api_dashboard_stats():
    return jsonify(get_dashboard_stats())

# ── ERROR HANDLERS ────────────────────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500

# ══════════════════════════════════════════════════════════════════════════════
# ADDITIONAL FEATURES
# ══════════════════════════════════════════════════════════════════════════════

# ── LIBRARY: BOOK RETURN ─────────────────────────────────────────────────────
@app.route('/library/return/<int:issue_id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def return_book(issue_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM book_issues WHERE issue_id=%s", (issue_id,))
    issue = cur.fetchone()
    if not issue:
        flash('Issue record not found.', 'danger')
        return redirect(url_for('library'))
    return_date = date.today()
    fine = 0.0
    if issue['due_date'] and return_date > issue['due_date']:
        overdue_days = (return_date - issue['due_date']).days
        fine = overdue_days * 5.0  # Rs. 5 per day
    cur.execute("""UPDATE book_issues SET return_date=%s, fine_amount=%s, status='Returned'
                   WHERE issue_id=%s""", (return_date, fine, issue_id))
    cur.execute("UPDATE library_books SET available_copies=available_copies+1 WHERE book_id=%s",
                (issue['book_id'],))
    mysql.connection.commit()
    cur.close()
    log_activity(session['user_id'], 'RETURN', 'Library', f"Book returned, issue ID {issue_id}")
    flash(f"Book returned successfully! Fine: Rs. {fine:.2f}", 'success')
    return redirect(url_for('issued_books'))

@app.route('/library/issued')
@login_required
@role_required('Admin', 'SuperAdmin', 'Librarian')
def issued_books():
    cur = mysql.connection.cursor()
    # Show ALL issues (Issued, Overdue, Returned) so history is visible
    cur.execute("""SELECT bi.*,
                          lb.title, lb.isbn,
                          CASE
                              WHEN bi.student_id IS NOT NULL
                              THEN CONCAT(s.first_name, ' ', s.last_name)
                              WHEN bi.teacher_id IS NOT NULL
                              THEN CONCAT(t.first_name, ' ', t.last_name)
                              ELSE COALESCE(u.username, 'Unknown')
                          END AS issued_to_name,
                          CASE
                              WHEN bi.student_id IS NOT NULL THEN 'Student'
                              WHEN bi.teacher_id IS NOT NULL THEN 'Teacher'
                              ELSE COALESCE(u.role, 'Unknown')
                          END AS issued_to_role,
                          COALESCE(s.roll_number, '') AS roll_number
                   FROM book_issues bi
                   JOIN library_books lb ON bi.book_id = lb.book_id
                   LEFT JOIN users u ON bi.user_id = u.user_id
                   LEFT JOIN students s ON bi.student_id = s.student_id
                   LEFT JOIN teachers t ON bi.teacher_id = t.teacher_id
                   ORDER BY
                       CASE bi.status WHEN 'Overdue' THEN 1 WHEN 'Issued' THEN 2 ELSE 3 END,
                       bi.due_date ASC""")
    issues = cur.fetchall()
    today = date.today()
    # Mark overdue records
    for i in issues:
        if i['status'] == 'Issued' and i['due_date'] and today > i['due_date']:
            cur.execute("UPDATE book_issues SET status='Overdue' WHERE issue_id=%s", (i['issue_id'],))
    mysql.connection.commit()
    cur.close()
    return render_template('library/issued.html', issues=issues, today=today)

# ── HOSTEL: ADD ROOM ─────────────────────────────────────────────────────────
@app.route('/hostel/add-room/<int:hostel_id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def add_hostel_room(hostel_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM hostel WHERE hostel_id=%s", (hostel_id,))
    hostel_info = cur.fetchone()
    if not hostel_info:
        flash('Hostel not found.', 'danger')
        return redirect(url_for('hostel'))
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO hostel_rooms (hostel_id, room_number, room_type, capacity, floor, status)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (hostel_id, f['room_number'], f['room_type'], f.get('capacity', 2),
                     f.get('floor', 'Ground')[:10], f.get('status', 'Available')))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'CREATE', 'Hostel', f"Added room to hostel {hostel_id}")
        flash('Room added successfully!', 'success')
        return redirect(url_for('hostel_rooms', hostel_id=hostel_id))
    cur.close()
    return render_template('hostel/add_room.html', hostel_info=hostel_info)

# ── HOSTEL: STUDENT ALLOCATION ───────────────────────────────────────────────
@app.route('/hostel/allocate', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def hostel_allocate():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        sid = f['student_id']
        rid = f['room_id']
        # Check room availability
        cur.execute("SELECT capacity, occupied_beds FROM hostel_rooms WHERE room_id=%s", (rid,))
        room = cur.fetchone()
        if room and room['occupied_beds'] >= room['capacity']:
            flash('Room is already full!', 'danger')
            return redirect(url_for('hostel_allocate'))
        cur.execute("""INSERT INTO hostel_allocation (student_id, room_id, check_in_date, monthly_fee, status)
                       VALUES (%s,%s,%s,%s,'Active')""",
                    (sid, rid, f['check_in_date'], f.get('monthly_fee', 0)))
        cur.execute("UPDATE hostel_rooms SET occupied_beds=occupied_beds+1 WHERE room_id=%s", (rid,))
        # Mark room as Full if now at capacity
        cur.execute("""UPDATE hostel_rooms SET status='Full'
                       WHERE room_id=%s AND occupied_beds >= capacity""", (rid,))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'CREATE', 'Hostel', f"Allocated student {sid} to room {rid}")
        flash('Student allocated to hostel room!', 'success')
        return redirect(url_for('hostel_allocations'))
    cur.execute("SELECT student_id, CONCAT(first_name,' ',last_name) AS name, roll_number FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    # Show all rooms that have free beds — use COALESCE to handle NULL defaults safely
    cur.execute("""SELECT r.*, h.hostel_name, h.hostel_type
                   FROM hostel_rooms r JOIN hostel h ON r.hostel_id=h.hostel_id
                   WHERE COALESCE(r.occupied_beds, 0) < COALESCE(r.capacity, 2)
                   ORDER BY h.hostel_name, r.room_number""")
    rooms = cur.fetchall()
    cur.close()
    return render_template('hostel/allocate.html', students=students, rooms=rooms,
                           today_date=date.today().isoformat())

@app.route('/hostel/allocations')
@login_required
@role_required('Admin', 'SuperAdmin')
def hostel_allocations():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT ha.*, CONCAT(s.first_name,' ',s.last_name) AS student_name,
                          s.roll_number, hr.room_number, h.hostel_name
                   FROM hostel_allocation ha
                   JOIN students s ON ha.student_id=s.student_id
                   JOIN hostel_rooms hr ON ha.room_id=hr.room_id
                   JOIN hostel h ON hr.hostel_id=h.hostel_id
                   WHERE ha.status='Active'
                   ORDER BY h.hostel_name, hr.room_number""")
    allocations = cur.fetchall()
    cur.close()
    return render_template('hostel/allocations.html', allocations=allocations)

@app.route('/hostel/vacate/<int:alloc_id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def hostel_vacate(alloc_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT room_id FROM hostel_allocation WHERE allocation_id=%s", (alloc_id,))
    alloc = cur.fetchone()
    if alloc:
        cur.execute("UPDATE hostel_allocation SET status='Vacated', check_out_date=%s WHERE allocation_id=%s",
                    (date.today(), alloc_id))
        cur.execute("UPDATE hostel_rooms SET occupied_beds=GREATEST(0,occupied_beds-1) WHERE room_id=%s",
                    (alloc['room_id'],))
        mysql.connection.commit()
        flash('Student vacated from hostel.', 'success')
    cur.close()
    return redirect(url_for('hostel_allocations'))

# ── TRANSPORT: STUDENT ALLOCATION ────────────────────────────────────────────
@app.route('/transport/allocate', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def transport_allocate():
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        cur.execute("""INSERT INTO transport_allocation
                       (student_id, vehicle_id, pickup_point, drop_point, start_date, monthly_fee, status)
                       VALUES (%s,%s,%s,%s,%s,%s,'Active')""",
                    (f['student_id'], f['vehicle_id'], f.get('pickup_point'),
                     f.get('drop_point'), f.get('start_date'), f.get('monthly_fee', 0)))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'CREATE', 'Transport', f"Transport allocated")
        flash('Transport allocated to student!', 'success')
        return redirect(url_for('transport_allocations'))
    cur.execute("SELECT student_id, CONCAT(first_name,' ',last_name) AS name, roll_number FROM students WHERE status='Active' ORDER BY first_name")
    students = cur.fetchall()
    cur.execute("SELECT vehicle_id, vehicle_number, route_name, capacity FROM transport WHERE status='Active' ORDER BY route_name")
    vehicles = cur.fetchall()
    cur.close()
    return render_template('transport/allocate.html', students=students, vehicles=vehicles)

@app.route('/transport/allocations')
@login_required
@role_required('Admin', 'SuperAdmin')
def transport_allocations():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT ta.*, CONCAT(s.first_name,' ',s.last_name) AS student_name,
                          s.roll_number, t.vehicle_number, t.route_name
                   FROM transport_allocation ta
                   JOIN students s ON ta.student_id=s.student_id
                   JOIN transport t ON ta.vehicle_id=t.vehicle_id
                   WHERE ta.status='Active'
                   ORDER BY t.route_name, s.first_name""")
    allocations = cur.fetchall()
    cur.close()
    return render_template('transport/allocations.html', allocations=allocations)

@app.route('/transport/deallocate/<int:alloc_id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def transport_deallocate(alloc_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE transport_allocation SET status='Inactive', end_date=%s WHERE alloc_id=%s",
                (date.today(), alloc_id))
    mysql.connection.commit()
    cur.close()
    flash('Transport allocation removed.', 'success')
    return redirect(url_for('transport_allocations'))

# ── FEE STRUCTURE MANAGEMENT ─────────────────────────────────────────────────
@app.route('/fee-structure')
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def fee_structure():
    cur = mysql.connection.cursor()
    cur.execute("""SELECT fs.*, c.class_name, c.section
                   FROM fee_structure fs
                   LEFT JOIN classes c ON fs.class_id=c.class_id
                   ORDER BY c.class_name, fs.fee_type""")
    structures = cur.fetchall()
    cur.execute("SELECT class_id, class_name, section FROM classes ORDER BY class_name")
    classes = cur.fetchall()
    cur.close()
    return render_template('fees/structure.html', structures=structures, classes=classes)

@app.route('/fee-structure/add', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def add_fee_structure():
    f = request.form
    cur = mysql.connection.cursor()
    cur.execute("""INSERT INTO fee_structure (class_id, fee_type, amount, frequency, academic_year, is_active)
                   VALUES (%s,%s,%s,%s,%s,1)""",
                (f.get('class_id') or None, f['fee_type'], f['amount'],
                 f['frequency'], f.get('academic_year', app.config.get('ACADEMIC_YEAR', '2024-25'))))
    mysql.connection.commit()
    cur.close()
    log_activity(session['user_id'], 'CREATE', 'FeeStructure', 'Added fee structure entry')
    flash('Fee structure added!', 'success')
    return redirect(url_for('fee_structure'))

@app.route('/fee-structure/delete/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def delete_fee_structure(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM fee_structure WHERE fee_structure_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Fee structure entry deleted.', 'success')
    return redirect(url_for('fee_structure'))

@app.route('/fee-structure/toggle/<int:id>', methods=['POST'])
@login_required
@role_required('Admin', 'SuperAdmin', 'Accountant')
def toggle_fee_structure(id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE fee_structure SET is_active = NOT is_active WHERE fee_structure_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Fee structure status updated.', 'success')
    return redirect(url_for('fee_structure'))

# ── MEDICAL RECORDS: EDIT ────────────────────────────────────────────────────
@app.route('/medical/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'SuperAdmin')
def edit_medical(id):
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        f = request.form
        import re as _re
        def clean_decimal(val):
            if not val:
                return None
            cleaned = _re.sub(r'[^\d.]', '', str(val))
            return cleaned if cleaned else None
        cur.execute("""UPDATE medical_records SET blood_group=%s, height=%s, weight=%s,
                       allergies=%s, chronic_diseases=%s, current_medications=%s,
                       emergency_contact=%s, emergency_phone=%s, doctor_name=%s,
                       doctor_phone=%s, medical_notes=%s, last_checkup=%s
                       WHERE record_id=%s""",
                    (f.get('blood_group'), clean_decimal(f.get('height')), clean_decimal(f.get('weight')),
                     f.get('allergies'), f.get('chronic_diseases'), f.get('current_medications'),
                     f.get('emergency_contact'), f.get('emergency_phone'),
                     f.get('doctor_name'), f.get('doctor_phone'), f.get('medical_notes'),
                     f.get('last_checkup') or None, id))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'UPDATE', 'Medical', f"Updated medical record {id}")
        flash('Medical record updated!', 'success')
        return redirect(url_for('medical'))
    cur.execute("""SELECT mr.*, CONCAT(s.first_name,' ',s.last_name) AS student_name
                   FROM medical_records mr JOIN students s ON mr.student_id=s.student_id
                   WHERE mr.record_id=%s""", (id,))
    record = cur.fetchone()
    cur.close()
    if not record:
        flash('Record not found.', 'danger')
        return redirect(url_for('medical'))
    return render_template('medical/edit.html', record=record)

# ── ASSIGNMENTS: STUDENT SUBMISSION ──────────────────────────────────────────
@app.route('/assignments/submit/<int:assignment_id>', methods=['GET', 'POST'])
@login_required
def submit_assignment(assignment_id):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT a.*, s.subject_name, CONCAT(t.first_name,' ',t.last_name) AS teacher_name
                   FROM assignments a
                   LEFT JOIN subjects s ON a.subject_id=s.subject_id
                   LEFT JOIN teachers t ON a.teacher_id=t.teacher_id
                   WHERE a.assignment_id=%s""", (assignment_id,))
    assignment = cur.fetchone()
    if not assignment:
        flash('Assignment not found.', 'danger')
        return redirect(url_for('assignments'))
    # Get student_id from session (reference_id for student accounts, or from query param)
    student_id = session.get('reference_id') or request.form.get('student_id') or request.args.get('student_id')
    # Check existing submission
    existing = None
    if student_id:
        cur.execute("SELECT * FROM assignment_submissions WHERE assignment_id=%s AND student_id=%s",
                    (assignment_id, student_id))
        existing = cur.fetchone()
    if request.method == 'POST':
        if not student_id:
            flash('Only students can submit assignments.', 'danger')
            return redirect(url_for('assignments'))
        if existing:
            flash('You have already submitted this assignment.', 'warning')
            return redirect(url_for('assignments'))
        remarks = request.form.get('remarks', '')
        file_path = None
        if 'file' in request.files and request.files['file'].filename:
            file = request.files['file']
            if allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                file_path = filename
        status = 'Late' if date.today() > assignment['due_date'] else 'Submitted'
        cur.execute("""INSERT INTO assignment_submissions
                       (assignment_id, student_id, submission_date, file_path, remarks, status)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (assignment_id, student_id, datetime.now(), file_path, remarks, status))
        mysql.connection.commit()
        cur.close()
        log_activity(session['user_id'], 'SUBMIT', 'Assignments', f"Submitted assignment {assignment_id}")
        flash(f'Assignment submitted successfully! Status: {status}', 'success')
        return redirect(url_for('assignments'))
    cur.execute("SELECT student_id, first_name, last_name, roll_number FROM students WHERE status='Active' ORDER BY first_name")
    students_list = cur.fetchall()
    cur.close()
    return render_template('assignments/submit.html', assignment=assignment,
                           existing=existing, today=date.today(), students=students_list)

# ── RUN ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

-- ============================================================
-- ADVANCED 3-DIMENSIONAL SCHOOL MANAGEMENT DATABASE SYSTEM
-- Complete MySQL Schema — All Tables, Indexes, Sample Data
-- ============================================================

CREATE DATABASE IF NOT EXISTS school_management_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE school_management_db;

-- ============================================================
-- DIMENSION 1: ACADEMIC TABLES
-- ============================================================

-- Classes Table
CREATE TABLE IF NOT EXISTS classes (
    class_id INT AUTO_INCREMENT PRIMARY KEY,
    class_name VARCHAR(50) NOT NULL,
    section VARCHAR(10) NOT NULL,
    room_number VARCHAR(20),
    capacity INT DEFAULT 40,
    academic_year VARCHAR(10) NOT NULL,
    class_teacher_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Subjects Table
CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_name VARCHAR(100) NOT NULL,
    subject_code VARCHAR(20) UNIQUE NOT NULL,
    class_id INT,
    teacher_id INT,
    total_marks INT DEFAULT 100,
    passing_marks INT DEFAULT 33,
    subject_type ENUM('Theory', 'Practical', 'Both') DEFAULT 'Theory',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL
);

-- Students Table
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_number VARCHAR(20) UNIQUE NOT NULL,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    date_of_birth DATE,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    blood_group VARCHAR(5),
    class_id INT,
    admission_date DATE NOT NULL,
    admission_number VARCHAR(30) UNIQUE,
    profile_photo VARCHAR(255),
    address TEXT,
    city VARCHAR(60),
    phone VARCHAR(20),
    email VARCHAR(100) UNIQUE,
    parent_name VARCHAR(120),
    parent_phone VARCHAR(20),
    parent_email VARCHAR(100),
    nationality VARCHAR(50) DEFAULT 'Pakistani',
    religion VARCHAR(50),
    status ENUM('Active', 'Inactive', 'Graduated', 'Expelled') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL
);

-- Teachers Table
CREATE TABLE IF NOT EXISTS teachers (
    teacher_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id VARCHAR(20) UNIQUE NOT NULL,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    date_of_birth DATE,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    qualification VARCHAR(100),
    specialization VARCHAR(100),
    experience_years INT DEFAULT 0,
    joining_date DATE NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100) UNIQUE NOT NULL,
    address TEXT,
    salary DECIMAL(10,2) DEFAULT 0.00,
    profile_photo VARCHAR(255),
    status ENUM('Active', 'Inactive', 'On Leave') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Attendance Table (Students)
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    class_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    status ENUM('Present', 'Absent', 'Late', 'Excused') NOT NULL,
    remarks VARCHAR(255),
    recorded_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_attendance (student_id, attendance_date),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE
);

-- Teacher Attendance Table
CREATE TABLE IF NOT EXISTS teacher_attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in TIME,
    check_out TIME,
    status ENUM('Present', 'Absent', 'Late', 'On Leave') NOT NULL,
    remarks VARCHAR(255),
    UNIQUE KEY unique_teacher_attendance (teacher_id, attendance_date),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE CASCADE
);

-- Exams Table
CREATE TABLE IF NOT EXISTS exams (
    exam_id INT AUTO_INCREMENT PRIMARY KEY,
    exam_name VARCHAR(100) NOT NULL,
    exam_type ENUM('Unit Test', 'Mid Term', 'Final', 'Mock', 'Quiz') NOT NULL,
    class_id INT,
    subject_id INT,
    exam_date DATE NOT NULL,
    start_time TIME,
    end_time TIME,
    total_marks INT NOT NULL,
    passing_marks INT NOT NULL,
    exam_hall VARCHAR(50),
    academic_year VARCHAR(10),
    status ENUM('Scheduled', 'Ongoing', 'Completed', 'Cancelled') DEFAULT 'Scheduled',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE SET NULL
);

-- Results Table
CREATE TABLE IF NOT EXISTS results (
    result_id INT AUTO_INCREMENT PRIMARY KEY,
    exam_id INT NOT NULL,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    marks_obtained DECIMAL(6,2) DEFAULT 0.00,
    grade VARCHAR(5),
    remarks VARCHAR(255),
    is_pass BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_result (exam_id, student_id, subject_id),
    FOREIGN KEY (exam_id) REFERENCES exams(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE
);

-- Assignments Table
CREATE TABLE IF NOT EXISTS assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    subject_id INT,
    class_id INT NOT NULL,
    teacher_id INT,
    assigned_date DATE NOT NULL,
    due_date DATE NOT NULL,
    total_marks INT DEFAULT 10,
    file_attachment VARCHAR(255),
    status ENUM('Active', 'Closed') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE SET NULL,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL
);

-- Assignment Submissions Table
CREATE TABLE IF NOT EXISTS assignment_submissions (
    submission_id INT AUTO_INCREMENT PRIMARY KEY,
    assignment_id INT NOT NULL,
    student_id INT NOT NULL,
    submission_date DATETIME NOT NULL,
    file_path VARCHAR(255),
    remarks TEXT,
    marks_awarded DECIMAL(5,2),
    feedback TEXT,
    status ENUM('Submitted', 'Late', 'Graded', 'Returned') DEFAULT 'Submitted',
    FOREIGN KEY (assignment_id) REFERENCES assignments(assignment_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- Timetable Table
CREATE TABLE IF NOT EXISTS timetable (
    timetable_id INT AUTO_INCREMENT PRIMARY KEY,
    class_id INT NOT NULL,
    subject_id INT NOT NULL,
    teacher_id INT,
    day_of_week ENUM('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday') NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    room_number VARCHAR(20),
    academic_year VARCHAR(10),
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL
);

-- Online Classes Table
CREATE TABLE IF NOT EXISTS online_classes (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    class_id INT,
    subject_id INT,
    teacher_id INT,
    meeting_link VARCHAR(500),
    platform ENUM('Zoom', 'Google Meet', 'Teams', 'Other') DEFAULT 'Zoom',
    scheduled_datetime DATETIME NOT NULL,
    duration_minutes INT DEFAULT 60,
    status ENUM('Scheduled', 'Ongoing', 'Completed', 'Cancelled') DEFAULT 'Scheduled',
    recording_link VARCHAR(500),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE SET NULL,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL
);

-- ============================================================
-- DIMENSION 2: ADMINISTRATIVE TABLES
-- ============================================================

-- User Authentication Table
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(512) NOT NULL,
    role ENUM('SuperAdmin', 'Admin', 'Teacher', 'Student', 'Parent', 'Accountant', 'Librarian') DEFAULT 'Student',
    reference_id INT COMMENT 'Links to student_id, teacher_id, etc.',
    is_active BOOLEAN DEFAULT TRUE,
    last_login DATETIME,
    profile_photo VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Parents Table
CREATE TABLE IF NOT EXISTS parents (
    parent_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    relation ENUM('Father', 'Mother', 'Guardian') NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100),
    occupation VARCHAR(100),
    annual_income DECIMAL(12,2),
    address TEXT,
    national_id VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Student-Parent Mapping
CREATE TABLE IF NOT EXISTS student_parent (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    parent_id INT NOT NULL,
    UNIQUE KEY unique_sp (student_id, parent_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES parents(parent_id) ON DELETE CASCADE
);

-- Library Books Table
CREATE TABLE IF NOT EXISTS library_books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(30) UNIQUE,
    title VARCHAR(200) NOT NULL,
    author VARCHAR(150),
    publisher VARCHAR(150),
    edition VARCHAR(20),
    publication_year INT,
    category VARCHAR(80),
    total_copies INT DEFAULT 1,
    available_copies INT DEFAULT 1,
    location VARCHAR(50) COMMENT 'Shelf/Row/Section',
    price DECIMAL(8,2),
    added_date DATE,
    status ENUM('Available', 'Out of Stock', 'Damaged') DEFAULT 'Available',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Book Issue Table
CREATE TABLE IF NOT EXISTS book_issues (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    user_id INT NULL,          -- staff/teacher/user account (nullable when issued to student)
    student_id INT NULL,       -- direct student allocation (nullable when issued to staff)
    teacher_id INT NULL,       -- direct teacher allocation (nullable when issued to student/user)
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    return_date DATE,
    fine_amount DECIMAL(6,2) DEFAULT 0.00,
    fine_paid BOOLEAN DEFAULT FALSE,
    status ENUM('Issued', 'Returned', 'Overdue', 'Lost') DEFAULT 'Issued',
    issued_by INT,
    FOREIGN KEY (book_id) REFERENCES library_books(book_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE SET NULL,
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL
);

-- Migration: run this if book_issues table already exists without student_id
-- ALTER TABLE book_issues ADD COLUMN IF NOT EXISTS student_id INT NULL AFTER user_id;
-- ALTER TABLE book_issues MODIFY COLUMN user_id INT NULL;
-- ALTER TABLE book_issues ADD CONSTRAINT fk_bi_student FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE SET NULL;
-- ALTER TABLE book_issues ADD COLUMN IF NOT EXISTS teacher_id INT NULL AFTER student_id;
-- ALTER TABLE book_issues ADD CONSTRAINT fk_bi_teacher FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL;

-- Hostel Table
CREATE TABLE IF NOT EXISTS hostel (
    hostel_id INT AUTO_INCREMENT PRIMARY KEY,
    hostel_name VARCHAR(100) NOT NULL,
    hostel_type ENUM('Boys', 'Girls') NOT NULL,
    total_rooms INT NOT NULL,
    total_capacity INT NOT NULL,
    warden_name VARCHAR(100),
    warden_phone VARCHAR(20),
    facilities TEXT,
    monthly_fee DECIMAL(8,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Hostel Rooms Table
CREATE TABLE IF NOT EXISTS hostel_rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    hostel_id INT NOT NULL,
    room_number VARCHAR(20) NOT NULL,
    room_type ENUM('Single', 'Double', 'Triple', 'Dormitory') DEFAULT 'Double',
    capacity INT DEFAULT 2,
    occupied_beds INT DEFAULT 0,
    floor VARCHAR(20),
    status ENUM('Available', 'Full', 'Maintenance') DEFAULT 'Available',
    FOREIGN KEY (hostel_id) REFERENCES hostel(hostel_id) ON DELETE CASCADE
);

-- Hostel Allocation Table
CREATE TABLE IF NOT EXISTS hostel_allocation (
    allocation_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    room_id INT NOT NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE,
    monthly_fee DECIMAL(8,2),
    status ENUM('Active', 'Vacated') DEFAULT 'Active',
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES hostel_rooms(room_id) ON DELETE CASCADE
);

-- Transport Table
CREATE TABLE IF NOT EXISTS transport (
    vehicle_id INT AUTO_INCREMENT PRIMARY KEY,
    vehicle_number VARCHAR(30) UNIQUE NOT NULL,
    vehicle_type ENUM('Bus', 'Van', 'Coaster') DEFAULT 'Bus',
    route_name VARCHAR(100) NOT NULL,
    route_details TEXT,
    capacity INT NOT NULL,
    driver_name VARCHAR(100),
    driver_phone VARCHAR(20),
    driver_license VARCHAR(30),
    conductor_name VARCHAR(100),
    conductor_phone VARCHAR(20),
    gps_tracking_id VARCHAR(50),
    monthly_fee DECIMAL(8,2),
    status ENUM('Active', 'Inactive', 'Maintenance') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Student Transport Allocation
CREATE TABLE IF NOT EXISTS transport_allocation (
    alloc_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    vehicle_id INT NOT NULL,
    pickup_point VARCHAR(150),
    drop_point VARCHAR(150),
    start_date DATE,
    end_date DATE,
    monthly_fee DECIMAL(8,2),
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (vehicle_id) REFERENCES transport(vehicle_id) ON DELETE CASCADE
);

-- Events Table
CREATE TABLE IF NOT EXISTS events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    event_name VARCHAR(200) NOT NULL,
    event_type ENUM('Academic', 'Sports', 'Cultural', 'Workshop', 'Holiday', 'Meeting', 'Other') NOT NULL,
    description TEXT,
    event_date DATE NOT NULL,
    end_date DATE,
    start_time TIME,
    end_time TIME,
    venue VARCHAR(150),
    organizer VARCHAR(100),
    is_public BOOLEAN DEFAULT TRUE,
    status ENUM('Upcoming', 'Ongoing', 'Completed', 'Cancelled') DEFAULT 'Upcoming',
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Inventory / Assets Table
CREATE TABLE IF NOT EXISTS inventory (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(150) NOT NULL,
    item_code VARCHAR(30) UNIQUE,
    category VARCHAR(80),
    quantity INT DEFAULT 0,
    unit VARCHAR(20),
    unit_price DECIMAL(10,2),
    supplier VARCHAR(100),
    purchase_date DATE,
    condition_status ENUM('Good', 'Fair', 'Poor', 'Disposed') DEFAULT 'Good',
    location VARCHAR(100),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- CCTV Monitoring Table
CREATE TABLE IF NOT EXISTS cctv_monitoring (
    camera_id INT AUTO_INCREMENT PRIMARY KEY,
    camera_name VARCHAR(100) NOT NULL,
    location VARCHAR(150) NOT NULL,
    ip_address VARCHAR(50),
    camera_type ENUM('Indoor', 'Outdoor', 'PTZ', 'Dome') DEFAULT 'Indoor',
    resolution VARCHAR(20) DEFAULT '1080p',
    status ENUM('Active', 'Inactive', 'Faulty') DEFAULT 'Active',
    installed_date DATE,
    last_maintenance DATE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Complaints & Feedback Table
CREATE TABLE IF NOT EXISTS complaints_feedback (
    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    type ENUM('Complaint', 'Feedback', 'Suggestion', 'Query') DEFAULT 'Complaint',
    category ENUM('Academic', 'Administrative', 'Facilities', 'Staff', 'Other') DEFAULT 'Other',
    priority ENUM('Low', 'Medium', 'High', 'Urgent') DEFAULT 'Medium',
    status ENUM('Pending', 'In Progress', 'Resolved', 'Closed') DEFAULT 'Pending',
    assigned_to INT,
    resolution TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
);

-- ============================================================
-- DIMENSION 3: FINANCIAL & COMMUNICATION TABLES
-- ============================================================

-- Fee Structure Table
CREATE TABLE IF NOT EXISTS fee_structure (
    fee_structure_id INT AUTO_INCREMENT PRIMARY KEY,
    class_id INT,
    fee_type ENUM('Tuition', 'Admission', 'Exam', 'Library', 'Transport', 'Hostel', 'Sports', 'Lab', 'Other') NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    frequency ENUM('Monthly', 'Quarterly', 'Semi-Annual', 'Annual', 'One-Time') NOT NULL,
    academic_year VARCHAR(10),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL
);

-- Fees Table
CREATE TABLE IF NOT EXISTS fees (
    fee_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    fee_structure_id INT,
    fee_type ENUM('Tuition', 'Admission', 'Exam', 'Library', 'Transport', 'Hostel', 'Sports', 'Lab', 'Other') NOT NULL,
    amount_due DECIMAL(10,2) NOT NULL,
    amount_paid DECIMAL(10,2) DEFAULT 0.00,
    discount DECIMAL(10,2) DEFAULT 0.00,
    fine DECIMAL(10,2) DEFAULT 0.00,
    due_date DATE NOT NULL,
    payment_date DATE,
    payment_method ENUM('Cash', 'Bank Transfer', 'Cheque', 'Online', 'Card') DEFAULT 'Cash',
    transaction_id VARCHAR(100),
    receipt_number VARCHAR(50),
    month_year VARCHAR(10) COMMENT 'Format: MM-YYYY',
    status ENUM('Pending', 'Partial', 'Paid', 'Overdue') DEFAULT 'Pending',
    remarks VARCHAR(255),
    collected_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- Scholarships Table
CREATE TABLE IF NOT EXISTS scholarships (
    scholarship_id INT AUTO_INCREMENT PRIMARY KEY,
    scholarship_name VARCHAR(150) NOT NULL,
    description TEXT,
    criteria TEXT,
    scholarship_type ENUM('Merit', 'Need-Based', 'Sports', 'Special', 'Government') NOT NULL,
    amount DECIMAL(10,2),
    percentage DECIMAL(5,2),
    funded_by VARCHAR(100),
    academic_year VARCHAR(10),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Student Scholarship Table
CREATE TABLE IF NOT EXISTS student_scholarships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    scholarship_id INT NOT NULL,
    student_id INT NOT NULL,
    awarded_date DATE NOT NULL,
    valid_until DATE,
    status ENUM('Active', 'Expired', 'Cancelled') DEFAULT 'Active',
    remarks TEXT,
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(scholarship_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- Notifications Table
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    notification_type ENUM('General', 'Exam', 'Fee', 'Event', 'Holiday', 'Result', 'Emergency') NOT NULL,
    target_audience ENUM('All', 'Students', 'Teachers', 'Parents', 'Staff', 'Class') DEFAULT 'All',
    class_id INT,
    is_read BOOLEAN DEFAULT FALSE,
    sent_by INT,
    priority ENUM('Low', 'Normal', 'High', 'Urgent') DEFAULT 'Normal',
    scheduled_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE SET NULL
);

-- Medical Records Table
CREATE TABLE IF NOT EXISTS medical_records (
    record_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL UNIQUE,
    blood_group VARCHAR(5),
    height DECIMAL(5,2),
    weight DECIMAL(5,2),
    allergies TEXT,
    chronic_diseases TEXT,
    current_medications TEXT,
    emergency_contact VARCHAR(100),
    emergency_phone VARCHAR(20),
    doctor_name VARCHAR(100),
    doctor_phone VARCHAR(20),
    medical_notes TEXT,
    last_checkup DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- AI Analytics Table
CREATE TABLE IF NOT EXISTS ai_analytics (
    analytics_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    academic_year VARCHAR(10),
    attendance_percentage DECIMAL(5,2) DEFAULT 0.00,
    average_marks DECIMAL(5,2) DEFAULT 0.00,
    performance_trend ENUM('Improving', 'Stable', 'Declining') DEFAULT 'Stable',
    risk_level ENUM('Low', 'Medium', 'High') DEFAULT 'Low',
    predicted_grade VARCHAR(5),
    strengths TEXT,
    weaknesses TEXT,
    recommendations TEXT,
    last_analyzed TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_analytics (student_id, academic_year),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

-- Biometric Attendance Table
CREATE TABLE IF NOT EXISTS biometric_attendance (
    bio_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    user_type ENUM('Student', 'Teacher', 'Staff', 'Other') NOT NULL,
    scan_datetime DATETIME NOT NULL,
    scan_type ENUM('Check-In', 'Check-Out') NOT NULL,
    device_id VARCHAR(50),
    location VARCHAR(100),
    fingerprint_id VARCHAR(50),
    status ENUM('Verified', 'Failed', 'Pending') DEFAULT 'Verified',
    remarks VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Payroll Table (Staff Salary Management)
CREATE TABLE IF NOT EXISTS payroll (
    payroll_id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT NOT NULL,
    month_year VARCHAR(10) NOT NULL COMMENT 'Format: MM-YYYY',
    basic_salary DECIMAL(10,2) NOT NULL,
    allowances DECIMAL(10,2) DEFAULT 0.00,
    deductions DECIMAL(10,2) DEFAULT 0.00,
    net_salary DECIMAL(10,2) NOT NULL,
    payment_date DATE,
    payment_method ENUM('Cash', 'Bank Transfer', 'Cheque') DEFAULT 'Bank Transfer',
    status ENUM('Pending', 'Paid') DEFAULT 'Pending',
    remarks VARCHAR(255),
    processed_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_payroll (teacher_id, month_year),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE CASCADE
);

-- Activity Log Table
CREATE TABLE IF NOT EXISTS activity_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    action VARCHAR(100) NOT NULL,
    module VARCHAR(50),
    description TEXT,
    ip_address VARCHAR(50),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
);

-- ============================================================
-- DEFAULT DATA
-- ============================================================

-- Default SuperAdmin user  (password: Admin@123)
INSERT INTO users (username, email, password_hash, role, is_active) VALUES
('admin', 'admin@school.edu.pk',
 'scrypt:32768:8:1$PkIsJny4qhWOsNua$b06c8fd846ca6295fae161520369453d59e0d1b19a160d4f555b2950fc4e3dbf46e8e3d712f5fc96d54eb69786339365b73c3a5656ff6f3f6426cb89d294e5c9',
 'SuperAdmin', TRUE);

-- Sample classes
INSERT INTO classes (class_name, section, room_number, capacity, academic_year) VALUES
('Grade 1',  'A', 'R-101', 35, '2024-25'),
('Grade 1',  'B', 'R-102', 35, '2024-25'),
('Grade 6',  'A', 'R-201', 40, '2024-25'),
('Grade 9',  'A', 'R-301', 40, '2024-25'),
('Grade 10', 'A', 'R-302', 40, '2024-25'),
('Grade 11', 'A', 'R-401', 38, '2024-25'),
('Grade 12', 'A', 'R-402', 38, '2024-25');

-- Sample subjects
INSERT INTO subjects (subject_name, subject_code, total_marks, passing_marks) VALUES
('Mathematics',     'MATH-001', 100, 33),
('English Language','ENG-001',  100, 33),
('Science',         'SCI-001',  100, 33),
('Urdu',            'URD-001',  100, 33),
('Islamic Studies', 'ISL-001',  100, 33),
('Computer Science','CS-001',   100, 33),
('Physics',         'PHY-001',  100, 33),
('Chemistry',       'CHEM-001', 100, 33),
('Biology',         'BIO-001',  100, 33),
('History',         'HIST-001', 100, 33),
('Geography',       'GEO-001',  100, 33),
('Pakistan Studies','PS-001',   100, 33);

-- Sample notifications
INSERT INTO notifications (title, message, notification_type, target_audience, priority) VALUES
('Welcome to School Management System',
 'The new digital school management system is now live. All staff and students are requested to update their profiles.',
 'General', 'All', 'High'),
('Annual Examination Schedule',
 'Annual examinations will begin from March 15th. Timetable has been published on the notice board.',
 'Exam', 'Students', 'High'),
('Fee Payment Reminder',
 'Monthly fee for February 2025 is due. Kindly pay before 10th February to avoid late charges.',
 'Fee', 'Parents', 'Normal');

-- Sample scholarships
INSERT INTO scholarships (scholarship_name, description, criteria, scholarship_type, percentage, funded_by, academic_year) VALUES
('Merit Excellence Award', 'Awarded to top-performing students with 90%+ marks', 'Minimum 90% marks in annual exams', 'Merit', 50.00, 'School Fund', '2024-25'),
('Need-Based Support', 'Financial assistance for deserving students', 'Annual family income below Rs. 300,000', 'Need-Based', 75.00, 'Welfare Trust', '2024-25');

-- ============================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================

CREATE INDEX idx_students_class   ON students(class_id);
CREATE INDEX idx_students_status  ON students(status);
CREATE INDEX idx_attendance_date  ON attendance(attendance_date);
CREATE INDEX idx_attendance_student ON attendance(student_id);
CREATE INDEX idx_fees_student     ON fees(student_id);
CREATE INDEX idx_fees_status      ON fees(status);
CREATE INDEX idx_exams_date       ON exams(exam_date);
CREATE INDEX idx_results_student  ON results(student_id);
CREATE INDEX idx_notifs_type      ON notifications(notification_type);
CREATE INDEX idx_users_role       ON users(role);
CREATE INDEX idx_activity_user    ON activity_logs(user_id);
CREATE INDEX idx_payroll_teacher  ON payroll(teacher_id);
CREATE INDEX idx_analytics_student ON ai_analytics(student_id);

-- ============================================================
-- MIGRATION: Add new biometric fields (safe to run on existing DB)
-- ============================================================
ALTER TABLE biometric_attendance
    MODIFY COLUMN user_type ENUM('Student','Teacher','Staff','Other') NOT NULL;
ALTER TABLE biometric_attendance ADD COLUMN IF NOT EXISTS fingerprint_id VARCHAR(50) AFTER location;
ALTER TABLE biometric_attendance ADD COLUMN IF NOT EXISTS status ENUM('Verified','Failed','Pending') DEFAULT 'Verified' AFTER fingerprint_id;
ALTER TABLE biometric_attendance ADD COLUMN IF NOT EXISTS remarks VARCHAR(255) AFTER status;

-- ============================================================
-- END OF SCHEMA
-- ============================================================

# #Admin Password :admin123
# #Admin username:admin
# #HR Password :hr
# #HR username:hr
# #emp Password :shriya
# #emp username:shr123
#
#




# ---------------- IMPORTS ---------------- #
import mysql.connector
from mysql.connector import connect
import bcrypt
from datetime import datetime, date, time

DB_NAME = "company_db"

# ---------------- CONNECTION ---------------- #
connection = connect(
    host="localhost",
    user="root",
    password="Ranjith@5018",
    auth_plugin='mysql_native_password'
)
cursor = connection.cursor(buffered=True)

# ---------------- SETUP ---------------- #
def setup_database():
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    connection.database = DB_NAME

def create_tables():
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        emp_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(50),
        department VARCHAR(50),
        username VARCHAR(50) UNIQUE,
        password_hash VARCHAR(255),
        role ENUM('Admin','HR','Employee'),
        is_active BOOLEAN DEFAULT TRUE
    )
    """)

    # Auto add salary column if missing
    cursor.execute("SHOW COLUMNS FROM employees LIKE 'salary'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE employees ADD COLUMN salary FLOAT DEFAULT 0")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        emp_id INT,
        date DATE,
        login_time DATETIME,
        logout_time DATETIME,
        working_hours FLOAT,
        status VARCHAR(20),
        reason VARCHAR(100),
        UNIQUE(emp_id, date)
    )
    """)

# ---------------- DEFAULT USERS ---------------- #
def insert_default_users():
    cursor.execute("SELECT * FROM employees WHERE username='admin'")
    if cursor.fetchone():
        return

    users = [
        ("Admin User","IT","admin","admin123","Admin",100000),
        ("HR User","HR","hr","hr123","HR",60000),
        ("Employee User","IT","emp","emp123","Employee",30000)
    ]

    for u in users:
        hashed = bcrypt.hashpw(u[3].encode(), bcrypt.gensalt()).decode()
        cursor.execute("""
        INSERT INTO employees (name,department,username,password_hash,role,salary)
        VALUES (%s,%s,%s,%s,%s,%s)
        """, (u[0],u[1],u[2],hashed,u[4],u[5]))

    connection.commit()

# ---------------- LOGIN ---------------- #
def login():
    print("\n Login As")
    print("1. Admin\n2. HR\n3. Employee")

    role_map = {"1": "Admin", "2": "HR", "3": "Employee"}
    choice = input("Select Role: ")

    if choice not in role_map:
        print(" Invalid role")
        return None, None

    selected_role = role_map[choice]

    username = input("Username: ")
    password = input("Password: ")

    cursor.execute("""
    SELECT emp_id,password_hash,role FROM employees 
    WHERE username=%s AND is_active=1
    """, (username,))
    user = cursor.fetchone()

    if user and bcrypt.checkpw(password.encode(), user[1].encode()):
        if user[2] != selected_role:
            print(" Wrong role selected")
            return None, None

        print(f" Welcome {user[2]} ({username})")
        return user[0], user[2]

    print(" Invalid credentials")
    return None, None

# ---------------- EMPLOYEE MGMT ---------------- #
def add_employee():
    name = input("Name: ")
    dept = input("Department: ")
    username = input("Username: ")

    cursor.execute("SELECT * FROM employees WHERE username=%s", (username,))
    if cursor.fetchone():
        print(" Username already exists!")
        return

    password = input("Password: ")
    role = input("Role (Employee/HR): ")
    salary = float(input("Salary: "))

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    cursor.execute("""
    INSERT INTO employees (name,department,username,password_hash,role,salary)
    VALUES (%s,%s,%s,%s,%s,%s)
    """, (name,dept,username,hashed,role,salary))

    connection.commit()
    print(" Employee added")

def view_employees():
    cursor.execute("SELECT emp_id,name,role,salary FROM employees WHERE is_active=1")
    for r in cursor.fetchall():
        print(r)

#  UPDATED SEARCH BY ID
def search_employee():
    emp_id = input("Enter Employee ID: ")

    cursor.execute("""
    SELECT emp_id,name,department,role,salary 
    FROM employees 
    WHERE emp_id=%s AND is_active=1
    """, (emp_id,))

    result = cursor.fetchone()

    if result:
        print("\n Employee Found:")
        print("ID:", result[0])
        print("Name:", result[1])
        print("Department:", result[2])
        print("Role:", result[3])
        print("Salary:", result[4])
    else:
        print(" Employee not found")

def delete_employee():
    emp_id = input("Employee ID: ")

    cursor.execute("SELECT role FROM employees WHERE emp_id=%s", (emp_id,))
    user = cursor.fetchone()

    if user and user[0] != "Admin":
        cursor.execute("UPDATE employees SET is_active=0 WHERE emp_id=%s", (emp_id,))
        connection.commit()
        print(" Employee deleted")
    else:
        print(" Cannot delete Admin")

def update_salary():
    emp_id = input("Employee ID: ")
    new_salary = float(input("New Salary: "))

    cursor.execute("UPDATE employees SET salary=%s WHERE emp_id=%s",
                   (new_salary, emp_id))
    connection.commit()
    print(" Salary updated")

def view_my_salary(emp_id):
    cursor.execute("SELECT salary FROM employees WHERE emp_id=%s", (emp_id,))
    print(" Your Salary:", cursor.fetchone()[0])

# ---------------- ATTENDANCE ---------------- #
def employee_login(emp_id):
    today = date.today()

    cursor.execute("SELECT * FROM attendance WHERE emp_id=%s AND date=%s",
                   (emp_id, today))
    if cursor.fetchone():
        print(" Already logged in")
        return

    now = datetime.now()
    status = "Late" if now.time() > time(10,0) else "Present"

    cursor.execute("""
    INSERT INTO attendance (emp_id,date,login_time,status)
    VALUES (%s,%s,%s,%s)
    """, (emp_id,today,now,status))

    connection.commit()
    print(f" Login | {status}")

def employee_logout(emp_id):
    today = date.today()

    cursor.execute("SELECT id,login_time FROM attendance WHERE emp_id=%s AND date=%s",
                   (emp_id,today))
    row = cursor.fetchone()

    if not row:
        print(" No login found")
        return

    logout = datetime.now()
    hours = (logout - row[1]).seconds / 3600

    if hours < 4:
        status = "Absent"
    elif hours < 8:
        status = "Half-day"
    else:
        status = "Full-day"

    reason = input("Reason (if any): ") if status != "Full-day" else None

    cursor.execute("""
    UPDATE attendance
    SET logout_time=%s,working_hours=%s,status=%s,reason=%s
    WHERE id=%s
    """, (logout,hours,status,reason,row[0]))

    connection.commit()
    print(f" Logout | {status}")

def view_my_attendance(emp_id):
    cursor.execute("SELECT date,status,working_hours FROM attendance WHERE emp_id=%s",
                   (emp_id,))
    for r in cursor.fetchall():
        print(r)

# ---------------- REPORT ---------------- #
def daily_report():
    today = date.today()

    cursor.execute("""
    SELECT e.emp_id,e.name,e.role,e.salary,
           a.login_time,a.logout_time,a.working_hours,a.status
    FROM employees e
    LEFT JOIN attendance a
    ON e.emp_id=a.emp_id AND a.date=%s
    WHERE e.is_active=1
    """, (today,))

    print("\n DAILY REPORT")
    for r in cursor.fetchall():
        print(r)

# ---------------- PASSWORD ---------------- #
def change_password(emp_id):
    current = input("Current Password: ")

    cursor.execute("SELECT password_hash FROM employees WHERE emp_id=%s", (emp_id,))
    user = cursor.fetchone()

    if not bcrypt.checkpw(current.encode(), user[0].encode()):
        print(" Wrong password")
        return

    new = input("New Password: ")
    hashed = bcrypt.hashpw(new.encode(), bcrypt.gensalt()).decode()

    cursor.execute("UPDATE employees SET password_hash=%s WHERE emp_id=%s",
                   (hashed, emp_id))
    connection.commit()
    print(" Password changed")

# ---------------- MENUS ---------------- #
def admin_menu():
    print("\n1.Add Employee\n2.View\n3.Search\n4.Delete\n5.Update Salary\n6.Attendance Login\n7.Attendance Logout\n8.Report\n9.Logout")

def hr_menu():
    print("\n1.Add Employee\n2.View\n3.Search\n4.Update Salary\n5.Report\n6.Attendance Login\n7.Attendance Logout\n8.Logout")

def emp_menu():
    print("\n1.Attendance Login\n2.Attendance Logout\n3.My Attendance\n4.View Salary\n5.Change Password\n6.Logout")

# ---------------- MAIN ---------------- #
print("\n Welcome to EB Company ")

setup_database()
create_tables()
insert_default_users()

while True:
    print("\n1. Login\n2. Exit")
    first_choice = input("Choice: ")

    if first_choice == "2":
        print(" Thank you!")
        break

    emp_id, role = login()

    if not emp_id:
        continue

    while True:
        if role == "Admin":
            admin_menu()
        elif role == "HR":
            hr_menu()
        else:
            emp_menu()

        ch = input("Choice: ")

        if role == "Admin":
            if ch == "1": add_employee()
            elif ch == "2": view_employees()
            elif ch == "3": search_employee()
            elif ch == "4": delete_employee()
            elif ch == "5": update_salary()
            elif ch == "6": employee_login(emp_id)
            elif ch == "7": employee_logout(emp_id)
            elif ch == "8": daily_report()
            elif ch == "9": break

        elif role == "HR":
            if ch == "1": add_employee()
            elif ch == "2": view_employees()
            elif ch == "3": search_employee()
            elif ch == "4": update_salary()
            elif ch == "5": daily_report()
            elif ch == "6": employee_login(emp_id)
            elif ch == "7": employee_logout(emp_id)
            elif ch == "8": break

        else:
            if ch == "1": employee_login(emp_id)
            elif ch == "2": employee_logout(emp_id)
            elif ch == "3": view_my_attendance(emp_id)
            elif ch == "4": view_my_salary(emp_id)
            elif ch == "5": change_password(emp_id)
            elif ch == "6": break










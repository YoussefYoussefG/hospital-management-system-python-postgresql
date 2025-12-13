

import psycopg2
from datetime import datetime

# Simple console app to manage patients, doctors and appointments.
# Connection settings are read from a nearby `.env` file.


def load_env(path='.env'):
    # Read a `.env` file containing KEY=VALUE lines and return them as a dict.
    # Lines starting with `#` or blank lines are ignored.
    env = {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip()
    except FileNotFoundError:
        print(f"Warning: {path} not found. Please create it with DB connection details.")
    return env


def get_connection(env):
    # Connect to PostgreSQL using values from the `env` dict and return
    # an open connection object.
    conn = psycopg2.connect(
        host=env.get('DB_HOST', 'localhost'),
        port=env.get('DB_PORT', 5432),
        dbname=env.get('DB_NAME', 'MyDatabase'),
        user=env.get('DB_USER', 'postgres'),
        password=env.get('DB_PASSWORD', ''),
    )
    return conn


def create_tables(conn):
    # Create the tables 
    with conn.cursor() as cur:
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Patients (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            age INTEGER,
            gender VARCHAR(20)
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS Doctors (
            id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            specialty VARCHAR(200)
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS Appointments (
            id SERIAL PRIMARY KEY,
            patient_id INTEGER REFERENCES Patients(id) ON DELETE CASCADE,
            doctor_id INTEGER REFERENCES Doctors(id) ON DELETE CASCADE,
            date TIMESTAMP NOT NULL,
            reason TEXT
        )
        """)
        conn.commit()


# ----------------- Patient operations -----------------
def add_patient(conn):
    name = input('Patient name: ').strip()
    age = input('Age (leave blank if unknown): ').strip()
    gender = input('Gender: ').strip()
    age_val = int(age) if age else None
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO Patients (name, age, gender) VALUES (%s, %s, %s) RETURNING id",
            (name, age_val, gender)
        )
        new_id = cur.fetchone()[0]
        conn.commit()
    print(f'Added patient with id {new_id}')


def update_patient(conn):
    pid = input('Patient id to update: ').strip()
    if not pid.isdigit():
        print('Invalid id')
        return
    pid = int(pid)
    name = input('New name (leave blank to keep): ').strip()
    age = input('New age (leave blank to keep): ').strip()
    gender = input('New gender (leave blank to keep): ').strip()
    fields = []
    values = []
    if name:
        fields.append('name = %s')
        values.append(name)
    if age:
        fields.append('age = %s')
        values.append(int(age))
    if gender:
        fields.append('gender = %s')
        values.append(gender)
    if not fields:
        print('Nothing to update')
        return
    values.append(pid)
    q = 'UPDATE Patients SET ' + ', '.join(fields) + ' WHERE id = %s'
    with conn.cursor() as cur:
        cur.execute(q, tuple(values))
        conn.commit()
    print('Patient updated')


def delete_patient(conn):
    pid = input('Patient id to delete: ').strip()
    if not pid.isdigit():
        print('Invalid id')
        return
    pid = int(pid)
    with conn.cursor() as cur:
        cur.execute('DELETE FROM Patients WHERE id = %s', (pid,))
        conn.commit()
    print('Patient deleted (if existed)')


def display_appointments_for_patient(conn):
    pid = input('Patient id: ').strip()
    if not pid.isdigit():
        print('Invalid id')
        return
    pid = int(pid)
    with conn.cursor() as cur:
        cur.execute(
            '''SELECT a.id, a.date, a.reason, d.id, d.name, d.specialty
               FROM Appointments a JOIN Doctors d ON a.doctor_id = d.id
               WHERE a.patient_id = %s
               ORDER BY a.date''',
            (pid,)
        )
        rows = cur.fetchall()
    if not rows:
        print('No appointments found for this patient')
        return
    for r in rows:
        aid, adate, reason, did, dname, dspec = r
        print(f'Appointment {aid}: {adate} with Dr.{dname} ({dspec}) — Reason: {reason}')


# ----------------- Doctor operations -----------------
def add_doctor(conn):
    name = input('Doctor name: ').strip()
    specialty = input('Specialty: ').strip()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO Doctors (name, specialty) VALUES (%s, %s) RETURNING id', (name, specialty))
        new_id = cur.fetchone()[0]
        conn.commit()
    print(f'Added doctor with id {new_id}')


def update_doctor(conn):
    did = input('Doctor id to update: ').strip()
    if not did.isdigit():
        print('Invalid id')
        return
    did = int(did)
    name = input('New name (leave blank to keep): ').strip()
    specialty = input('New specialty (leave blank to keep): ').strip()
    fields = []
    values = []
    if name:
        fields.append('name = %s')
        values.append(name)
    if specialty:
        fields.append('specialty = %s')
        values.append(specialty)
    if not fields:
        print('Nothing to update')
        return
    values.append(did)
    q = 'UPDATE Doctors SET ' + ', '.join(fields) + ' WHERE id = %s'
    with conn.cursor() as cur:
        cur.execute(q, tuple(values))
        conn.commit()
    print('Doctor updated')


def delete_doctor(conn):
    did = input('Doctor id to delete: ').strip()
    if not did.isdigit():
        print('Invalid id')
        return
    did = int(did)
    with conn.cursor() as cur:
        cur.execute('DELETE FROM Doctors WHERE id = %s', (did,))
        conn.commit()
    print('Doctor deleted (if existed)')


def display_appointments_for_doctor(conn):
    did = input('Doctor id: ').strip()
    if not did.isdigit():
        print('Invalid id')
        return
    did = int(did)
    with conn.cursor() as cur:
        cur.execute(
            '''SELECT a.id, a.date, a.reason, p.id, p.name, p.age
               FROM Appointments a JOIN Patients p ON a.patient_id = p.id
               WHERE a.doctor_id = %s
               ORDER BY a.date''',
            (did,)
        )
        rows = cur.fetchall()
    if not rows:
        print('No appointments found for this doctor')
        return
    for r in rows:
        aid, adate, reason, pid, pname, page = r
        print(f'Appointment {aid}: {adate} with Patient {pname} (age {page}) — Reason: {reason}')


# ----------------- Appointment operation -----------------
def schedule_appointment(conn):
    pid = input('Patient id: ').strip()
    did = input('Doctor id: ').strip()
    date_str = input("Appointment date & time (YYYY-MM-DD HH:MM): ").strip()
    reason = input('Reason: ').strip()
    # Check that the provided IDs look like integers
    if not (pid.isdigit() and did.isdigit()):
        print('Patient id and Doctor id must be integers')
        return
    pid = int(pid); did = int(did)
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M')
    except ValueError:
        print('Invalid date format')
        return
    with conn.cursor() as cur:
        cur.execute('INSERT INTO Appointments (patient_id, doctor_id, date, reason) VALUES (%s, %s, %s, %s) RETURNING id',
                    (pid, did, dt, reason))
        new_id = cur.fetchone()[0]
        conn.commit()
    print(f'Scheduled appointment id {new_id}')


def print_menu():
    print('\n===== Hospital Management System =====')
    print('1. Add patient')
    print('2. Update patient')
    print('3. Delete patient')
    print('4. Display appointments for a patient')
    print('5. Add doctor')
    print('6. Update doctor')
    print('7. Delete doctor')
    print('8. Display appointments for a doctor')
    print('9. Schedule appointment')
    print('0. Exit')


def main():
    env = load_env('.env')
    if not env:
        print('No .env loaded. Please create a .env file with DB connection details.')
        print('Example keys: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD')

    # Connect to the database (errors will stop the program)
    conn = get_connection(env)

    # Create required tables (errors will stop the program)
    create_tables(conn)

    while True:
        print_menu()
        choice = input('Choose an option: ').strip()
        if choice == '1':
            add_patient(conn)
        elif choice == '2':
            update_patient(conn)
        elif choice == '3':
            delete_patient(conn)
        elif choice == '4':
            display_appointments_for_patient(conn)
        elif choice == '5':
            add_doctor(conn)
        elif choice == '6':
            update_doctor(conn)
        elif choice == '7':
            delete_doctor(conn)
        elif choice == '8':
            display_appointments_for_doctor(conn)
        elif choice == '9':
            schedule_appointment(conn)
        elif choice == '0':
            print('Exiting...')
            break
        else:
            print('Invalid option')

    conn.close()


if __name__ == '__main__':
    main()

import sqlite3
import os
from typing import Optional, Dict, List
import pandas as pd
from datetime import datetime

DB_FILE = os.path.join(os.getcwd(), 'sepsis_data.db')

def get_db_connection():
    """Get a connection to the SQLite database."""
    conn = sqlite3.connect(
        DB_FILE, 
        check_same_thread=False,
        detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
    )
    conn.row_factory = sqlite3.Row
    # Enable foreign key constraints
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def migrate_database():
    """Run database migrations to update schema."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Check if age and gender columns exist in patient_records
        cur.execute("PRAGMA table_info(patient_records)")
        columns = [row[1] for row in cur.fetchall()]
        
        # Add age column if it doesn't exist
        if 'age' not in columns:
            cur.execute("ALTER TABLE patient_records ADD COLUMN age INTEGER DEFAULT 65")
            print("Migration: Added age column to patient_records")
        
        # Add gender column if it doesn't exist  
        if 'gender' not in columns:
            cur.execute("ALTER TABLE patient_records ADD COLUMN gender TEXT DEFAULT 'Unknown'")
            print("Migration: Added gender column to patient_records")
        
        # Check if is_active column exists in users
        cur.execute("PRAGMA table_info(users)")
        user_columns = [row[1] for row in cur.fetchall()]
        
        if 'is_active' not in user_columns:
            cur.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")
            print("Migration: Added is_active column to users")
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Migration error (may be expected): {e}")
    finally:
        cur.close()
        conn.close()

def init_database():
    """Initialize database tables if they don't exist."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Create users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)
        
        # Create patients table (separate from records for better data management)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT UNIQUE NOT NULL,
                patient_name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create patient_records table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS patient_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                timestamp TIMESTAMP NOT NULL,
                temperature REAL NOT NULL,
                heart_rate INTEGER NOT NULL,
                respiratory_rate INTEGER NOT NULL,
                systolic_bp INTEGER NOT NULL,
                diastolic_bp INTEGER NOT NULL,
                wbc_count REAL NOT NULL,
                lactate REAL NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                risk_score REAL NOT NULL,
                risk_category TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
            )
        """)
        
        # Create index for faster queries
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_patient_records_patient_id 
            ON patient_records(patient_id)
        """)
        
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_patient_records_user_id 
            ON patient_records(user_id)
        """)
        
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_patient_records_timestamp 
            ON patient_records(timestamp)
        """)
        
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_patients_patient_id 
            ON patients(patient_id)
        """)
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()
    
    # Run migrations after initial schema creation
    migrate_database()

# User Management Functions

def create_user(username: str, password_hash: str, full_name: str, role: str) -> bool:
    """Create a new user in the database."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        """, (username, password_hash, full_name, role))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def get_user_by_username(username: str) -> Optional[Dict]:
    """Get user by username."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT id, username, password_hash, full_name, role, created_at, last_login
            FROM users
            WHERE username = ?
        """, (username,))
        
        row = cur.fetchone()
        if row:
            return {
                'id': row['id'],
                'username': row['username'],
                'password_hash': row['password_hash'],
                'full_name': row['full_name'],
                'role': row['role'],
                'created_at': row['created_at'],
                'last_login': row['last_login']
            }
        return None
    finally:
        cur.close()
        conn.close()

def update_user_last_login(username: str):
    """Update user's last login timestamp."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP
            WHERE username = ?
        """, (username,))
        conn.commit()
    finally:
        cur.close()
        conn.close()

# Patient Record Functions

def insert_patient_record(patient_data: Dict, user_id: int) -> bool:
    """Insert a patient record into the database."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            INSERT INTO patient_records (
                patient_id, user_id, timestamp, temperature, heart_rate,
                respiratory_rate, systolic_bp, diastolic_bp, wbc_count,
                lactate, age, gender, risk_score, risk_category
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_data['patient_id'],
            user_id,
            patient_data['timestamp'],
            patient_data['temperature'],
            patient_data['heart_rate'],
            patient_data['respiratory_rate'],
            patient_data['systolic_bp'],
            patient_data['diastolic_bp'],
            patient_data['wbc_count'],
            patient_data['lactate'],
            patient_data.get('age', 65),
            patient_data.get('gender', 'Unknown'),
            patient_data['risk_score'],
            patient_data['risk_category']
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def get_patient_records(user_id: Optional[int] = None, patient_id: Optional[str] = None) -> pd.DataFrame:
    """Get patient records from database with patient info joined."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        query = """
            SELECT 
                pr.patient_id, pr.timestamp, pr.temperature, pr.heart_rate,
                pr.respiratory_rate, pr.systolic_bp, pr.diastolic_bp, pr.wbc_count,
                pr.lactate, pr.risk_score, pr.risk_category,
                p.age, p.gender, p.patient_name
            FROM patient_records pr
            LEFT JOIN patients p ON pr.patient_id = p.patient_id
            WHERE 1=1
        """
        params = []
        
        if user_id is not None:
            query += " AND pr.user_id = ?"
            params.append(user_id)
        
        if patient_id is not None:
            query += " AND pr.patient_id = ?"
            params.append(patient_id)
        
        query += " ORDER BY pr.timestamp ASC"
        
        cur.execute(query, params)
        rows = cur.fetchall()
        
        if not rows:
            return pd.DataFrame()
        
        df = pd.DataFrame([dict(row) for row in rows])
        
        # Ensure timestamp column is datetime type
        if not df.empty and 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        return df
    finally:
        cur.close()
        conn.close()

def get_all_patient_records_for_user(user_id: int) -> pd.DataFrame:
    """Get all patient records for a specific user."""
    return get_patient_records(user_id=user_id)

def get_records_for_patient(patient_id: str, user_id: Optional[int] = None) -> pd.DataFrame:
    """Get all records for a specific patient."""
    return get_patient_records(user_id=user_id, patient_id=patient_id)

def get_patient_count(user_id: int) -> int:
    """Get count of unique patients for a user."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT COUNT(DISTINCT patient_id)
            FROM patient_records
            WHERE user_id = ?
        """, (user_id,))
        result = cur.fetchone()
        return result[0] if result else 0
    finally:
        cur.close()
        conn.close()

def get_total_record_count(user_id: int) -> int:
    """Get total count of records for a user."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT COUNT(*)
            FROM patient_records
            WHERE user_id = ?
        """, (user_id,))
        result = cur.fetchone()
        return result[0] if result else 0
    finally:
        cur.close()
        conn.close()

# Patient Management Functions

def create_patient(patient_id: str, patient_name: str, age: int, gender: str, created_by: int) -> bool:
    """Create a new patient profile."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            INSERT INTO patients (patient_id, patient_name, age, gender, created_by)
            VALUES (?, ?, ?, ?, ?)
        """, (patient_id, patient_name, age, gender, created_by))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def get_patient(patient_id: str) -> Optional[Dict]:
    """Get patient profile by patient ID."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT id, patient_id, patient_name, age, gender, created_by, created_at, updated_at
            FROM patients
            WHERE patient_id = ?
        """, (patient_id,))
        
        row = cur.fetchone()
        if row:
            return {
                'id': row['id'],
                'patient_id': row['patient_id'],
                'patient_name': row['patient_name'],
                'age': row['age'],
                'gender': row['gender'],
                'created_by': row['created_by'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            }
        return None
    finally:
        cur.close()
        conn.close()

def get_all_patients() -> List[Dict]:
    """Get all patient profiles."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT p.id, p.patient_id, p.patient_name, p.age, p.gender, 
                   p.created_at, p.updated_at,
                   COUNT(pr.id) as record_count,
                   MAX(pr.timestamp) as last_assessment,
                   MAX(pr.risk_score) as latest_risk_score,
                   MAX(pr.risk_category) as latest_risk_category
            FROM patients p
            LEFT JOIN patient_records pr ON p.patient_id = pr.patient_id
            GROUP BY p.id, p.patient_id, p.patient_name, p.age, p.gender, p.created_at, p.updated_at
            ORDER BY p.created_at DESC
        """)
        
        rows = cur.fetchall()
        return [dict(row) for row in rows]
    finally:
        cur.close()
        conn.close()

def update_patient(patient_id: str, patient_name: str = None, age: int = None, gender: str = None) -> bool:
    """Update patient profile."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        updates = []
        params = []
        
        if patient_name is not None:
            updates.append("patient_name = ?")
            params.append(patient_name)
        if age is not None:
            updates.append("age = ?")
            params.append(age)
        if gender is not None:
            updates.append("gender = ?")
            params.append(gender)
        
        if not updates:
            return False
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(patient_id)
        
        query = f"UPDATE patients SET {', '.join(updates)} WHERE patient_id = ?"
        cur.execute(query, params)
        conn.commit()
        return cur.rowcount > 0
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

# Admin Functions

def get_all_users() -> List[Dict]:
    """Get all users (admin only)."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            SELECT id, username, full_name, role, created_at, last_login, is_active
            FROM users
            ORDER BY created_at DESC
        """)
        
        rows = cur.fetchall()
        return [dict(row) for row in rows]
    finally:
        cur.close()
        conn.close()

def delete_user(user_id: int) -> bool:
    """Delete a user (admin only)."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def toggle_user_status(user_id: int) -> bool:
    """Toggle user active status (admin only)."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("""
            UPDATE users 
            SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
            WHERE id = ?
        """, (user_id,))
        conn.commit()
        return cur.rowcount > 0
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

def get_system_statistics() -> Dict:
    """Get system-wide statistics (admin only)."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        stats = {}
        
        cur.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
        stats['active_users'] = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM users")
        stats['total_users'] = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM patients")
        stats['total_patients'] = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM patient_records")
        stats['total_records'] = cur.fetchone()[0]
        
        cur.execute("""
            SELECT COUNT(*) FROM patient_records 
            WHERE timestamp >= datetime('now', '-24 hours')
        """)
        stats['records_24h'] = cur.fetchone()[0]
        
        cur.execute("""
            SELECT AVG(risk_score) FROM patient_records
            WHERE timestamp >= datetime('now', '-24 hours')
        """)
        result = cur.fetchone()
        stats['avg_risk_24h'] = round(result[0], 2) if result[0] else 0
        
        cur.execute("""
            SELECT COUNT(*) FROM patient_records 
            WHERE risk_category = 'Critical' AND timestamp >= datetime('now', '-24 hours')
        """)
        stats['critical_alerts_24h'] = cur.fetchone()[0]
        
        return stats
    finally:
        cur.close()
        conn.close()

def reset_database() -> bool:
    """Reset all patient and record data (admin only, keeps users)."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute("DELETE FROM patient_records")
        cur.execute("DELETE FROM patients")
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

# Role-based Permission Helpers

def has_permission(user_role: str, action: str) -> bool:
    """Check if a user role has permission for an action."""
    permissions = {
        'Admin': ['add_patient', 'view_patient', 'update_patient', 'record_vitals', 
                  'view_analysis', 'manage_users', 'system_stats', 'reset_database', 
                  'view_all_patients'],
        'Clinician': ['add_patient', 'view_patient', 'update_patient', 'record_vitals', 
                      'view_analysis', 'view_all_patients'],
        'Nurse': ['record_vitals', 'view_patient', 'view_analysis'],
        'Resident': ['view_patient', 'view_analysis']
    }
    
    return action in permissions.get(user_role, [])

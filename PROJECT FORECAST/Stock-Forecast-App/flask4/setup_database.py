"""
Setup Database Script
Jalankan script ini untuk membuat database dan tabel-tabel yang diperlukan
Pastikan MySQL/MariaDB di Laragon sudah berjalan!

Cara menjalankan:
1. Pastikan Laragon sudah Start dan MySQL running
2. Buka terminal/command prompt
3. cd ke folder flask4
4. Jalankan: python setup_database.py
"""

import pymysql
from pymysql.cursors import DictCursor

# Konfigurasi database (sesuaikan dengan setting Laragon Anda)
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = ''  # Laragon default adalah password kosong
DB_PORT = 3306

def create_database():
    """Create database if not exists"""
    print("=" * 60)
    print("TES FORECAST DATABASE SETUP")
    print("=" * 60)
    
    try:
        # Connect without database first
        print("\n[1] Connecting to MySQL server...")
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT,
            charset='utf8mb4'
        )
        print("    ✓ Connected to MySQL server")
        
        cursor = conn.cursor()
        
        # Create database
        print("\n[2] Creating database 'tes_forecast'...")
        cursor.execute("CREATE DATABASE IF NOT EXISTS tes_forecast CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("    ✓ Database created/verified")
        
        # Use database
        cursor.execute("USE tes_forecast")
        
        # Create tables
        print("\n[3] Creating tables...")
        
        # Table: forecast_sessions
        print("    - Creating 'forecast_sessions' table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecast_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_name VARCHAR(255) DEFAULT NULL,
                alpha DECIMAL(15, 10) NOT NULL,
                periods_ahead INT NOT NULL DEFAULT 3,
                start_month INT NOT NULL DEFAULT 1,
                start_year INT NOT NULL,
                total_data INT NOT NULL,
                mae DECIMAL(15, 4) DEFAULT NULL,
                mse DECIMAL(20, 4) DEFAULT NULL,
                rmse DECIMAL(15, 4) DEFAULT NULL,
                mape DECIMAL(10, 4) DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_created_at (created_at),
                INDEX idx_alpha (alpha)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("      ✓ 'forecast_sessions' created")
        
        # Table: forecast_data
        print("    - Creating 'forecast_data' table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecast_data (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id INT NOT NULL,
                no INT NOT NULL,
                periode INT NOT NULL,
                tahun VARCHAR(20) NOT NULL,
                aktual DECIMAL(15, 4) NOT NULL,
                s1 DECIMAL(15, 4) DEFAULT NULL,
                s2 DECIMAL(15, 4) DEFAULT NULL,
                s3 DECIMAL(15, 4) DEFAULT NULL,
                a_value DECIMAL(15, 4) DEFAULT NULL,
                b_value DECIMAL(15, 4) DEFAULT NULL,
                c_value DECIMAL(15, 4) DEFAULT NULL,
                forecast_value DECIMAL(15, 4) DEFAULT NULL,
                error_value DECIMAL(15, 4) DEFAULT NULL,
                abs_error DECIMAL(15, 4) DEFAULT NULL,
                error_squared DECIMAL(20, 4) DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES forecast_sessions(id) ON DELETE CASCADE,
                INDEX idx_session_id (session_id),
                INDEX idx_periode (periode)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("      ✓ 'forecast_data' created")
        
        # Table: forecast_predictions
        print("    - Creating 'forecast_predictions' table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecast_predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id INT NOT NULL,
                periode_ke INT NOT NULL,
                tahun VARCHAR(20) NOT NULL,
                predicted_value DECIMAL(15, 4) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES forecast_sessions(id) ON DELETE CASCADE,
                INDEX idx_session_id (session_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("      ✓ 'forecast_predictions' created")
        
        # Create views
        print("\n[4] Creating views...")
        
        print("    - Creating 'v_forecast_summary' view...")
        cursor.execute("DROP VIEW IF EXISTS v_forecast_summary")
        cursor.execute("""
            CREATE VIEW v_forecast_summary AS
            SELECT 
                fs.id AS session_id,
                fs.session_name,
                fs.alpha,
                fs.periods_ahead,
                CONCAT(
                    CASE fs.start_month 
                        WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar'
                        WHEN 4 THEN 'Apr' WHEN 5 THEN 'Mei' WHEN 6 THEN 'Jun'
                        WHEN 7 THEN 'Jul' WHEN 8 THEN 'Agu' WHEN 9 THEN 'Sep'
                        WHEN 10 THEN 'Okt' WHEN 11 THEN 'Nov' WHEN 12 THEN 'Des'
                    END, ' ', fs.start_year
                ) AS start_period,
                fs.total_data,
                fs.mae,
                fs.mse,
                fs.rmse,
                fs.mape,
                fs.created_at
            FROM forecast_sessions fs
            ORDER BY fs.created_at DESC
        """)
        print("      ✓ 'v_forecast_summary' created")
        
        conn.commit()
        
        print("\n" + "=" * 60)
        print("✓ DATABASE SETUP COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("\nDatabase: tes_forecast")
        print("Tables: forecast_sessions, forecast_data, forecast_predictions")
        print("Views: v_forecast_summary")
        print("\nAnda sekarang bisa menjalankan aplikasi Flask!")
        print("Jalankan: python app.py")
        
        conn.close()
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"\n❌ ERROR: Tidak bisa connect ke MySQL!")
        print(f"   Detail: {e}")
        print("\nPastikan:")
        print("  1. Laragon sudah Start")
        print("  2. MySQL/MariaDB running (cek di Laragon panel)")
        print("  3. Port 3306 tidak digunakan aplikasi lain")
        return False
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return False


def test_connection():
    """Test connection to database"""
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database='tes_forecast',
            port=DB_PORT,
            charset='utf8mb4'
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM forecast_sessions")
        count = cursor.fetchone()[0]
        
        print(f"\n✓ Connection test successful!")
        print(f"  Total sessions in database: {count}")
        
        conn.close()
        return True
    except Exception as e:
        print(f"\n❌ Connection test failed: {e}")
        return False


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_connection()
    else:
        success = create_database()
        if success:
            print("\n" + "-" * 60)
            print("Testing connection...")
            test_connection()

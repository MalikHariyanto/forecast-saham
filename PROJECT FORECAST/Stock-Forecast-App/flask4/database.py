"""
Database Module for TES Forecast App
Handles all database operations for storing and retrieving forecast data
"""

import pymysql
from pymysql.cursors import DictCursor
from datetime import datetime
from config import Config

class Database:
    """Database handler class for TES Forecast application"""
    
    def __init__(self):
        self.config = Config()
    
    def get_connection(self):
        """Get database connection"""
        return pymysql.connect(
            host=self.config.DB_HOST,
            user=self.config.DB_USER,
            password=self.config.DB_PASSWORD,
            database=self.config.DB_NAME,
            port=self.config.DB_PORT,
            charset='utf8mb4',
            cursorclass=DictCursor,
            autocommit=False
        )
    
    def test_connection(self):
        """Test database connection"""
        try:
            conn = self.get_connection()
            conn.close()
            return True, "Connection successful"
        except Exception as e:
            return False, str(e)
    
    def save_forecast_session(self, result, session_name=None):
        """
        Save a complete forecast session to database
        
        Args:
            result: Dictionary containing forecast results from triple_exponential_smoothing()
            session_name: Optional name for the session
        
        Returns:
            session_id: The ID of the saved session
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            
            # 1. Insert session
            session_sql = """
                INSERT INTO forecast_sessions 
                (session_name, alpha, periods_ahead, start_month, start_year, total_data, mae, mse, rmse, mape)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(session_sql, (
                session_name or f"Forecast {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                result['alpha'],
                result['periods_ahead'],
                result['start_month'],
                result['start_year'],
                result['total_data'],
                result['metrics']['MAE'],
                result['metrics']['MSE'],
                result['metrics']['RMSE'],
                result['metrics']['MAPE']
            ))
            session_id = cursor.lastrowid
            
            # 2. Insert calculation data
            data_sql = """
                INSERT INTO forecast_data 
                (session_id, no, periode, tahun, aktual, s1, s2, s3, a_value, b_value, c_value,
                 forecast_value, error_value, abs_error, error_squared, percentage_error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            for row in result['table']:
                forecast_val = row['forecast'] if row['forecast'] != '-' else None
                error_val = row['error'] if row['error'] != '-' else None
                abs_error_val = row['abs_error'] if row['abs_error'] != '-' else None
                error_sq_val = row['error_squared'] if row['error_squared'] != '-' else None
                pct_error_val = row['pct_error'] if isinstance(row['pct_error'], float) else None
                cursor.execute(data_sql, (
                    session_id,
                    row['no'],
                    row['periode'],
                    row['tahun'],
                    row['aktual'],
                    row['S1'],
                    row['S2'],
                    row['S3'],
                    row['a'],
                    row['b'],
                    row['c'],
                    forecast_val,
                    error_val,
                    abs_error_val,
                    error_sq_val,
                    pct_error_val
                ))
            
            # 3. Insert predictions
            prediction_sql = """
                INSERT INTO forecast_predictions 
                (session_id, periode_ke, tahun, predicted_value)
                VALUES (%s, %s, %s, %s)
            """
            
            future_labels = result['chart_data']['future_labels']
            future_values = result['chart_data']['future_values']
            
            for i, (label, value) in enumerate(zip(future_labels, future_values), 1):
                cursor.execute(prediction_sql, (
                    session_id,
                    i,
                    label,
                    value
                ))
            
            conn.commit()
            return session_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_all_sessions(self, limit=50):
        """Get all forecast sessions"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM v_forecast_summary
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))
            return cursor.fetchall()
        finally:
            conn.close()
    
    def get_session_by_id(self, session_id):
        """Get a specific session with all its data"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            
            # Get session info
            cursor.execute("SELECT * FROM forecast_sessions WHERE id = %s", (session_id,))
            session = cursor.fetchone()
            
            if not session:
                return None
            
            # Get calculation data
            cursor.execute("""
                SELECT * FROM forecast_data 
                WHERE session_id = %s 
                ORDER BY no
            """, (session_id,))
            data = cursor.fetchall()
            
            # Get predictions
            cursor.execute("""
                SELECT * FROM forecast_predictions 
                WHERE session_id = %s 
                ORDER BY periode_ke
            """, (session_id,))
            predictions = cursor.fetchall()
            
            return {
                'session': session,
                'data': data,
                'predictions': predictions
            }
        finally:
            conn.close()
    
    def delete_session(self, session_id):
        """Delete a session and all related data"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM forecast_sessions WHERE id = %s", (session_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def delete_all_sessions(self):
        """Delete all sessions and related data"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            # Delete from child tables first (if foreign key constraints exist)
            cursor.execute("DELETE FROM forecast_predictions")
            cursor.execute("DELETE FROM forecast_data")
            cursor.execute("DELETE FROM forecast_sessions")
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_session_data_for_chart(self, session_id):
        """Get session data formatted for chart display"""
        session_data = self.get_session_by_id(session_id)
        
        if not session_data:
            return None
        
        labels = [row['tahun'] for row in session_data['data']]
        actual = [float(row['aktual']) for row in session_data['data']]
        forecast = [float(row['forecast_value']) if row['forecast_value'] else 0 for row in session_data['data']]
        
        future_labels = [row['tahun'] for row in session_data['predictions']]
        future_values = [float(row['predicted_value']) for row in session_data['predictions']]
        
        return {
            'labels': labels,
            'actual': actual,
            'forecast': forecast,
            'future_labels': future_labels,
            'future_values': future_values
        }


# Create a global database instance
db = Database()

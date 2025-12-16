import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
import json
import math

# Database import
try:
    from database import db
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    print("Warning: Database module not available. Data will not be saved.")

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

def triple_exponential_smoothing(data, alpha, periods_ahead=3, start_year=2020, start_month=1):
    """
    Triple Exponential Smoothing (Brown's Method)
    Returns complete calculation table and forecast
    """
    n = len(data)
    
    # Month names
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
    
    # Initialize
    S1 = [0] * n  # Single smoothing (y')
    S2 = [0] * n  # Double smoothing (y'')
    S3 = [0] * n  # Triple smoothing (y''')
    
    a_values = [0] * n
    b_values = [0] * n
    c_values = [0] * n
    
    forecast = [0] * n
    error = [0] * n
    abs_error = [0] * n
    error_squared = [0] * n
    percentage_error = [0] * n
    
    # Initial values (using first data point) - Inisialisasi (baris t=1)
    # S1_1 = Y1, S2_1 = Y1, S3_1 = Y1
    S1[0] = data[0]
    S2[0] = data[0]
    S3[0] = data[0]
    
    # Inisialisasi a1, b1, c1 untuk periode pertama
    # a1 = 3*S1_1 - 3*S2_1 + S3_1 = Y1
    # b1 = 0, c1 = 0 (belum ada trend/acceleration di awal)
    a_values[0] = 3 * S1[0] - 3 * S2[0] + S3[0]  # = data[0]
    b_values[0] = 0
    c_values[0] = 0
    
    # Calculate smoothing values for t >= 2
    for t in range(1, n):
        S1[t] = alpha * data[t] + (1 - alpha) * S1[t-1]
        S2[t] = alpha * S1[t] + (1 - alpha) * S2[t-1]
        S3[t] = alpha * S2[t] + (1 - alpha) * S3[t-1]
    
    # Calculate a, b, c coefficients and forecasts
    alpha_sq = alpha ** 2
    one_minus_alpha_sq = (1 - alpha) ** 2
    
    # Forecast untuk periode 2 (F2 = a1 + b1*1 + 0.5*c1*1^2)
    if n > 1:
        forecast[1] = a_values[0] + b_values[0] * 1 + 0.5 * c_values[0] * 1
        error[1] = data[1] - forecast[1]
        abs_error[1] = abs(error[1])
        error_squared[1] = error[1] ** 2
        if data[1] != 0:
            percentage_error[1] = abs(error[1] / data[1]) * 100
    
    for t in range(1, n):
        # Coefficients for Brown's Triple Exponential Smoothing
        # a_t = 3*S1_t - 3*S2_t + S3_t
        a_values[t] = 3 * S1[t] - 3 * S2[t] + S3[t]
        
        # b_t = (α/2) * (1-α)² * [(6-5α)*S1_t - (10-8α)*S2_t + (4-3α)*S3_t]
        b_values[t] = (alpha / 2) * one_minus_alpha_sq * (
            (6 - 5 * alpha) * S1[t] - (10 - 8 * alpha) * S2[t] + (4 - 3 * alpha) * S3[t]
        )
        
        # c_t = (α² / (1-α)²) * (S1_t - 2*S2_t + S3_t)
        c_values[t] = (alpha_sq / one_minus_alpha_sq) * (S1[t] - 2 * S2[t] + S3[t])
        
        # Forecast for next period (m=1): F_{t+1} = a_t + b_t*1 + 0.5*c_t*1^2
        # This forecast will be used in the next period (t+1)
        if t < n - 1:
            forecast[t+1] = a_values[t] + b_values[t] * 1 + 0.5 * c_values[t] * 1
            error[t+1] = data[t+1] - forecast[t+1]
            abs_error[t+1] = abs(error[t+1])
            error_squared[t+1] = error[t+1] ** 2
            if data[t+1] != 0:
                percentage_error[t+1] = abs(error[t+1] / data[t+1]) * 100
    
    # Calculate future forecasts using last period's coefficients
    # F_{n+m} = a_n + b_n * m + 0.5 * c_n * m²
    future_forecasts = []
    last_a = a_values[-1]
    last_b = b_values[-1]
    last_c = c_values[-1]
    
    for m in range(1, periods_ahead + 1):
        future_forecast = last_a + last_b * m + 0.5 * last_c * (m ** 2)
        future_forecasts.append(round(future_forecast, 4))
    
    # Calculate accuracy metrics (excluding first period which has no forecast)
    # N = jumlah periode yang punya forecast (dari periode 2 sampai n)
    # Periode 1 tidak punya forecast, jadi tidak dihitung
    valid_abs_errors = [abs_error[i] for i in range(1, n)]
    valid_squared_errors = [error_squared[i] for i in range(1, n)]
    valid_pct_errors = [abs(error[i]) / abs(data[i]) for i in range(1, n) if data[i] != 0]
    N = len(valid_abs_errors)  # N = n - 1 (periode yang punya forecast)
    mae = sum(valid_abs_errors) / N if N > 0 else 0
    mse = sum(valid_squared_errors) / N if N > 0 else 0
    rmse = math.sqrt(mse) if mse > 0 else 0
    mape = (sum(valid_pct_errors) / N * 100) if N > 0 else 0
    
    # Generate month-year labels
    labels = []
    current_month = start_month
    current_year = start_year
    for t in range(n):
        labels.append(f"{month_names[current_month-1]} {current_year}")
        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1
    
    # Future labels
    future_labels = []
    for m in range(periods_ahead):
        future_labels.append(f"{month_names[current_month-1]} {current_year}")
        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1
    
    # Build calculation table with month-year
    calculation_table = []
    for t in range(n):
        # Calculate |Error|/Yt for this period
        if data[t] != 0:
            pe = abs_error[t] / data[t]
            pct_error = round(pe, 6)
        else:
            pct_error = '-'
        calculation_table.append({
            'no': t + 1,
            'periode': t + 1,
            'tahun': labels[t],
            'aktual': round(data[t], 4),
            'S1': round(S1[t], 4),
            'S2': round(S2[t], 4),
            'S3': round(S3[t], 4),
            'a': round(a_values[t], 4),
            'b': round(b_values[t], 4),
            'c': round(c_values[t], 4),
            'forecast': round(forecast[t], 4) if t > 0 else '-',
            'error': round(error[t], 4) if t > 0 else '-',
            'abs_error': round(abs_error[t], 4) if t > 0 else '-',
            'error_squared': round(error_squared[t], 4) if t > 0 else '-',
            'pct_error': pct_error
        })
    
    # Jika MAE, MSE, RMSE < 1 dan data input rata-rata > 1000, kemungkinan error dibagi 1000 (satuan ribuan), maka kalikan 1000
    avg_data = sum(data) / len(data) if data else 0
    scale = 1
    if avg_data > 1000 and mae < 1 and mse < 1 and rmse < 1:
        scale = 1000

    # MAPE identik Excel: rata-rata dari semua pct_error (float) di calculation_table, dikali 100
    mape_terms = [row['pct_error'] for row in calculation_table if isinstance(row['pct_error'], float)]
    mape_excel = (sum(mape_terms) / len(mape_terms) * 100) if mape_terms else 0

    return {
        'table': calculation_table,
        'metrics': {
            'MAE': round(mae * scale, 3),
            'MSE': round(mse * scale, 3),
            'RMSE': round(rmse * scale, 3),
            'MAPE': round(mape_excel, 2)
        },
        'future_forecasts': future_forecasts,
        'chart_data': {
            'labels': labels,
            'actual': [round(d, 4) for d in data],
            'forecast': [0] + [round(f, 4) for f in forecast[1:]],
            'future_labels': future_labels,
            'future_values': future_forecasts
        }
    }

@app.route('/')
def home():
    return render_template('home.html')



@app.route('/forecast', methods=['GET', 'POST'])
def forecast():
    result = None
    
    if request.method == 'POST':
        try:
            # Get form data
            data_input = request.form.get('data_values', '')
            alpha = float(request.form.get('alpha', 0.5))
            periods_ahead = int(request.form.get('periods_ahead', 3))
            start_year = int(request.form.get('start_year', 2020))
            start_month = int(request.form.get('start_month', 1))
            
            # Check if this is adding to existing data
            existing_data = request.form.get('existing_data', '')
            
            # Parse data - support various formats
            import re
            
            # Normalize input: replace tabs and multiple newlines with single newline
            data_input_clean = re.sub(r'[\t\r]+', '\n', data_input)
            
            # Parse all input lines (including existing_data) with correct logic
            def parse_number(s):
                s = s.strip()
                if re.match(r'^-?\d{1,3}(,\d{3})+(\.\d+)?$', s):
                    s = s.replace(',', '')
                elif re.match(r'^-?\d{1,3}(\.\d{3})+(,\d+)?$', s):
                    s = s.replace('.', '').replace(',', '.')
                elif re.match(r'^-?\d+(,\d+)?$', s):
                    s = s.replace(',', '.')
                elif re.match(r'^-?\d+(\.\d+)?$', s):
                    pass
                else:
                    s = s.replace(',', '').replace('.', '')
                try:
                    return float(s)
                except ValueError:
                    return 0.0

            # First split by newlines
            lines = [line.strip() for line in re.split(r'\n+', data_input_clean) if line.strip()]
            data_values = [parse_number(line) for line in lines]

            # If we have existing data, combine with new data
            if existing_data:
                existing_lines = [item.strip() for item in existing_data.split(',') if item.strip()]
                existing_values = [parse_number(item) for item in existing_lines]
                data_values = existing_values + data_values
                lines = existing_lines + lines

            if len(data_values) < 4:
                flash('Minimal 4 data diperlukan untuk Triple Exponential Smoothing!', 'error')
                # Preserve input on error
                result = {'data_input': '\n'.join(lines)}
            elif alpha <= 0 or alpha >= 1:
                flash('Alpha harus lebih dari 0 dan kurang dari 1 (tidak boleh 0 atau 1)!', 'error')
                result = {'data_input': '\n'.join(lines)}
            else:
                result = triple_exponential_smoothing(data_values, alpha, periods_ahead, start_year, start_month)
                result['alpha'] = alpha
                result['periods_ahead'] = periods_ahead
                # Simpan input asli untuk display
                result['data_input'] = '\n'.join(lines)
                result['start_year'] = start_year
                result['start_month'] = start_month
                result['total_data'] = len(data_values)
                # Save to database if available
                if DATABASE_AVAILABLE:
                    try:
                        session_name = request.form.get('session_name', None)
                        session_id = db.save_forecast_session(result, session_name)
                        result['session_id'] = session_id
                        flash(f'Data berhasil disimpan ke database! (ID: {session_id})', 'success')
                    except Exception as db_error:
                        flash(f'Data dihitung tapi gagal menyimpan ke database: {str(db_error)}', 'warning')
                
        except ValueError as e:
            flash(f'Error: Format data tidak valid. Pastikan input berupa angka.', 'error')
        except Exception as e:
            flash(f'Error dalam perhitungan: {str(e)}', 'error')
    
    return render_template('forecast.html', result=result)

@app.route('/api/forecast', methods=['POST'])
def api_forecast():
    """API endpoint for AJAX forecasting"""
    try:
        data = request.get_json()
        data_values = data.get('data_values', [])
        alpha = float(data.get('alpha', 0.5))
        periods_ahead = int(data.get('periods_ahead', 3))
        start_year = int(data.get('start_year', 2020))
        
        if len(data_values) < 4:
            return jsonify({'error': 'Minimal 4 data diperlukan'}), 400
        
        if alpha <= 0 or alpha >= 1:
            return jsonify({'error': 'Alpha harus lebih dari 0 dan kurang dari 1'}), 400
        
        result = triple_exponential_smoothing(data_values, alpha, periods_ahead, start_year)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== Database Routes ====================

@app.route('/history')
def history():
    """Show forecast history from database"""
    sessions = []
    db_status = False
    
    if DATABASE_AVAILABLE:
        try:
            db_status = db.test_connection()[0]
            if db_status:
                sessions = db.get_all_sessions(limit=50)
        except Exception as e:
            flash(f'Error mengambil data: {str(e)}', 'error')
    
    return render_template('history.html', sessions=sessions, db_status=db_status)


@app.route('/history/<int:session_id>')
def view_session(session_id):
    """View a specific forecast session"""
    if not DATABASE_AVAILABLE:
        flash('Database tidak tersedia!', 'error')
        return redirect(url_for('history'))
    
    try:
        session_data = db.get_session_by_id(session_id)
        if not session_data:
            flash('Session tidak ditemukan!', 'error')
            return redirect(url_for('history'))
        
        # Format data for display
        chart_data = db.get_session_data_for_chart(session_id)
        
        return render_template('view_session.html', 
                             session_data=session_data, 
                             chart_data=chart_data)
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('history'))


@app.route('/history/delete/<int:session_id>', methods=['POST'])
def delete_session(session_id):
    """Delete a forecast session"""
    if not DATABASE_AVAILABLE:
        flash('Database tidak tersedia!', 'error')
        return redirect(url_for('history'))
    
    try:
        if db.delete_session(session_id):
            flash('Session berhasil dihapus!', 'success')
        else:
            flash('Session tidak ditemukan!', 'error')
    except Exception as e:
        flash(f'Error menghapus: {str(e)}', 'error')
    
    return redirect(url_for('history'))


@app.route('/history/delete-all', methods=['POST'])
def delete_all_sessions():
    """Delete all forecast sessions"""
    if not DATABASE_AVAILABLE:
        flash('Database tidak tersedia!', 'error')
        return redirect(url_for('history'))
    
    try:
        if db.delete_all_sessions():
            flash('Semua riwayat berhasil dihapus!', 'success')
        else:
            flash('Gagal menghapus riwayat!', 'error')
    except Exception as e:
        flash(f'Error menghapus: {str(e)}', 'error')
    
    return redirect(url_for('history'))


@app.route('/api/db-status')
def db_status():
    """API to check database status"""
    if DATABASE_AVAILABLE:
        success, message = db.test_connection()
        return jsonify({
            'available': DATABASE_AVAILABLE,
            'connected': success,
            'message': message
        })
    return jsonify({
        'available': False,
        'connected': False,
        'message': 'Database module not loaded'
    })

if __name__ == '__main__':
    app.run(debug=True)
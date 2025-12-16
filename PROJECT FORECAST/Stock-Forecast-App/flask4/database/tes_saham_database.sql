-- =====================================================
-- Database: Triple Exponential Smoothing Forecast
-- Created: December 2025
-- =====================================================

-- Buat database
CREATE DATABASE IF NOT EXISTS tes_forecast;
USE tes_forecast;

-- =====================================================
-- Tabel 1: forecast_sessions
-- Menyimpan sesi/batch perhitungan forecast
-- =====================================================
CREATE TABLE IF NOT EXISTS forecast_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_name VARCHAR(255) DEFAULT NULL,
    alpha DECIMAL(10, 10) NOT NULL,
    periods_ahead INT NOT NULL DEFAULT 3,
    start_month INT NOT NULL DEFAULT 1,
    start_year INT NOT NULL,
    total_data INT NOT NULL,
    
    -- Metrics
    mae DECIMAL(15, 4) DEFAULT NULL,
    mse DECIMAL(20, 4) DEFAULT NULL,
    rmse DECIMAL(15, 4) DEFAULT NULL,
    mape DECIMAL(10, 4) DEFAULT NULL,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_created_at (created_at),
    INDEX idx_alpha (alpha)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- Tabel 2: forecast_data
-- Menyimpan data aktual dan hasil perhitungan TES
-- =====================================================
CREATE TABLE IF NOT EXISTS forecast_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    
    -- Period info
    no INT NOT NULL,
    periode INT NOT NULL,
    tahun VARCHAR(20) NOT NULL,  -- Format: "Jan 2020", "Feb 2020", etc.
    
    -- Data values
    aktual DECIMAL(15, 4) NOT NULL,
    
    -- Triple Exponential Smoothing values
    s1 DECIMAL(15, 4) DEFAULT NULL,  -- Single smoothing (y')
    s2 DECIMAL(15, 4) DEFAULT NULL,  -- Double smoothing (y'')
    s3 DECIMAL(15, 4) DEFAULT NULL,  -- Triple smoothing (y''')
    
    -- Coefficients
    a_value DECIMAL(15, 4) DEFAULT NULL,  -- Level coefficient
    b_value DECIMAL(15, 4) DEFAULT NULL,  -- Trend coefficient
    c_value DECIMAL(15, 4) DEFAULT NULL,  -- Acceleration coefficient
    
    -- Forecast and Error
    forecast_value DECIMAL(15, 4) DEFAULT NULL,
    error_value DECIMAL(15, 4) DEFAULT NULL,
    abs_error DECIMAL(15, 4) DEFAULT NULL,
    error_squared DECIMAL(20, 4) DEFAULT NULL,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Key
    FOREIGN KEY (session_id) REFERENCES forecast_sessions(id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_session_id (session_id),
    INDEX idx_periode (periode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- Tabel 3: forecast_predictions
-- Menyimpan hasil prediksi periode mendatang
-- =====================================================
CREATE TABLE IF NOT EXISTS forecast_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    
    -- Prediction info
    periode_ke INT NOT NULL,  -- m = 1, 2, 3, 4, 5, etc.
    tahun VARCHAR(20) NOT NULL,  -- Format: "Jul 2025", "Aug 2025", etc.
    predicted_value DECIMAL(15, 4) NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Key
    FOREIGN KEY (session_id) REFERENCES forecast_sessions(id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_session_id (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- View: v_forecast_summary
-- View untuk melihat ringkasan forecast
-- =====================================================
CREATE OR REPLACE VIEW v_forecast_summary AS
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
ORDER BY fs.created_at DESC;

-- =====================================================
-- View: v_forecast_detail
-- View untuk melihat detail perhitungan
-- =====================================================
CREATE OR REPLACE VIEW v_forecast_detail AS
SELECT 
    fd.session_id,
    fd.no,
    fd.periode,
    fd.tahun,
    fd.aktual,
    fd.s1,
    fd.s2,
    fd.s3,
    fd.a_value AS a,
    fd.b_value AS b,
    fd.c_value AS c,
    fd.forecast_value AS forecast,
    fd.error_value AS error,
    fd.abs_error,
    fd.error_squared,
    fd.percentage_error
FROM forecast_data fd
ORDER BY fd.session_id, fd.no;

-- =====================================================
-- Stored Procedure: sp_get_session_data
-- Mengambil semua data dari satu sesi
-- =====================================================
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS sp_get_session_data(IN p_session_id INT)
BEGIN
    -- Session info
    SELECT * FROM forecast_sessions WHERE id = p_session_id;
    
    -- Calculation data
    SELECT * FROM forecast_data WHERE session_id = p_session_id ORDER BY no;
    
    -- Predictions
    SELECT * FROM forecast_predictions WHERE session_id = p_session_id ORDER BY periode_ke;
END //
DELIMITER ;

-- =====================================================
-- Stored Procedure: sp_delete_session
-- Menghapus sesi dan semua data terkait
-- =====================================================
DELIMITER //
CREATE PROCEDURE IF NOT EXISTS sp_delete_session(IN p_session_id INT)
BEGIN
    DELETE FROM forecast_sessions WHERE id = p_session_id;
    -- Data di tabel lain akan terhapus otomatis karena ON DELETE CASCADE
END //
DELIMITER ;

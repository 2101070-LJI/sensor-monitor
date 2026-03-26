-- ============================================================
-- setup_db.sql  –  sensor_db 초기 구성 스크립트
-- ============================================================

CREATE DATABASE IF NOT EXISTS sensor_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE sensor_db;

-- ── 센서 데이터 테이블 ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS sensor_data (
    id          INT            NOT NULL AUTO_INCREMENT,
    sensor_id   VARCHAR(20)    NOT NULL,
    sensor_name VARCHAR(50)    NOT NULL,
    temperature DECIMAL(5,2)   NOT NULL,
    humidity    DECIMAL(5,2)   NOT NULL,
    pressure    DECIMAL(7,2)   NOT NULL,
    light       INT            NOT NULL,
    status      VARCHAR(10)    NOT NULL DEFAULT 'OK',
    recorded_at TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_sensor_id   (sensor_id),
    INDEX idx_recorded_at (recorded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ── 애플리케이션 전용 계정 ──────────────────────────────────
CREATE USER IF NOT EXISTS 'sensor_user'@'localhost' IDENTIFIED BY 'sensor123';
GRANT SELECT, INSERT, UPDATE, DELETE ON sensor_db.* TO 'sensor_user'@'localhost';
FLUSH PRIVILEGES;

-- ── 샘플 데이터 ────────────────────────────────────────────
INSERT INTO sensor_data (sensor_id, sensor_name, temperature, humidity, pressure, light, status)
VALUES
  ('SENS-001', 'Room A Sensor',     24.50, 55.30, 1013.25, 350, 'OK'),
  ('SENS-002', 'Room B Sensor',     22.10, 60.00, 1012.80, 200, 'OK'),
  ('SENS-003', 'Outdoor Sensor',    18.75, 72.50, 1010.00, 800, 'OK'),
  ('SENS-004', 'Server Room Sensor',19.30, 35.00, 1011.50, 450, 'OK'),
  ('SENS-005', 'Warehouse Sensor',  15.60, 68.00, 1009.75, 120, 'OK');

Create db/init.sql for MySQL 8.4 with two tables. Use CREATE TABLE IF NOT EXISTS.

Table readings:
- id BIGINT AUTO_INCREMENT PRIMARY KEY
- topic VARCHAR(100), device_id VARCHAR(50), recorded_at DATETIME(3)
- run_id VARCHAR(100), sequence_number BIGINT, is_synthetic BOOLEAN, telemetry JSON
- UNIQUE KEY uq_message (topic, run_id, sequence_number), it prevents duplicates
- INDEX idx_device_time (device_id, recorded_at)

Table events:
- id BIGINT AUTO_INCREMENT PRIMARY KEY
- device_id VARCHAR(50), recorded_at DATETIME(3), kind VARCHAR(50)
- measured_value DOUBLE, threshold_value DOUBLE
- INDEX idx_event_time (recorded_at)

Every column is NOT NULL. Do not create a database or users and do not insert data.

CREATE TABLE IF NOT EXISTS readings (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    topic VARCHAR(100) NOT NULL,
    device_id VARCHAR(50) NOT NULL,
    recorded_at DATETIME(3) NOT NULL,
    run_id VARCHAR(100) NOT NULL,
    sequence_number BIGINT NOT NULL,
    is_synthetic BOOLEAN NOT NULL,
    telemetry JSON NOT NULL,
    UNIQUE KEY uq_message (topic, run_id, sequence_number),
    INDEX idx_device_time (device_id, recorded_at)
);

CREATE TABLE IF NOT EXISTS events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(50) NOT NULL,
    recorded_at DATETIME(3) NOT NULL,
    kind VARCHAR(50) NOT NULL,
    measured_value DOUBLE NOT NULL,
    threshold_value DOUBLE NOT NULL,
    INDEX idx_event_time (recorded_at)
);

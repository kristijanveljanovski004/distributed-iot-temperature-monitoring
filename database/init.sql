
-- Create the temperature readings table

CREATE TABLE IF NOT EXISTS temperature_readings (
    id SERIAL PRIMARY KEY,

    sensor_id VARCHAR(50) NOT NULL,

    temperature DOUBLE PRECISION NOT NULL,

    timestamp TIMESTAMPTZ NOT NULL,

    status VARCHAR(10) NOT NULL,

    CHECK (status IN ('NORMAL', 'HIGH'))
);


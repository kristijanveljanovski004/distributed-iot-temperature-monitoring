
import os
import logging

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException


# PostgreSQL configuration
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "temperature_db")
DB_USER = os.getenv("DB_USER", "temperature_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "temperature_password")


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [API] %(levelname)s: %(message)s"
)


# Create the FastAPI application
app = FastAPI(
    title="IoT Temperature Monitoring API",
    description=(
        "REST API for the Distributed IoT "
        "Temperature Monitoring System"
    ),
    version="1.0.0"
)


# Connect to PostgreSQL
def get_connection():

    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        connect_timeout=5
    )


# Execute a database query
def fetch_data(query, parameters=None):

    connection = None

    try:

        connection = get_connection()

        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(query, parameters)

            results = cursor.fetchall()

            return [dict(row) for row in results]

    except psycopg2.Error as error:

        logging.error("Database error: %s", error)

        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable"
        )

    finally:

        if connection is not None:
            connection.close()


# Endpoint 1: System information
@app.get("/")
def system_information():

    return {
        "message": "Distributed IoT Temperature Monitoring System",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "temperatures": "/temperatures",
            "latest": "/temperatures/latest",
            "alerts": "/alerts",
            "sensors": "/sensors",
            "documentation": "/docs"
        }
    }


# Endpoint 2: All temperature readings
@app.get("/temperatures")
def get_temperatures():

    query = """
        SELECT id, sensor_id, temperature, timestamp, status
        FROM temperature_readings
        ORDER BY timestamp DESC, id DESC
    """

    return fetch_data(query)


# Endpoint 3: Latest reading from each sensor
@app.get("/temperatures/latest")
def get_latest_temperatures():

    query = """
        SELECT DISTINCT ON (sensor_id)
            id,
            sensor_id,
            temperature,
            timestamp,
            status
        FROM temperature_readings
        ORDER BY sensor_id, timestamp DESC, id DESC
    """

    return fetch_data(query)


# Endpoint 4: High-temperature alerts
@app.get("/alerts")
def get_alerts():

    query = """
        SELECT id, sensor_id, temperature, timestamp, status
        FROM temperature_readings
        WHERE status = %s
        ORDER BY timestamp DESC, id DESC
    """

    return fetch_data(query, ("HIGH",))


# Endpoint 5: Available sensors
@app.get("/sensors")
def get_sensors():

    query = """
        SELECT DISTINCT sensor_id
        FROM temperature_readings
        ORDER BY sensor_id
    """

    results = fetch_data(query)

    return {
        "sensors": [
            row["sensor_id"] for row in results
        ],
        "count": len(results)
    }


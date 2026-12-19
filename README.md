# Distributed IoT Temperature Monitoring System

Distributed Systems semester project — Kristijan Veljanovski

## Overview
Two simulated sensors publish JSON temperature readings every five seconds. Eclipse Mosquitto routes MQTT events to a Python processor, which validates readings, classifies temperatures above 30°C as HIGH (otherwise NORMAL), and stores them in PostgreSQL. FastAPI exposes stored readings through HTTP. Five services run on a shared Docker Compose network.

## Prerequisites and startup
Docker Engine with Docker Compose v2 or later; a terminal (Ubuntu/WSL2 is suitable). From the repository root:

```bash
cp -n .env.example .env
sudo docker compose config --quiet
sudo docker compose up -d --build
sudo docker compose ps
```

Use `sudo` only if your Docker installation requires it. Open http://localhost:8000/docs. Allow time for startup and the first readings.

## Architecture
```mermaid
flowchart LR
 P[Producer: two sensors] -->|MQTT JSON: sensors/temperature| B[Mosquitto]
 B -->|MQTT subscription| C[Processor]
 C -->|SQL INSERT| D[(PostgreSQL)]
 A[FastAPI] -->|SQL SELECT| D
 U[Browser] -->|HTTP GET: 8000| A
 D --- V[(Persistent volume)]
```

## Example event
Topic: `sensors/temperature`, MQTT QoS 0.
```json
{"sensor_id":"sensor_1","temperature":34.44,"timestamp":"2026-12-19T15:38:23.665753Z"}
```

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Service information |
| GET | `/temperatures` | Stored readings |
| GET | `/temperatures/latest` | Latest reading per sensor |
| GET | `/alerts` | HIGH readings |
| GET | `/sensors` | Available sensor IDs |
| GET | `/docs` | Interactive Swagger UI |

## Tests
```bash
sudo docker compose exec mqtt-broker mosquitto_sub -h localhost -t sensors/temperature -q 0 -v -C 4
sudo docker compose logs --tail 20 temperature-processor
sudo docker compose exec postgres psql -U temperature_user -d temperature_db -c 'SELECT * FROM temperature_readings ORDER BY id DESC LIMIT 10;'
curl -s http://localhost:8000/temperatures/latest
curl -s http://localhost:8000/sensors
```
Database credentials in these examples are the local demonstration defaults.

## Controlled failure
Stop only the broker with `sudo docker compose stop mqtt-broker`. Inspect service status and logs, compare database counts twice during the outage, and query the API. Restart only the broker with `sudo docker compose start mqtt-broker`. Allow up to 30 seconds or more for reconnect attempts, then check new readings and unchanged producer/processor start times. See [demo guide](docs/demo-guide.md).

Observed experiment: 738 rows before shutdown, 746 after shutdown and again 15 seconds later, 868 after recovery. API returned HTTP 200 during the outage. Producer and processor container IDs and start times remained unchanged; restart counts were zero.

## Shutdown and limitations
`sudo docker compose stop` stops services; `sudo docker compose up -d` resumes them. Do not remove the database volume if you want to preserve readings. MQTT QoS 0 provides no delivery guarantee or replay of missed readings. The single broker and database are not replicated. Anonymous MQTT and local demo credentials are not production security. Sensors are simulated.

## Documentation
- [Architecture and schema](docs/architecture.md)
- [Technical report](docs/technical-report.pdf)
- [Live demonstration and defense](docs/demo-guide.md)
- [Testing screenshots](docs/screenshots/)

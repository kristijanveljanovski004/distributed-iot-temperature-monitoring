# Live demonstration and oral defense

## 5–8 minute demonstration
Run from the project root. Open Swagger at http://localhost:8000/docs before presenting.

1. Explain the five services and asynchronous MQTT versus synchronous HTTP.
2. Show `sudo docker compose ps`.
3. Observe four live messages: `sudo docker compose exec mqtt-broker mosquitto_sub -h localhost -t sensors/temperature -q 0 -v -C 4`.
4. Show processing: `sudo docker compose logs --tail 15 temperature-processor`.
5. Show SQL records and Swagger GET /temperatures/latest and /alerts.
6. Record database count and container identity using the commands below. Stop only the broker. Show other services remain up and API returns 200 with historical readings. Compare counts twice after shutdown.
7. Start only the broker, wait for reconnection, show new rows and unchanged container identities. Explain QoS 0 limitations.

```bash
sudo docker compose exec postgres psql -U temperature_user -d temperature_db -c 'SELECT COUNT(*) FROM temperature_readings;'
sudo docker inspect --format '{{.Name}} ID={{.Id}} Started={{.State.StartedAt}} Restarts={{.RestartCount}}' temperature-producer temperature-processor
sudo docker compose stop mqtt-broker
sudo docker compose ps -a
sudo docker compose logs --tail 10 temperature-producer
curl -s -o /dev/null -w 'HTTP %{http_code}\n' http://localhost:8000/temperatures/latest
```
Repeat the count command twice, separated by 15 seconds. Then:
```bash
sudo docker compose start mqtt-broker
sleep 35
sudo docker compose logs temperature-producer temperature-processor | grep -E 'Connected to MQTT broker|Disconnected from MQTT broker|Subscription requested'
sudo docker compose exec postgres psql -U temperature_user -d temperature_db -c 'SELECT * FROM temperature_readings ORDER BY id DESC LIMIT 10;'
```
Repeat count and inspect commands. If reconnection is still pending, allow additional time and inspect logs.

## Defense questions
| Question | Answer |
|---|---|
| Why distributed? | Independent processes communicate through network protocols and can fail independently, even on one physical host. |
| Why MQTT? | Lightweight asynchronous publish/subscribe decouples producers and consumers. |
| What is a broker? | It routes publications to matching subscriptions. |
| Why FastAPI? | It exposes synchronous HTTP queries and interactive OpenAPI documentation. |
| Why PostgreSQL? | Durable relational storage, SQL queries and constraints. |
| Why Docker Compose? | Reproducible multi-container configuration, network and startup dependencies. |
| Why service names? | Docker DNS resolves services inside the shared network; localhost means the current container. |
| What happens at 30°C? | NORMAL; only values strictly above 30 are HIGH. |
| How does reconnect work? | Paho retries with backoff; the processor subscribes again in on_connect. |
| Is this exactly-once delivery? | No. QoS 0 is best effort; missed readings are not replayed. |
| Is the system highly available? | No. It demonstrates partial-failure isolation and recovery, not replicated high availability. |
| What if the database fails? | Inserts may fail and readings may be lost; API database queries may fail. |
| How is data persistent? | PostgreSQL stores its files in a named Docker volume. |
| How are bad messages handled? | Required fields, numeric finite temperature and timezone-aware timestamp are validated; invalid messages are rejected. |
| Future improvements? | Authentication/TLS, durable messaging, retries, connection pooling, pagination, monitoring and replication. |

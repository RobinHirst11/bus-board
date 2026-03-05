# busboard

A lightweight Flask API that wraps [nextbus.org.uk](https://nextbus.org.uk) and [bustimes.org](https://bustimes.org) to expose real-time bus departure and vehicle information at a given stop.

## Usage

```
GET /?atco=<stop_id>&service=<line>&query=<query>
```

### Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `atco` | Yes | ATCO stop code (e.g. `450018537`) |
| `service` | Yes | Line/service number (e.g. `542`) |
| `query` | Yes | What to return (see below) |

### Queries

| Query | Description |
|-------|-------------|
| `next-arrival` | Scheduled and expected times, destination, line |
| `destination` | Destination of the next bus |
| `status` | Journey status |
| `operator` | Operator name and parent group |
| `fuel-type` | Fuel type and whether the vehicle is electric |
| `livery` | Vehicle livery |
| `bus-type` | Vehicle type, double decker flag, coach flag |
| `registration` | Registration plate and fleet code |
| `fleet-number` | Fleet number and fleet code |
| `garage` | Garage code and name |
| `all` | Full cleaned response combining bus, trip, and vehicle data |

### Example

```
GET /?atco=450018537&service=542&query=next-arrival
```

```json
{
  "destination": "Norton Tower",
  "expected": "2026-03-05T09:56:00Z",
  "line": "542",
  "scheduled": "2026-03-05T09:56:00Z"
}
```

## Running

### Local

```bash
pip install -r requirements.txt
python bus/main.py
```

### Docker

```bash
docker build -t busboard .
docker run -p 5000:5000 busboard
```

## Health Check

```
GET /health
```

Returns `{"status": "ok"}` if the service is up.

## Caching

- Departure data: 30 second TTL
- Trip and vehicle data: 5 minute TTL

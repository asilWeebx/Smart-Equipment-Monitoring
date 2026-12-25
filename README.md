# Smart-Equipment-Monitoring

Real-time monitoring dashboard for three simulated industrial machines.
INHA, Programming with Python, Group 1.

Machine data arrives over MQTT (`group01/#`), is validated, stored in MySQL and
shown on a Flask dashboard that updates without reloading the page.
The data is synthetic and must not be used for real industrial control.

## Structure

| File | Purpose | Branch |
| --- | --- | --- |
| `agent.py`, `config.py`, `reading.py`, `main.py`, `Dockerfile`, `Jenkinsfile` | RAG coding agent, shared base, deployment | `feature/agent-devops` |
| `mqtt_client.py` | MQTT connection, JSON validation, live state | `feature/mqtt` |
| `storage.py`, `db/init.sql` | MySQL storage, duplicates, history | `feature/storage` |
| `analytics.py`, `charts.py` | Average, peak, alarms, Matplotlib charts | `feature/analytics` |
| `app.py`, `templates/` | Flask pages and JSON API | `feature/dashboard` |
| `prompts/` | Development prompt of each module | with its module |
| `docs/data_dictionary.md` | MQTT fields, types, units | `feature/mqtt` |

`reading.py` is the data format shared by every module, change it only together.

## Run locally

Python 3.12 is required.

```bash
python3.12 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then fill in the values
docker compose up -d mysql      # database only
python main.py
```

Open http://127.0.0.1:5055

## Settings

Every setting is read from the environment or `.env` by `config.py`.
`.env.example` lists all of them. Never commit `.env`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `MQTT_HOST` | empty | Broker address, given by the teacher |
| `MQTT_PORT` | `8883` | Broker port. Local Mosquitto uses `1883` |
| `MQTT_TLS` | `true` | Encrypted connection. Set `false` for local Mosquitto and the simulator |
| `MQTT_CA_CERTS` | empty | CA certificate file. Empty means the system certificates |
| `MQTT_USERNAME`, `MQTT_PASSWORD` | empty | Broker credentials, only in `.env` |
| `MQTT_TOPIC` | `group01/#` | Subscription of Group 1 |
| `ALARM_TEMPERATURE_HIGH` | `80` | Event when the temperature is above it, °C |
| `ALARM_VIBRATION_HIGH` | `4.5` | Event when the vibration is above it, mm/s |
| `ALARM_OIL_LEVEL_LOW` | `25` | Event when the oil level is below it, % |
| `STALE_SECONDS` | `10` | Data of a machine older than this is marked stale |

An event is saved when an alarm starts, not every second while it lasts. After a
restart of the application an alarm that still lasts is saved once more.

The alarm defaults follow the warning limits of the simulator. The vibration
limit is the start of zone C of ISO 10816 for large machines. Change them in
`.env` when the Data Dictionary gives other limits.

## Tests

```bash
python -m pytest
```

Tests never connect to the live broker or the real database.

## Run with Docker

```bash
docker compose up -d --build
```

This starts MySQL and the application, also on http://127.0.0.1:5055

## Coding agent

The group maintains `agent.py`, the prompts and the tests. The agent writes the
application code:

1. It takes the task from `prompts/<module>.md` or from the keyboard.
2. It retrieves related documentation from the RAG knowledge base.
3. Aider writes the code with a local Ollama model.
4. The agent runs the tests and returns errors to the model, up to three times.
5. It shows the changes and asks for approval.
6. After `y` Aider commits the code and pushes the current branch with its
   `/git` command. Every agent commit names Aider as co-author
   (`Co-authored-by: aider ...`), so Aider appears among the contributors.

```bash
pip install -r requirements-agent.txt
ollama pull qwen2.5-coder:3b
ollama pull nomic-embed-text

python agent.py --index                          # build the knowledge base
python agent.py --search "reconnect to broker"   # check retrieval
python agent.py mqtt                             # develop one module
```

The sources of the knowledge base and how retrieval works are described in
[docs/rag.md](docs/rag.md). The broker port, TLS and topic prefix given to the
model are at the top of `agent.py`.

Base modules, in this order: `config`, `reading`, `database`, `page`, `app`, `main`.
Group modules: `mqtt`, `storage`, `analytics`, `charts`, `dashboard`.

## Team workflow

1. Create your branch: `git switch -c feature/mqtt`
2. Complete `prompts/mqtt.md`, write `tests/test_mqtt_client.py` and commit both.
3. Run `python agent.py mqtt`, read the code it shows and approve it with `y`.
4. Open a Pull Request to `main`.
5. After a merge, update your branch: `git pull origin main`

Nobody pushes to `main` directly. Each student commits from their own account.
Never commit `.env` or broker credentials.

## CI/CD

Jenkins checks GitHub every two minutes and runs: checkout, syntax check,
tests, image build, deployment, HTTP check of `/health`.
It needs a *Secret file* credential with the ID `equipment-monitoring-env`
that contains the completed `.env` file.

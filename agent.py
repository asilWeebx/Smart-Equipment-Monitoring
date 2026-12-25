"""RAG coding agent.

python agent.py --index             build the knowledge base
python agent.py --search "question" show what the RAG finds
python agent.py mqtt                develop one module from prompts/mqtt.md
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import requests
from bs4 import BeautifulSoup


# Files the agent may edit for each module, and the tests it must pass

MODULES = {
    "config": (["config.py"], "tests/test_config.py"),
    "reading": (["reading.py"], "tests/test_reading.py"),
    "page": (["templates/index.html"], "tests/test_page.py"),
    "app": (["app.py"], "tests/test_app.py"),
    "main": (["main.py"], "tests/test_main.py"),
    "database": (["db/init.sql"], "tests/test_database.py"),
    "mqtt": (["mqtt_client.py"], "tests/test_mqtt_client.py"),
    "storage": (["storage.py"], "tests/test_storage.py"),
    "analytics": (["analytics.py"], "tests/test_analytics.py"),
    "charts": (["charts.py"], "tests/test_charts.py"),
    "dashboard": (["app.py", "templates/index.html"], "tests/test_dashboard.py"),
}


# MQTT broker connection parameters
# The host, user name and password are only in .env, config.py reads them.

MQTT_PORT = 8883
MQTT_TLS = True
MQTT_TOPIC_PREFIX = "group01"
MQTT_TOPIC = MQTT_TOPIC_PREFIX + "/#"


# Rules for every task. The task of each module is in prompts/<module>.md

DEVELOPMENT_PROMPT = f"""
Project: real-time monitoring of three industrial machines.
Stack: Python 3.12, Flask, paho-mqtt 2, mysql-connector-python, Matplotlib, Pytest.
Data flow: MQTT message -> Reading -> LiveState and MySQL -> Flask JSON API -> web page.
Use the Reading and Event classes from reading.py.
Functions use every reading they receive, without filtering.
Read every setting from config.py. Never write a host, user or password in the code.
Use exactly the file, class, function and parameter names given in the task.
JSON keys, types and units are in docs/data_dictionary.md. Do not invent other keys.
MQTT broker: port {MQTT_PORT}, TLS {"on" if MQTT_TLS else "off"}, subscription {MQTT_TOPIC}.
Device topics look like {MQTT_TOPIC_PREFIX}/industrial/machine01.
Create the MQTT client with mqtt.Client(mqtt.CallbackAPIVersion.VERSION2).
When config.MQTT_TLS is True, call client.tls_set(ca_certs=config.MQTT_CA_CERTS or None) before connecting.
Call client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD) only when config.MQTT_USERNAME is not empty.
Subscribe in on_connect(client, userdata, flags, reason_code, properties).
Use reconnect_delay_set, connect_async and loop_start, so a lost broker does not stop the app.
Alarm limits come from config.ALARM_THRESHOLDS. Never write a limit in the code.
Protect data shared between threads with threading.Lock.
Malformed payloads and unsupported topics must not crash the application.
Use SQL parameters (%s). Topic, run ID and sequence number identify a duplicate.
Use the Matplotlib Figure class with the Agg backend, not pyplot.
Write short, simple functions that a student can explain.
"""


# Configuration

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "nomic-embed-text"
CODING_MODEL = "ollama_chat/qwen2.5-coder:3b"

DATABASE = Path("knowledge.json")
CONTEXT = Path("rag_context.md")
GIT_COMMANDS = Path(".aider.git_commands")

CHUNK_SIZE = 1200
TOP_K = 3
MAX_ATTEMPTS = 3

DOCUMENTATION = [
    # Project data dictionary
    "docs/data_dictionary.md",
    # MQTT
    "https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html",
    "https://eclipse.dev/paho/files/paho.mqtt.python/html/migrations.html",
    # MQTT over TLS
    "https://mosquitto.org/man/mosquitto-tls-7.html",
    # Flask and JSON APIs
    "https://flask.palletsprojects.com/en/stable/quickstart/",
    "https://flask.palletsprojects.com/en/stable/patterns/javascript/",
    # JSON processing
    "https://docs.python.org/3.12/library/json.html",
    "https://docs.python.org/3.12/tutorial/errors.html",
    # Concurrent execution and thread safety
    "https://docs.python.org/3.12/library/threading.html",
    "https://docs.python.org/3.12/library/queue.html",
    # MySQL
    "https://dev.mysql.com/doc/connector-python/en/connector-python-example-connecting.html",
    "https://dev.mysql.com/doc/connector-python/en/connector-python-example-cursor-transaction.html",
    "https://dev.mysql.com/doc/connector-python/en/connector-python-example-cursor-select.html",
    "https://dev.mysql.com/doc/refman/8.4/en/insert-on-duplicate.html",
    # Matplotlib
    "https://matplotlib.org/stable/users/explain/quick_start.html",
    "https://matplotlib.org/stable/gallery/user_interfaces/web_application_server_sgskip.html",
    # Automated testing
    "https://flask.palletsprojects.com/en/stable/testing/",
    "https://docs.pytest.org/en/stable/how-to/assert.html",
    "https://docs.pytest.org/en/stable/how-to/fixtures.html",
    "https://docs.pytest.org/en/stable/how-to/monkeypatch.html",
    "https://docs.python.org/3.12/library/unittest.mock.html",
]

os.chdir(Path(__file__).resolve().parent)
os.environ["OLLAMA_API_BASE"] = OLLAMA_URL


# Generate embeddings using Ollama

def embed(texts):
    response = requests.post(
        OLLAMA_URL + "/api/embed",
        json={"model": EMBED_MODEL, "input": texts},
        timeout=300
    )
    response.raise_for_status()

    return response.json()["embeddings"]


# Read one documentation source, a web page or a local file

def load_text(source):
    if not source.startswith("https://"):
        return Path(source).read_text(encoding="utf-8")

    response = requests.get(source, timeout=60)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")

    for tag in soup.select("script, style, nav, header, footer"):
        tag.decompose()

    main_part = soup.find("main") or soup.body

    return main_part.get_text(" ", strip=True)


# Build the RAG knowledge base

def build_knowledge():
    records = []

    for source in DOCUMENTATION:
        print("Indexing:", source)

        text = load_text(source)
        chunks = [
            text[i:i + CHUNK_SIZE]
            for i in range(0, len(text), CHUNK_SIZE - 200)
        ]

        for start in range(0, len(chunks), 16):
            batch = chunks[start:start + 16]
            vectors = embed(["search_document: " + chunk for chunk in batch])

            for chunk, vector in zip(batch, vectors):
                records.append({
                    "source": source,
                    "text": chunk,
                    "embedding": vector
                })

    DATABASE.write_text(json.dumps(records), encoding="utf-8")

    print("Indexed chunks:", len(records))


# Retrieve the most similar documentation chunks

def retrieve(task):
    records = json.loads(DATABASE.read_text(encoding="utf-8"))

    query = np.array(embed(["search_query: " + task])[0])
    vectors = np.array([record["embedding"] for record in records])

    scores = (vectors @ query) / (
        np.linalg.norm(vectors, axis=1) * np.linalg.norm(query) + 1e-12
    )
    indexes = np.argsort(scores)[-TOP_K:][::-1]

    sections = [DEVELOPMENT_PROMPT, "# Retrieved Technical Documentation"]

    for index in indexes:
        record = records[index]
        print("Retrieved:", record["source"], round(float(scores[index]), 3))
        sections.append("Source: " + record["source"] + "\n\n" + record["text"])

    CONTEXT.write_text("\n\n---\n\n".join(sections), encoding="utf-8")


# Execute a command

def run(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace"
    )
    output = result.stdout + result.stderr
    print(output)

    return result.returncode, output


# Validate the generated code: syntax first, then the tests of every finished module

def test_project(test_file):
    sources = [str(path) for path in Path(".").glob("*.py")]

    code, output = run([sys.executable, "-m", "py_compile", *sources])

    if code != 0:
        return code, output

    tests = {test_file}

    for files, name in MODULES.values():
        if Path(name).exists() and all(Path(file).exists() for file in files):
            tests.add(name)

    return run([sys.executable, "-m", "pytest", "-q", *sorted(tests)])


# Invoke Aider

def generate_code(task, files, test_file):
    references = [
        str(CONTEXT), "reading.py", "config.py", "docs/data_dictionary.md", test_file
    ]
    read_options = []

    # The page is long, so the model writes only the changed lines of it
    has_page = any(name.endswith(".html") for name in files)
    edit_format = "diff" if has_page else "whole"

    for name in references:
        if name not in files and Path(name).exists():
            read_options += ["--read", name]

    return subprocess.run([
        "aider",
        "--model", CODING_MODEL,
        "--edit-format", edit_format,
        "--no-auto-lint",
        "--map-tokens", "0",
        "--no-analytics",
        "--no-auto-commits",
        "--no-dirty-commits",
        "--yes-always",
        "--no-detect-urls",
        *read_options,
        "--message", task,
        *files
    ]).returncode


# Generate, test and correct the code

def develop(task, files, test_file):
    rules = "\nEdit only: " + ", ".join(files) + "\nDo not modify the tests."
    prompt = task + "\nPreserve existing functionality." + rules

    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"\nAttempt {attempt}/{MAX_ATTEMPTS}")

        if generate_code(prompt, files, test_file) != 0:
            print("Aider execution failed.")
            return False

        code, output = test_project(test_file)

        if code == 0:
            print("\nAll automated checks passed.")
            return True

        prompt = (
            task
            + "\nCorrect the following errors:\n"
            + output[-4000:]
            + rules
        )

    print("Maximum correction attempts reached.")
    return False


# Aider commits and pushes with its /git command, only the files of the module.
# The Co-authored-by line names Aider as co-author, as in Aider's own commits.

def aider_push(task, files, branch):
    title = re.sub(r"[^\w\s.,:;()/=+'#@\[\]-]", "", task.splitlines()[0])
    coauthor = f"Co-authored-by: aider ({CODING_MODEL}) <aider@aider.chat>"

    GIT_COMMANDS.write_text(
        f'/git commit -m "RAG agent: {title}" -m "{coauthor}" -- {" ".join(files)}\n'
        f"/git push -u origin {branch}\n",
        encoding="utf-8"
    )

    subprocess.run([
        "aider",
        "--model", CODING_MODEL,
        "--no-analytics",
        "--no-check-update",
        "--no-show-model-warnings",
        "--map-tokens", "0",
        "--yes-always",
        "--load", str(GIT_COMMANDS),
        "--exit"
    ])

    hashes = subprocess.run(
        ["git", "rev-parse", "HEAD", "origin/" + branch],
        capture_output=True,
        text=True
    ).stdout.split()

    return len(hashes) == 2 and hashes[0] == hashes[1]


# Commit and push after human approval

def publish(task, files, branch):
    run(["git", "add", "--intent-to-add", *files])
    run(["git", "diff", "--", *files])

    code, changes = run(["git", "status", "--porcelain", "--", *files])

    if code != 0 or not changes.strip():
        print("No changes to publish.")
        return

    answer = input(f"\nCommit and push to {branch}? (y/n): ")

    if answer.lower() != "y":
        print("Changes remain local.")
        return

    if not aider_push(task, files, branch):
        print("Git operation failed.")
        return

    print("Aider pushed the code. Open a Pull Request to main.")


# Main agent workflow

def main():
    if "--index" in sys.argv:
        build_knowledge()
        return

    if "--search" in sys.argv:
        retrieve(" ".join(sys.argv[2:]))
        print(CONTEXT.read_text(encoding="utf-8"))
        return

    if len(sys.argv) != 2 or sys.argv[1] not in MODULES:
        print("Usage: python agent.py", "|".join(MODULES))
        return

    module = sys.argv[1]
    files, test_file = MODULES[module]
    prompt_file = Path("prompts") / (module + ".md")

    _, branch = run(["git", "branch", "--show-current"])
    branch = branch.strip()

    if branch in ("", "main"):
        print("Switch to your own branch first: git switch -c feature/name")
        return

    code, status = run(["git", "status", "--porcelain"])

    if code != 0 or status.strip():
        print("Start with a clean Git working tree.")
        return

    if not Path(test_file).exists():
        print("Write and commit the tests first:", test_file)
        return

    if not DATABASE.exists():
        build_knowledge()

    print("\nPress Enter to use", prompt_file, "or type another task.")
    task = input("Task: ").strip() or prompt_file.read_text(encoding="utf-8").strip()

    print("\nRetrieving documentation...")
    retrieve(task)

    if develop(task, files, test_file):
        publish(task, files, branch)
    else:
        print("Changes were not pushed to GitHub.")
        print("Improve the prompt or fix the code. To undo: git restore . and delete new files.")


if __name__ == "__main__":
    main()

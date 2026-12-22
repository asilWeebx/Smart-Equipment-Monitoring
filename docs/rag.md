# RAG knowledge base

`agent.py` gives the coding model short pieces of documentation that match
each task, so the generated code follows the real APIs instead of guesses.

## Sources

The list is `DOCUMENTATION` in `agent.py`. Chunks are counted after the last rebuild.

| Topic | Sources | Chunks |
| --- | --- | --- |
| MQTT with Paho | Paho client reference, migration to version 2 | 54 + 8 |
| MQTT over TLS | Mosquitto TLS manual, `tls_set` in the Paho client reference | 2 |
| Flask and JSON APIs | Flask quickstart, JavaScript `fetch` pattern | 30 + 9 |
| JSON and the data dictionary | Python `json`, errors and exceptions, `docs/data_dictionary.md` | 25 + 22 + 2 |
| Threads and thread safety | Python `threading`, `queue` | 41 + 10 |
| MySQL | Connector/Python connect, insert, select; `INSERT ... ON DUPLICATE KEY` | 6 + 4 + 4 + 11 |
| Matplotlib | Quick start, Matplotlib in a web server | 21 + 2 |
| Pytest | Flask testing, pytest assert, fixtures, monkeypatch, `unittest.mock` | 10 + 20 + 56 + 16 + 92 |

In total, 445 chunks from 21 sources.

## How it works

1. `python agent.py --index` reads every source. Web pages lose their scripts,
   menus, headers and footers, local files are read as they are.
2. The text is cut into chunks of 1200 characters. Neighbouring chunks share
   200 characters, so a sentence on a border is not lost.
3. Ollama turns every chunk into a vector with the `nomic-embed-text` model.
4. The chunks and vectors are saved in `knowledge.json`. The file is large and
   is rebuilt on each computer, so it is not in Git.
5. For a task, the agent turns the task text into a vector too and compares it
   with every chunk by cosine similarity.
6. The three closest chunks and the project rules (`DEVELOPMENT_PROMPT`) are
   written to `rag_context.md`. Aider reads that file together with
   `reading.py`, `config.py`, the data dictionary and the tests of the module.

## Rebuild

Rebuild after a change of `DOCUMENTATION` or `docs/data_dictionary.md`:

```bash
python agent.py --index
```

## Retrieval check

`--search` shows which chunks a task would get:

```bash
python agent.py --search "connect to the MQTT broker with TLS and a CA certificate"
```

Results after the last rebuild:

| Question | Retrieved sources | Similarity |
| --- | --- | --- |
| connect to the MQTT broker with TLS and a CA certificate | Paho client (`tls_set`), Paho client, Mosquitto TLS | 0.741, 0.740, 0.739 |
| protect shared data between threads with a lock | Python `threading` three times | 0.726, 0.706, 0.694 |
| ignore a duplicate row in MySQL | MySQL `INSERT ... ON DUPLICATE KEY` three times | 0.779, 0.775, 0.754 |

Every question finds the documentation of the right library.

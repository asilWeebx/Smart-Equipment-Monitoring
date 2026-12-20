Create reading.py with the data format shared by all modules.

Write two classes with @dataclass(frozen=True). They only hold data, without methods.

Reading is one validated MQTT message from one machine. Its fields, in this order:
topic (str), device_id (str), timestamp (datetime), run_id (str), sequence (int),
synthetic (bool), telemetry (dict).

Event is one abnormal condition found in a reading. Its fields, in this order:
device_id (str), timestamp (datetime), kind (str), value (float), threshold (float).

Add a one-line docstring to each class.

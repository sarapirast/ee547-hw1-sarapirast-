# Distributed Systems Primitives

Three implementations exploring core distributed systems concepts: coordination, fault-tolerant networking, and durable logging under unreliable conditions.

## Problems

### 1. Distributed Merge
Two workers each hold a portion of an unsorted integer list and must produce a single sorted output using only file-based message passing — no shared memory. Implements a custom messaging protocol with coordinated range-based merging to balance work across both workers.

### 2. Robust HTTP Client
An HTTP client with retry logic, exponential backoff, and callback-based response handling. Correctly distinguishes retryable failures (5xx, timeouts, connection errors) from non-retryable ones (4xx). Produces structured JSON logs of all requests and outcomes.

### 3. Durable Event Log
An event logger that handles out-of-order delivery, duplicate packets, checksum corruption, and process termination. Implements a buffered write strategy that balances coverage (writing before crash) against ordering (reordering before writing).

## Stack

`Python` `Distributed Systems` `HTTP` `File I/O` `State Machines`

## Structure
```
├── problem1/          # Distributed merge via message passing
├── problem2/          # Robust HTTP client with exponential backoff
├── problem3/          # Durable event logger with gap detection
└── .gitignore
```
## Running

Each problem is self-contained. Navigate to the relevant directory and run:

```bash
# Problem 1
python merge_worker.py

# Problem 2
python http_client.py

# Problem 3
python event_logger.py
```

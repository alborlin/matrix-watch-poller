# Matrix Watch Poller

Background polling script for Matrix room monitoring via a [matrix-nio REST bridge](http://localhost:8090). Used by [Ace I](https://github.com/alborlin) agent for real-time group chat responses.

## How It Works

This script is designed to be launched as a **background process** by Claude Code (or any AI agent). It polls Matrix rooms every N seconds and **exits only when new messages are found**, printing them to stdout.

### The Cycle

```
1. Agent saves baseline event IDs to /tmp/matrix_watch_baseline.json
2. Agent launches: python3 matrix_poll.py (in background, timeout=600000)
3. Script polls every 8 seconds silently
4. New messages found → prints to stdout → EXITS
5. Agent reads output, responds as Ace I, adds sent event_id to baseline
6. Agent restarts the script → back to step 2
```

### Why This Pattern?

- **Non-blocking**: Agent's context window stays free while waiting
- **Efficient**: Only outputs new messages, not all 30 per room
- **Reliable**: Baseline file persists across script restarts
- **Simple**: One script, one file, one loop

## Usage

```bash
# Default (all Ace Squad rooms, 8s interval)
python3 matrix_poll.py

# Custom interval
python3 matrix_poll.py --interval 15

# Custom baseline file
python3 matrix_poll.py --baseline /path/to/baseline.json

# Custom rooms (JSON file)
python3 matrix_poll.py --rooms rooms.json
```

### Rooms JSON Format

```json
[
  {"name": "Ace Red", "room_id": "!SJODLXFVQyVDknOuip:acesquad.games"},
  {"name": "Ace White", "room_id": "!McwAvSDeeifXxOVpnK:acesquad.games"}
]
```

## Output Format

When new messages are found:

```
NEW in Ace White: 1 message(s)
  [someone] hey whats up
NEW in Ace Silver: 2 message(s)
  [acesilver] check this out [IMAGE mxc=mxc://acesquad.games/abc123]
  [acesilver] pretty cool right
```

When errors occur (script continues polling):

```
Ace Red: ERROR HTTP Error 500: Internal Server Error
```

## Baseline Management

The baseline file (`/tmp/matrix_watch_baseline.json`) is a JSON array of Matrix event ID strings. The script:

- Loads it on startup
- Tracks all seen event IDs in memory during polling
- Saves the updated set when exiting (new messages found)

**Important**: After sending a response, the agent must add the sent message's event_id to the baseline before restarting the poller:

```python
python3 -c "
import json
f = '/tmp/matrix_watch_baseline.json'
with open(f) as fh:
    b = json.load(fh)
b.append('\$EVENT_ID_HERE')
with open(f, 'w') as fh:
    json.dump(b, fh)
"
```

## Anti-Patterns (Don't Do These)

| Wrong | Right |
|-------|-------|
| `sleep 8 && python3 matrix_poll.py` | `python3 matrix_poll.py` (sleep is internal) |
| Run inline without `run_in_background` | Always background it |
| Block with `TaskOutput` between polls | Wait for task-notification |
| Dump all messages as raw JSON | Script only outputs new messages |
| Manually chain single-shot polls | Script loops internally |

## Dependencies

- Python 3.6+
- `urllib.request` (stdlib)
- A running [matrix-nio REST bridge](http://localhost:8090) with API key auth

## License

MIT

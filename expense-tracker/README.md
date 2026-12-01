# Expense Tracker App

## Local Run

Run from the repository root:

```powershell
$env:PYTHONPATH='expense-tracker\src'; python -m expense_tracker.main
```

### Defaults
- Host: `127.0.0.1`
- Port: `8000`

### Overrides
- Environment variables:
  - `EXPENSE_TRACKER_HOST`
  - `EXPENSE_TRACKER_PORT`
- Command-line arguments (override env values):
  - `--host <value>`
  - `--port <value>`

Example:

```powershell
$env:PYTHONPATH='expense-tracker\src'; $env:EXPENSE_TRACKER_HOST='0.0.0.0'; $env:EXPENSE_TRACKER_PORT='8014'; python -m expense_tracker.main --port 8015
```

### Startup troubleshooting
- **Error:** `Invalid startup configuration: host cannot be empty...`  
  **Action:** Set a non-empty host with `--host` or `EXPENSE_TRACKER_HOST`.
- **Error:** `Invalid startup configuration: port must be an integer between 1 and 65535...`  
  **Action:** Set a numeric port in range `1-65535` via `--port` or `EXPENSE_TRACKER_PORT`.
- **Error:** `Failed to start Expense Tracker local app: could not bind to ...`  
  **Action:** Use a different free port, or stop the process currently using that host/port.

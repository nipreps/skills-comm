---
name: job-monitor
description: >
  Monitor SLURM/PBS/LSF jobs and local pod processes, tail logs live, detect
  fatal errors, stop only associated running work when safe, and report status.
  Invoke when the user asks to "check my jobs",
  "monitor", "what's running", "did it finish", "job status", "check logs",
  "is it done", "check this pod process", or after any scheduler submission or
  local long-running command. Also invoke proactively after a submission or
  process launch to watch its logs for errors.
---

# Job Monitor

Track compute work from launch through completion with a focus on fast failure
detection. Select the workflow from the available runtime: scheduler job when
the submission system provides one, or a specific local process/session in a
pod without a scheduler. Never require scheduler commands in local mode.

## Workflow

### 1. Identify the runtime and target

Use the submission record or active task context to identify the exact job or
process. Check scheduler commands only for work submitted to a scheduler. In a
pod, use the active process/session ID, a recorded PID, and the exact log path.
Do not search unrelated host processes or historic logs. For scheduler work,
record the scheduler type and job ID. For pod work, record process/session ID,
command, start time, and log path. If no active process ID or retained log
exists, report that monitoring evidence is unavailable; do not guess which
process belongs to the task.

For a local PID, check `kill -0 "$PID"` and inspect only that process with
`ps -p "$PID" -o pid,stat,etime,args`; read only its recorded log with `tail`.
For an active command session, poll that session directly rather than looking
for a guessed PID.

### 2. Immediate launch check

After scheduler submission, check its queue using the matching scheduler
(`squeue`, `qstat`, or `bjobs`). For Slurm:

```bash
squeue -u $USER --format="%i %j %T %M %l" 2>/dev/null
```

Wait briefly for scheduler logs to appear, then tail `.err` and `.out`. In pod
mode, inspect the associated session/process and tail its recorded log. If the
process is running without an application log, report that state instead of
waiting for a scheduler log file.

```bash
# Wait for log files to appear
for i in $(seq 1 6); do
    if [ -f "logs/<jobname>_$JOBID.err" ]; then break; fi
    sleep 2
done
```

### 3. Live error scan (primary workflow)

**While the job is RUNNING**, repeatedly scan the error log for Python
tracebacks shell/fatal errors. The moment one appears:

```bash
# Check .err log for tracebacks or fatal errors
grep -c "Traceback\|Error:\|error:\|FATAL\|ModuleNotFoundError\|ImportError\|AttributeError\|NameError\|SyntaxError\|FileNotFoundError" logs/<jobname>_$JOBID.err 2>/dev/null
```

Treat a traceback, missing required executable, nonzero process exit, or
explicit fatal marker as a failure. Verify context before acting: the word
`Error` in ordinary progress text alone is not enough to stop work.

If the failure is occurring in a running scheduler job, cancel that exact job
with its scheduler command. In pod mode, stop only the exact task-owned process
or session when it is still running and cancellation is supported. Never use a
broad `pkill` or terminate an unverified PID. Then read the traceback, report
the exact error and line, and show recent stdout for context. If the process
already exited, preserve its logs and report its exit status without attempting
to cancel it. Do not wait for a scheduler to mark a clearly failed job when the
log already proves failure.

### 4. When to poll vs when to tail

- **First 30 seconds after submission**: Poll every 3 seconds — most fatal
  errors (imports, syntax, path issues) happen immediately
- **After 30 seconds with no error**: Switch to checking every 10 seconds while
  showing progress from `.out`
- **Once processing visible output appears**: Poll every 15 seconds, show the
  last processed subject/file count

### 5. Health marks

Look for positive signals in stdout while running:
```
"Processing sub-"  → extraction started
"OK"               → subject completed successfully  
"FAIL"             → subject failed but pipeline continued
"DONE"             → all subjects finished
```

Count successes/failures mid-stream:
```bash
grep -c "OK " logs/*.out   # how many succeeded
grep -c "FAIL " logs/*.out  # how many failed (pipeline tolerated)
```

### 6. Determine work state

| State | Meaning | Action |
|-------|---------|--------|
| PENDING/PD | Waiting for resources | Report queue position, retry in 10s |
| RUNNING/R + no stderr errors | Healthy | Show progress counts from stdout |
| RUNNING/R + traceback in stderr | Fatal error | Cancel immediately, report error |
| COMPLETED/CD | Finished | Validate outputs exist |
| FAILED/F/TIMEOUT | Scheduler-detected failure | Read logs, diagnose |

For local pod work, report `RUNNING` only while the exact PID/session is alive.
Report `COMPLETED` only with a recorded zero exit status and expected outputs;
otherwise report `FAILED`, `STOPPED`, or `EXIT STATUS UNKNOWN` according to
the available evidence.

### 7. Reporting format

```
Job 5 (fc_extract): CANCELLED after 12s - FATAL ERROR
  Error: AttributeError: 'NiftiLabelsMasker' object has no attribute 'clone'
  File: analysis_04_fc_extraction.py, line 275

Or for a running healthy job:
Job 6 (fc_extract): RUNNING 45s [3/10 OK, 0 FAIL] -- no errors yet
```

### 8. When to stop monitoring

Stop when one of these happens:
- The job fully completes (`DONE` marker or scheduler `COMPLETED`)
- A fatal error is detected and the exact running work is safely stopped
- A pod process exits; record its exit status if available
- The user interrupts

## Constraints

- Never assume a specific scheduler — detect and adapt
- Stop only the exact associated work on a confirmed fatal error; never kill an
  unrelated job or process
- Always show the exact error line number and message
- For running jobs, always provide a running count of good vs failed subjects
- Default to aggressive error scanning for the first minute

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    # These are the earlier matched seeds. Both calendars run through AD 565.
    foreach ($scenario in @(@{ Start = 0; Turns = 430 }, @{ Start = 1; Turns = 256 })) {
        python -B testing/run_observer.py --mode balance --start $scenario.Start --games 2 --jobs 2 --seed 71 --turns $scenario.Turns --record-interval 1 --checkpoint-interval 0 --naval-trace
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
} finally {
    Pop-Location
}

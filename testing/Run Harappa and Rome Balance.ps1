$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    # Seeds 71–72 match the infrastructure runs. Seeds 73–74 extend the sample.
    foreach ($scenario in @(@{ Start = 0; Turns = 397 }, @{ Start = 1; Turns = 224 })) {
        python -B testing/run_observer.py --mode balance --start $scenario.Start --games 4 --jobs 2 --seed 71 --turns $scenario.Turns --record-interval 1 --checkpoint-interval 0 --naval-trace
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
} finally {
    Pop-Location
}

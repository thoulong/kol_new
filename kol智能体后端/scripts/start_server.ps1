param(
    [int]$Port = 8000,
    [int]$Workers = 4,
    [int]$MaxConcurrentWorkflows = 100,
    [double]$QueueTimeoutSeconds = 10,
    [int]$LimitConcurrency = 1000,
    [int]$Backlog = 2048
)

$env:KOL_MAX_CONCURRENT_WORKFLOWS = "$MaxConcurrentWorkflows"
$env:KOL_QUEUE_TIMEOUT_SECONDS = "$QueueTimeoutSeconds"

D:\anaconda\envs\langchain-dev\python.exe -m uvicorn app.main:app `
    --host 0.0.0.0 `
    --port $Port `
    --workers $Workers `
    --limit-concurrency $LimitConcurrency `
    --backlog $Backlog `
    --timeout-keep-alive 30

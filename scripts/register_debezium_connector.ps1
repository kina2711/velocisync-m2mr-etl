[CmdletBinding()]
param(
    [string]$EnvironmentFile = ".env",
    [string]$ConnectUrl = "http://localhost:8083",
    [string]$ConnectorName = "velocisync-canonical-events"
)

function Get-EnvironmentValues([string]$Path) {
    if (!(Test-Path $Path)) { throw "Environment file not found: $Path" }
    $values = @{}
    foreach ($line in Get-Content $Path) {
        $trimmed = $line.Trim()
        if (!$trimmed -or $trimmed.StartsWith("#")) { continue }
        $parts = $trimmed -split "=", 2
        if ($parts.Count -ne 2) { throw "Invalid environment line: $line" }
        $values[$parts[0].Trim()] = $parts[1].Trim()
    }
    return $values
}

$envValues = Get-EnvironmentValues $EnvironmentFile
foreach ($required in @("MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD")) {
    if (!$envValues.ContainsKey($required) -or !$envValues[$required]) { throw "Missing $required in $EnvironmentFile" }
}

$plugins = Invoke-RestMethod -Uri "$ConnectUrl/connector-plugins" -Method Get
if (!($plugins.class -contains "io.debezium.connector.mysql.MySqlConnector")) {
    throw "Debezium MySQL connector plugin is not available at $ConnectUrl"
}

$config = [ordered]@{
    "connector.class" = "io.debezium.connector.mysql.MySqlConnector"
    "database.hostname" = "mysql"
    "database.port" = "3306"
    "database.user" = $envValues["MYSQL_USER"]
    "database.password" = $envValues["MYSQL_PASSWORD"]
    "database.server.id" = "5401"
    "topic.prefix" = "velocisync"
    "database.include.list" = $envValues["MYSQL_DATABASE"]
    "table.include.list" = "$($envValues['MYSQL_DATABASE']).canonical_activity_event"
    "include.schema.changes" = "false"
    "schema.history.internal.kafka.bootstrap.servers" = "kafka:9092"
    "schema.history.internal.kafka.topic" = "schemahistory.velocisync"
    "snapshot.mode" = "initial"
}

$body = $config | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri "$ConnectUrl/connectors/$ConnectorName/config" -Method Put -ContentType "application/json" -Body $body | Out-Null
for ($attempt = 1; $attempt -le 12; $attempt++) {
    try {
        $status = Invoke-RestMethod -Uri "$ConnectUrl/connectors/$ConnectorName/status" -Method Get
        if ($status.connector.state -eq "RUNNING" -and $status.tasks.state -contains "RUNNING") {
            $status | ConvertTo-Json -Depth 8
            exit 0
        }
    } catch {
        # Connect has accepted the configuration but may not have created the task yet.
    }
    Start-Sleep -Seconds 2
}
throw "Connector $ConnectorName did not reach RUNNING within 24 seconds. Inspect: $ConnectUrl/connectors/$ConnectorName/status"

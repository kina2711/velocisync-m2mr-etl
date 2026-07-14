[CmdletBinding()]
param([string]$EnvironmentFile = ".env")

if (!(Test-Path $EnvironmentFile)) { throw "Environment file not found: $EnvironmentFile" }
$values = @{}
foreach ($line in Get-Content $EnvironmentFile) {
    if ($line -match '^([^#=]+)=(.*)$') { $values[$matches[1].Trim()] = $matches[2].Trim() }
}
if (!$values["MYSQL_USER"]) { throw "MYSQL_USER is missing in $EnvironmentFile" }

# Local demo: reuse MYSQL_USER. Production must use a dedicated replication user.
$mysqlUser = $values["MYSQL_USER"].Replace("'", "''")
$grant = "GRANT SELECT, RELOAD, SHOW DATABASES, REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO '$mysqlUser'@'%'; FLUSH PRIVILEGES;"
$grant | docker compose -f docker/docker-compose.yml --env-file $EnvironmentFile exec -T mysql sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD"'

param([switch]$Diagnostics,[switch]$Accounts,[switch]$Medical,[switch]$Groq,[switch]$Google,[switch]$Check,
      [switch]$Full,[switch]$GuestOnly,[switch]$SaveProfile,[switch]$ForgetProfile,[switch]$Smoke,
      [switch]$RepairUri,[switch]$HostedTests,[switch]$InspectCleanup,[switch]$VerifySyntheticGroq)
$ErrorActionPreference = 'Stop'
if ($VerifySyntheticGroq -and (!$Groq -or $PSBoundParameters.Count -ne 2)) {
    throw 'Use only -Groq -VerifySyntheticGroq after confirming free tier and consent for fixed synthetic prompts.'
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$vault = Join-Path $PSScriptRoot 'instance\runtime.dpapi'
$keys = 'SUPABASE_URL','SUPABASE_PUBLISHABLE_KEY','DATABASE_URL','PGSSLROOTCERT','GROQ_API_KEY'
# Explicit guest mode always wins. A normal launch reuses an existing account profile.
if (($PSBoundParameters.Count -eq 0 -or $Diagnostics) -and (Test-Path -LiteralPath $vault)) {
    $Accounts=$Google=$true
}
if ($ForgetProfile) {
    if (Test-Path -LiteralPath $vault) { Remove-Item -LiteralPath $vault }
    Write-Output 'Saved runtime profile removed. Close this shell to clear environment variables.'
    return
}
if ($env:MIGRATION_DATABASE_URL) { throw 'Use a separate runtime shell without migration credentials.' }
if (!(Test-Path $python)) { throw 'Project virtual environment missing. Install requirements.txt first.' }
& $python -B -c 'import flask, sqlalchemy, psycopg, alembic' 2>$null
if ($LASTEXITCODE) { throw 'Missing dependencies. Run .\.venv\Scripts\python.exe -m pip install -r requirements.txt' }
if ($GuestOnly -and ($Accounts -or $Medical -or $Google -or $Full -or $Groq -or $SaveProfile -or $Check)) {
    throw 'Use -GuestOnly separately.'
}
if ($Full) { $Accounts=$Google=$Medical=$Groq=$true }
if ($SaveProfile -and $env:OS -ne 'Windows_NT') { throw 'Saving requires Windows DPAPI.' }
if ($InspectCleanup) { $HostedTests=$true }
if ($RepairUri -or $HostedTests) { $Accounts=$true }
if ($GuestOnly -and $Accounts) { throw 'Guest mode cannot run account checks.' }
if (!$GuestOnly -and ($Accounts -or $Google -or $Groq -or $Check -or $SaveProfile) -and (Test-Path -LiteralPath $vault)) {
    try {
        $secure = ConvertTo-SecureString -String ([IO.File]::ReadAllText($vault))
        $saved = [Net.NetworkCredential]::new('', $secure).Password | ConvertFrom-Json
        foreach ($key in $keys) {
            if (($key -eq 'GROQ_API_KEY') -and !$Groq) { continue }
            if (($key -ne 'GROQ_API_KEY') -and !($Accounts -or $Google -or $Check -or $SaveProfile)) { continue }
            if ($saved.$key -and ![Environment]::GetEnvironmentVariable($key)) {
                [Environment]::SetEnvironmentVariable($key,$saved.$key,'Process')
            }
        }
    } catch { throw 'Cannot open the encrypted profile. Use the original Windows account or remove it with -ForgetProfile.' }
}
function Read-MedInsightSecret([string]$Prompt) {
    return [Net.NetworkCredential]::new('', (Read-Host $Prompt -AsSecureString)).Password
}
if ($GuestOnly) {
    $env:MEDINSIGHT_AUTH_ENABLED=$env:MEDINSIGHT_DATABASE_ENABLED=$env:MEDINSIGHT_GOOGLE_ENABLED='0'
    $env:MEDINSIGHT_AI='off'
    $env:MEDINSIGHT_MEDLINE=$env:MEDINSIGHT_DRUGS='0'
}
if ($Google) { $env:MEDINSIGHT_GOOGLE_ENABLED = '1' }
if ($Accounts -or $Google -or $Check -or $SaveProfile) {
    if (!$env:SUPABASE_URL) { $env:SUPABASE_URL = Read-Host 'Supabase HTTPS project URL' }
    if (!$env:SUPABASE_PUBLISHABLE_KEY) { $env:SUPABASE_PUBLISHABLE_KEY = Read-MedInsightSecret 'Publishable key' }
    $env:SUPABASE_URL = $env:SUPABASE_URL.Trim().TrimEnd('/')
    if ($env:SUPABASE_URL -cnotmatch '^https://([a-z0-9]+)\.supabase\.co$') { throw 'Invalid HTTPS project URL.' }
    $projectRef = $Matches[1]
    if (!$env:DATABASE_URL -or $RepairUri) {
        $entry = Read-MedInsightSecret 'Restricted runtime URI or press Enter to build from pooler host and password'
        if ($entry) { $env:DATABASE_URL = $entry.Trim() }
        else {
            $poolHost = (Read-Host 'Session pooler hostname only').Trim()
            if ($poolHost -cnotmatch '^[a-z0-9-]+\.pooler\.supabase\.com$') { throw 'Invalid session pooler hostname.' }
            $encoded = [Uri]::EscapeDataString((Read-MedInsightSecret 'Restricted runtime password (unencoded)'))
            $env:DATABASE_URL = "postgresql://medinsight_runtime.$projectRef`:$encoded@$poolHost`:5432/postgres"
        }
    }
    & $python -B "$PSScriptRoot\verify_access.py" --uri-only
    if ($LASTEXITCODE) { throw 'Run with -RepairUri -SaveProfile to replace the URI.' }
    # A saved path may point to a CA that the operator has moved into instance.
    $localCA = Join-Path $PSScriptRoot 'instance\prod-ca-2021.crt'
    if ((!$env:PGSSLROOTCERT -or !(Test-Path -LiteralPath $env:PGSSLROOTCERT -PathType Leaf)) -and
        (Test-Path -LiteralPath $localCA -PathType Leaf)) {
        $pemText = [IO.File]::ReadAllText($localCA).Trim()
        if ($pemText -cnotmatch '\A-----BEGIN CERTIFICATE-----\s+([a-zA-Z0-9+/=\s]+)-----END CERTIFICATE-----\z') {
            throw 'Invalid local CA format.'
        }
        $der = [Convert]::FromBase64String($Matches[1])
        $hash = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($der)).Replace('-', '')
        if ($hash -ne '807025AD50D4ED219D2C9C7D299C004F824EB00CF7F65AFEF607D07B72E6CAFA') {
            throw 'Local CA fingerprint mismatch.'
        }
        $env:PGSSLROOTCERT = $localCA
    }
    if (!$env:PGSSLROOTCERT -or !(Test-Path -LiteralPath $env:PGSSLROOTCERT -PathType Leaf)) {
        $candidates = @(Get-ChildItem -LiteralPath "$PSScriptRoot\instance","$HOME\Downloads","$env:APPDATA\postgresql" -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '^prod-ca-\d{4}(-\d{2})?\.crt$|^root\.crt$' })
        $env:PGSSLROOTCERT = $null
        if ($candidates.Count -eq 1) {
            $candidate = $candidates[0]
            Write-Output "Detected CA file $($candidate.Name) in $($candidate.Directory.Name)"
            if ((Read-Host 'Type TRUST only if this is your downloaded Supabase CA') -ceq 'TRUST') {
                $env:PGSSLROOTCERT = $candidate.FullName
            }
        }
        if (!$env:PGSSLROOTCERT) { $env:PGSSLROOTCERT = Read-Host 'Trusted CA path' }
    }
    $env:PGSSLROOTCERT = (Resolve-Path -LiteralPath $env:PGSSLROOTCERT).Path
    $env:PGSSLMODE = 'verify-full'
    $env:MEDINSIGHT_DATABASE_ENABLED = '1'
    $env:MEDINSIGHT_AUTH_ENABLED = '1'
}
if ($Diagnostics) {
    & $python -B "$PSScriptRoot\service_check.py"
    exit $LASTEXITCODE
}
if ($Medical) { $env:MEDINSIGHT_MEDLINE=$env:MEDINSIGHT_DRUGS='1' }
if ($Groq -and !$Check) {
    if (!$env:GROQ_API_KEY) { $env:GROQ_API_KEY = Read-MedInsightSecret 'Free Groq key' }
    $env:MEDINSIGHT_AI = 'groq'
    $env:MEDINSIGHT_GROQ_FREE = '1'
}
if ($VerifySyntheticGroq) {
    $env:MEDINSIGHT_AI_CALLS='3'
    $env:MEDINSIGHT_AUTH_ENABLED=$env:MEDINSIGHT_DATABASE_ENABLED='0'
    $env:MEDINSIGHT_MEDLINE=$env:MEDINSIGHT_DRUGS='0'
    & $python -B "$PSScriptRoot\docs\phase5y\provider.py" --consent-synthetic-groq
    exit $LASTEXITCODE
}
if ($Check -or $SaveProfile -or $Full -or $HostedTests) {
    & $python -B "$PSScriptRoot\verify_access.py"
    if ($LASTEXITCODE -ne 0) { throw 'Setup check failed. Use -GuestOnly for offline access.' }
    if ($SaveProfile) {
        if ((Read-Host 'Type SAVE to encrypt or replace this runtime profile for your Windows user') -cne 'SAVE') { return }
        $values = @{}
        foreach ($key in $keys) {
            if ($key -ne 'GROQ_API_KEY' -or $Groq) { $values[$key]=[Environment]::GetEnvironmentVariable($key) }
        }
        if (!$Groq -and $saved.GROQ_API_KEY) { $values['GROQ_API_KEY']=$saved.GROQ_API_KEY }
        $blob = ConvertTo-SecureString ($values | ConvertTo-Json -Compress) -AsPlainText -Force | ConvertFrom-SecureString
        [void][IO.Directory]::CreateDirectory((Split-Path $vault))
        [IO.File]::WriteAllText($vault,$blob)
        Write-Output 'Encrypted runtime profile saved.'
        return
    }
    if ($Check) { return }
    if ($HostedTests) {
        if (!$InspectCleanup -and (Read-Host 'Type TEST to create and remove temporary chats for two approved synthetic accounts') -cne 'TEST') { return }
        Push-Location $PSScriptRoot
        try {
            $env:MEDINSIGHT_CLEANUP_CHECK = if ($InspectCleanup) { '1' } else { '0' }
            $env:MEDINSIGHT_TEST_ACCOUNTS='approved'
            & $python -B -m tests.hosted_accounts
        } finally { $env:MEDINSIGHT_TEST_ACCOUNTS=$null; $env:MEDINSIGHT_CLEANUP_CHECK=$null; Pop-Location }
        return
    }
}
if ($Smoke) {
    Push-Location $PSScriptRoot
    try { & $python -B -c 'from app import app; assert app.test_client().get(chr(47)).status_code == 200; print(200)' }
    finally { Pop-Location }
    return
}
try {
    $probe=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,5000)
    $probe.Start()
} catch { throw 'Port 5000 unavailable. Stop your earlier Flask server and retry.' }
finally { if ($probe) { $probe.Stop() } }
& $python -B "$PSScriptRoot\app.py"

# Generate a local Pilot Root CA, Nginx mTLS Server certificate, and Company Assessment Agent client certificate.
# Prints the 64-char lowercase SHA-256 fingerprint required by POST /api/v1/assurance/assessments/{id}/agents.
param(
  [string]$OutDir = "$PSScriptRoot\certs",
  [string]$AgentCn = "vsuraksha-pilot-agent-01"
)

$ErrorActionPreference = "Stop"
if (-not (Get-Command openssl -ErrorAction SilentlyContinue)) {
  Write-Error "openssl CLI is required on PATH to generate mTLS certificates."
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# 1. Root CA
if (-not (Test-Path "$OutDir\ca.key")) {
  & openssl genrsa -out "$OutDir\ca.key" 4096
  & openssl req -x509 -new -nodes -key "$OutDir\ca.key" -sha256 -days 1825 `
    -subj "/CN=V-SURAKSHA-Pilot-CA/O=V-SURAKSHA" -out "$OutDir\ca.crt"
}

# 2. mTLS Reverse Proxy Server Cert
& openssl genrsa -out "$OutDir\server.key" 2048
& openssl req -new -key "$OutDir\server.key" -subj "/CN=localhost/O=V-SURAKSHA" -out "$OutDir\server.csr"
@"
subjectAltName=DNS:localhost,DNS:nginx-mtls,IP:127.0.0.1
extendedKeyUsage=serverAuth
"@ | Set-Content "$OutDir\server.ext"
& openssl x509 -req -in "$OutDir\server.csr" -CA "$OutDir\ca.crt" -CAkey "$OutDir\ca.key" -CAcreateserial `
  -out "$OutDir\server.crt" -days 365 -sha256 -extfile "$OutDir\server.ext"

# 3. Assessment Agent Client Cert
& openssl genrsa -out "$OutDir\agent.key" 2048
& openssl req -new -key "$OutDir\agent.key" -subj "/CN=$AgentCn/O=PilotBank" -out "$OutDir\agent.csr"
@"
extendedKeyUsage=clientAuth
"@ | Set-Content "$OutDir\agent.ext"
& openssl x509 -req -in "$OutDir\agent.csr" -CA "$OutDir\ca.crt" -CAkey "$OutDir\ca.key" -CAcreateserial `
  -out "$OutDir\agent.crt" -days 365 -sha256 -extfile "$OutDir\agent.ext"

$fpRaw = & openssl x509 -noout -fingerprint -sha256 -in "$OutDir\agent.crt"
$fpHex = ($fpRaw -replace '^.*=', '' -replace ':', '').ToLower()

Write-Host "Certificates generated in: $OutDir"
Write-Host "Agent CN:                  $AgentCn"
Write-Host "Agent SHA-256 Fingerprint: $fpHex"

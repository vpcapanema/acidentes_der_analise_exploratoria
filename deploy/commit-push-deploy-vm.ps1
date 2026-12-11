# Publica alteracoes locais no GitHub e atualiza a producao na VM a partir do GitHub.
#
# Fluxo: commit local -> push para o GitHub -> a VM busca o commit no GitHub e publica.
# A VM nunca recebe arquivos da maquina local: ela so le o que esta no GitHub.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File deploy/commit-push-deploy-vm.ps1
#   powershell -ExecutionPolicy Bypass -File deploy/commit-push-deploy-vm.ps1 -CommitMessage "Minha mensagem"
#   powershell -ExecutionPolicy Bypass -File deploy/commit-push-deploy-vm.ps1 -SkipCommit
#
# Chave SSH: informe -KeyPath ou a variavel de ambiente PLI_VM_PPK; sem isso o script
# procura a chave .ppk nos locais conhecidos do ecossistema.

param(
    [string]$CommitMessage = '',
    [switch]$SkipCommit,
    [switch]$SkipOpenBrowser,
    [string]$KeyPath = $env:PLI_VM_PPK,
    [string]$VmHost = '56.125.163.194',
    [string]$VmUser = 'ubuntu'
)

# ---- Configuracao desta aplicacao ----------------------------------------------
$AppName = 'Acidentes DER'
$Branch = 'main'
$Mode = 'static'
$Slug = 'acidentes-der'
$PublicUrl = 'https://56.125.163.194/sigma-apps/acidentes-der'
$HubDir = '/home/ubuntu/local-github-vm'   # checkout do PLI Hub na VM
$CheckUrls = @(
    'https://56.125.163.194/sigma-apps/acidentes-der',
    'https://56.125.163.194/sigma-apps/acidentes-der/identidade-visual/svg/acidentes-der-icone-app-invertido.svg',
    'https://56.125.163.194/sigma-apps/acidentes-der/referencias/pli_overrides.css'
)
# ---------------------------------------------------------------------------------

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Write-Stage([int]$Number, [int]$Total, [string]$Title) {
    Write-Host ''
    Write-Host ("  [{0}/{1}] {2}" -f $Number, $Total, $Title) -ForegroundColor Cyan
}
function Write-Ok([string]$Message) { Write-Host ("    OK  {0}" -f $Message) -ForegroundColor Green }
function Write-Info([string]$Message) { Write-Host ("    ..  {0}" -f $Message) -ForegroundColor DarkGray }

function Invoke-Git {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $out = & git -c safe.directory=* @args 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code -ne 0) { throw ("git {0} falhou: {1}" -f ($args -join ' '), ($out -join ' ')) }
    return $out
}

function Find-Plink {
    $cmd = Get-Command plink.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($p in @("$env:ProgramFiles\PuTTY\plink.exe", "${env:ProgramFiles(x86)}\PuTTY\plink.exe")) {
        if ($p -and (Test-Path $p)) { return $p }
    }
    throw 'plink.exe (PuTTY) nao encontrado. Instale o PuTTY.'
}

function Find-Key {
    $candidates = @($KeyPath,
        'R:\sigma_pli\chave_ppk\SRV-SISTEMA-30001480.ppk',
        'R:\pli_hazardtrack\SRV-SISTEMA-30001480.ppk',
        'D:\REPOSITORIOS\sigma_pli\chave_ppk\SRV-SISTEMA-30001480.ppk')
    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) { return $c }
    }
    throw 'Chave .ppk da VM nao encontrada. Informe -KeyPath ou defina PLI_VM_PPK.'
}

function Invoke-Vm([string]$Command) {
    $plink = Find-Plink
    $key = Find-Key
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $lines = @()
    & $plink -batch -i $key "$VmUser@$VmHost" $Command 2>&1 | ForEach-Object {
        $line = "$_"
        Write-Host ("         {0}" -f $line) -ForegroundColor DarkGray
        $lines += $line
    }
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code -ne 0) { throw "Comando na VM falhou (codigo $code)." }
    return $lines
}

function Get-HttpStatus([string]$Url) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $code = & curl.exe -k -s -o NUL -L -w '%{http_code}' --max-time 30 $Url 2>$null
    $ErrorActionPreference = $prev
    return "$code"
}

$Total = 5
Write-Host ''
Write-Host ("  {0} - publicar no GitHub e atualizar a VM" -f $AppName) -ForegroundColor Cyan

# 1. Conferir branch
Write-Stage 1 $Total 'Conferindo branch e alteracoes locais'
$current = (Invoke-Git rev-parse --abbrev-ref HEAD | Select-Object -First 1).Trim()
if ($current -ne $Branch) {
    throw "A branch atual e '$current', mas a producao publica '$Branch'. Troque de branch antes."
}
$changes = @(Invoke-Git status --porcelain | Where-Object { $_ })
Write-Info ('{0} arquivo(s) alterado(s) ou novo(s).' -f $changes.Count)

# 2. Commit
Write-Stage 2 $Total 'Gravando commit'
if ($SkipCommit -or $changes.Count -eq 0) {
    Write-Info 'Nada a commitar (ou -SkipCommit informado).'
} else {
    # desktop.ini e arquivos do Windows nunca entram no commit
    Invoke-Git add -A -- . ':(exclude,glob)**/desktop.ini' ':(exclude,glob)**/Thumbs.db' | Out-Null
    $staged = @(Invoke-Git diff --cached --name-only | Where-Object { $_ })
    $secret = @($staged | Where-Object {
        $leaf = Split-Path -Leaf $_
        ($leaf -match '^\.env(\..+)?$' -and $leaf -notmatch '\.example$') -or
        $leaf -match '\.(ppk|pem|key|pfx|p12)$'
    })
    if ($secret.Count -gt 0) {
        Invoke-Git reset -q | Out-Null
        throw ("Arquivo sensivel no commit: {0}. Nada foi commitado." -f ($secret -join ', '))
    }
    if ($staged.Count -eq 0) {
        Write-Info 'Somente arquivos ignorados mudaram; nada a commitar.'
    } else {
        if (-not $CommitMessage) { $CommitMessage = ('chore: publica alteracoes de {0}' -f $AppName) }
        Invoke-Git commit -q -m $CommitMessage | Out-Null
        Write-Ok ('Commit {0}: {1}' -f (Invoke-Git rev-parse --short HEAD), $CommitMessage)
    }
}

# 3. Push
Write-Stage 3 $Total 'Enviando ao GitHub'
Invoke-Git push -q origin $Branch | Out-Null
Invoke-Git fetch -q origin $Branch | Out-Null
$sha = (Invoke-Git rev-parse HEAD | Select-Object -First 1).Trim()
$remoteSha = (Invoke-Git rev-parse "origin/$Branch" | Select-Object -First 1).Trim()
if ($sha -ne $remoteSha) { throw 'Local e GitHub diferem depois do push. Deploy cancelado.' }
Write-Ok ('GitHub em {0}.' -f $sha.Substring(0, 7))

# 4. VM busca no GitHub e publica
Write-Stage 4 $Total 'Atualizando a producao na VM a partir do GitHub'
if ($Mode -eq 'static') {
    # O PLI Hub na VM mantem o script que publica as aplicacoes estaticas em /var/www/pli-static
    $cmd = "set -e; git -C '$HubDir' pull -q --ff-only origin master; bash '$HubDir/deploy/sync-static-apps.sh' '$Slug'"
    $out = Invoke-Vm $cmd
    $published = $out | Where-Object { $_ -match "^$([regex]::Escape($Slug)) [0-9a-f]{40}$" } | Select-Object -Last 1
    if (-not $published) { throw 'A VM nao informou o commit publicado.' }
    if ($published.Split(' ')[1] -ne $sha) {
        throw ("A VM publicou {0}, mas o GitHub esta em {1}." -f $published.Split(' ')[1].Substring(0, 7), $sha.Substring(0, 7))
    }
} else {
    $cmd = $RemoteCommand.Replace('{SHA}', $sha)
    $out = Invoke-Vm $cmd
}
Write-Ok ('VM publicou o commit {0}.' -f $sha.Substring(0, 7))

# 5. Conferir enderecos publicos
Write-Stage 5 $Total 'Conferindo enderecos publicos'
$failed = 0
foreach ($url in $CheckUrls) {
    $status = Get-HttpStatus $url
    if ($status -eq '200') { Write-Ok ("200  {0}" -f $url) }
    else { Write-Host ("    !!  {0}  {1}" -f $status, $url) -ForegroundColor Yellow; $failed++ }
}
if ($failed -gt 0) { throw ("{0} endereco(s) publico(s) nao responderam 200." -f $failed) }

Write-Host ''
Write-Host ("  Pronto. {0} em producao no commit {1}." -f $AppName, $sha.Substring(0, 7)) -ForegroundColor Green
Write-Host ("  {0}" -f $PublicUrl) -ForegroundColor Green
Write-Host ''
if (-not $SkipOpenBrowser) { Start-Process $PublicUrl }
exit 0

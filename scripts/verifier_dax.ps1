# Compare les mesures DAX du rapport ouvert dans Power BI Desktop aux valeurs recalculées par pandas (docs/kpi_reference.json).
# -Actualiser : recharge d'abord les données du modèle.
param([switch]$Actualiser)
$ErrorActionPreference = 'Stop'
$racine = Split-Path $PSScriptRoot
$dll = 'C:\Program Files\Microsoft Power BI Desktop\bin\Microsoft.PowerBI.AdomdClient.dll'
if (-not (Test-Path $dll)) { $dll = (Get-AppxPackage *PowerBIDesktop*).InstallLocation + '\bin\Microsoft.PowerBI.AdomdClient.dll' }
[void][Reflection.Assembly]::LoadFrom($dll)
$cnx = $null
foreach ($p in Get-Process msmdsrv) {
    foreach ($port in (Get-NetTCPConnection -OwningProcess $p.Id -State Listen | Select-Object -Expand LocalPort -Unique)) {
        try {
            $c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=localhost:$port"
            $c.Open()
            $cmd = $c.CreateCommand(); $cmd.CommandText = "EVALUATE ROW(""n"", COUNTROWS(FILTER(INFO.TABLES(), [Name] = ""Declenchements"")))"
            $r = $cmd.ExecuteReader(); [void]$r.Read(); $ok = $r.GetValue(0) -eq 1; $r.Close()
            if ($ok) { $cnx = $c; break }
            $c.Close()
        } catch { }
    }
    if ($cnx) { break }
}
if (-not $cnx) { throw 'Rapport FraudeAML introuvable : ouvrir FraudeAML.pbip dans Power BI Desktop.' }
function Invoke-Dax($q) {
    $cmd = $cnx.CreateCommand(); $cmd.CommandText = $q; $r = $cmd.ExecuteReader(); $l = @()
    while ($r.Read()) { $l += , @(0..($r.FieldCount - 1) | ForEach-Object { $r.GetValue($_) }) }
    $r.Close(); , $l
}
if ($Actualiser) {
    $base = (Invoke-Dax 'SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS')[0][0]
    $cmd = $cnx.CreateCommand(); $cmd.CommandTimeout = 100
    $cmd.CommandText = "{""refresh"":{""type"":""full"",""objects"":[{""database"":""$base""}]}}"
    [void]$cmd.ExecuteNonQuery(); 'Données actualisées.'
}
$ref = Get-Content "$racine\docs\kpi_reference.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$script:ecarts = 0; $script:n = 0
function Test-Egal($nom, $dax, $attendu) {
    $script:n++
    if ($dax -is [DBNull] -or $null -eq $dax) { $dax = 0 }
    $ok = [math]::Abs([double]$dax - [double]$attendu) -le [math]::Max(1e-6, [math]::Abs([double]$attendu) * 1e-6)
    if (-not $ok) { $script:ecarts++; "ECART $nom : DAX=$dax pandas=$attendu" }
}
foreach ($p in $ref.mesures.PSObject.Properties) { Test-Egal $p.Name (Invoke-Dax "EVALUATE ROW(""x"", [$($p.Name)])")[0][0] $p.Value }
foreach ($g in $ref.groupes) {
    $d = @{}; foreach ($l in (Invoke-Dax "EVALUATE SUMMARIZECOLUMNS($($g.colonne), ""x"", [$($g.mesure)])")) {
        $k = $l[0]; if ($k -is [datetime]) { $k = $k.ToString('yyyy-MM-dd') }; $d["$k"] = $l[1] }
    foreach ($p in $g.valeurs.PSObject.Properties) { Test-Egal "$($g.mesure) / $($g.colonne) / $($p.Name)" $d[$p.Name] $p.Value }
}
"$($script:n) valeurs comparées, $($script:ecarts) écart(s)"
'Constat : ' + (Invoke-Dax 'EVALUATE ROW("a",[Constat])')[0][0]
$cnx.Close()
if ($script:ecarts) { exit 1 }

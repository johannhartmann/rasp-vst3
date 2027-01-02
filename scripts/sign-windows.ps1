# Run after azure/login on an isolated GitHub-hosted runner.
$ErrorActionPreference = 'Stop'
foreach ($name in 'ENDPOINT','ACCOUNT','CERT_PROFILE','PUBLISHER') {
    if (![Environment]::GetEnvironmentVariable("AZURE_SIGNING_$name")) { throw "Missing AZURE_SIGNING_$name" }
}
$tool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" |
    Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
if (!$tool) { throw 'Windows SDK SignTool is required' }
$compiler = Join-Path ${env:ProgramFiles(x86)} 'NSIS\bin\makensis.exe'

$archive = Get-Item 'candidate/whisky-and-cigars-*-Windows-unsigned.zip'
if (@($archive).Count -ne 1 -or (Get-Content candidate/SHA256SUMS -Raw).Trim() -ne
    "$((Get-FileHash -LiteralPath $archive.FullName).Hash)  $($archive.Name)") {
    throw 'Windows candidate checksum mismatch'
}
Expand-Archive -LiteralPath $archive.FullName -DestinationPath unpacked
$bundle = 'unpacked/whisky-and-cigars.vst3'

$client = Join-Path $env:RUNNER_TEMP 'signing-client'
$url = 'https://api.nuget.org/v3-flatcontainer/microsoft.artifactsigning.client/1.0.151/microsoft.artifactsigning.client.1.0.151.nupkg'
Invoke-WebRequest -Uri $url -OutFile "$client.zip"
if ((Get-FileHash -LiteralPath "$client.zip").Hash -ne '35375A4BC4E1102DA729FC3D8D9925F774C3BAAE6B8B7FF6398D948CA9AB0D8A') {
    throw 'Unexpected Microsoft Artifact Signing client digest'
}
Expand-Archive -LiteralPath "$client.zip" -DestinationPath $client
$metadata = Join-Path $client 'profile.json'
@{
    Endpoint = $env:AZURE_SIGNING_ENDPOINT
    CodeSigningAccountName = $env:AZURE_SIGNING_ACCOUNT
    CertificateProfileName = $env:AZURE_SIGNING_CERT_PROFILE
    CorrelationId = "$env:GITHUB_REPOSITORY-$env:GITHUB_RUN_ID"
    ExcludeCredentials = @('EnvironmentCredential','WorkloadIdentityCredential','ManagedIdentityCredential',
        'SharedTokenCacheCredential','VisualStudioCredential','VisualStudioCodeCredential',
        'AzurePowerShellCredential','AzureDeveloperCliCredential','InteractiveBrowserCredential')
} | ConvertTo-Json | Set-Content -LiteralPath $metadata -Encoding utf8NoBOM

python scripts/package.py $bundle --arm64 $bundle --arm64ec $bundle --out signed `
    --installer $compiler --signtool $tool.FullName --dlib "$client\bin\x64\Azure.CodeSigning.Dlib.dll" `
    --metadata $metadata --timestamp http://timestamp.acs.microsoft.com
if ($LASTEXITCODE) { throw 'Windows signing or packaging failed' }
$files = @(Get-Item 'signed/whisky-and-cigars.vst3/Contents/*-win/whisky-and-cigars.vst3')
$files += Get-Item 'signed/installer/*-Windows-Setup.exe'
if ($files.Count -ne 4) { throw 'Expected three modules and one installer' }
foreach ($file in $files) {
    $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
    if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate -or
        $signature.SignerCertificate.GetNameInfo('SimpleName',$false) -cne $env:AZURE_SIGNING_PUBLISHER) {
        throw "Unexpected publisher, invalid signature or missing timestamp on $file"
    }
}
python tests/windows_installer.py signed/installer signed/whisky-and-cigars.vst3
if ($LASTEXITCODE) { throw 'Signed installer test failed' }

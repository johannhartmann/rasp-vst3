# Offline test only. No private key export, certificate store writes or release ZIP.
using namespace System.Security.Cryptography
using namespace System.Security.Cryptography.X509Certificates
param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot '..\build'
$work = New-Item -ItemType Directory -Path (Join-Path $root "TEST-ONLY-$([guid]::NewGuid())")
Write-Output "Untrusted test modules only in $($work.FullName)"
$rsa = [RSACng]::new(2048)
$cert = $null
try {
    if (!$rsa.Key.IsEphemeral) { throw 'Expected an ephemeral key' }
    $request = [CertificateRequest]::new('CN=Whisky and Cigars isolated test only', $rsa, [HashAlgorithmName]::SHA256, [RSASignaturePadding]::Pkcs1)
    $oids = [OidCollection]::new()
    [void]$oids.Add([Oid]::new('1.3.6.1.5.5.7.3.3'))
    $request.CertificateExtensions.Add([X509EnhancedKeyUsageExtension]::new($oids,$true))
    $request.CertificateExtensions.Add([X509KeyUsageExtension]::new([X509KeyUsageFlags]::DigitalSignature,$true))
    $now = [DateTimeOffset]::UtcNow
    $cert = $request.CreateSelfSigned($now.AddMinutes(-1),$now.AddHours(1))
    foreach ($arch in 'x86_64','arm64','arm64ec') {
        $source = Join-Path $Bundle "Contents\$arch-win\whisky-and-cigars.vst3"
        $folder = New-Item -ItemType Directory -Path (Join-Path $work.FullName $arch)
        $file = (Copy-Item -LiteralPath $source -Destination $folder.FullName -PassThru).FullName
        $before = (Get-FileHash -LiteralPath $file).Hash
        $null = Set-AuthenticodeSignature -LiteralPath $file -Certificate $cert -HashAlgorithm SHA256 -IncludeChain Signer
        $sig = Get-AuthenticodeSignature -LiteralPath $file
        Write-Output "$arch $($sig.Status) $($sig.StatusMessage)"
        if ($sig.SignerCertificate.Thumbprint -ne $cert.Thumbprint -or
            $sig.Status -notin 'NotTrusted','UnknownError' -or
            $before -eq (Get-FileHash -LiteralPath $file).Hash -or
            $before -ne (Get-FileHash -LiteralPath $source).Hash) {
            throw 'Unexpected test signature or changed source'
        }
        python (Join-Path $PSScriptRoot '..\scripts\check_pe.py') $arch $file
        if ($LASTEXITCODE) { throw 'Invalid signed module' }
    }
} finally {
    if ($cert) { $cert.Dispose() }
    $rsa.Dispose()
}

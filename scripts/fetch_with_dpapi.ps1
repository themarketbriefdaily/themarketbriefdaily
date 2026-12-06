# Decrypts a DPAPI credential file and pipes the Alpaca key straight into fetch_qqq_1min.py.
# Never prints key or secret. Prints only format diagnostics.
param([string]$Cred="C:\Users\karlo\.codex\private\academic-market-data\alpaca.dpapi",
      [string]$Out="outputs\qqq-1min", [int]$FirstYear=2016)
Set-Location "C:\Users\karlo\OneDrive\Documents\GitHub\themarketbriefdaily5"
Add-Type -AssemblyName System.Security
$raw = [IO.File]::ReadAllBytes($Cred)
"File bytes: $($raw.Length); header: " + (($raw[0..7] | % { $_.ToString('x2') }) -join ' ')
function TryBytes($b){ try { [Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect($b,$null,'CurrentUser')) } catch { $null } }
$txt = TryBytes $raw
if (-not $txt) {                                   # text file holding base64 of a DPAPI blob
  try { $t=[Text.Encoding]::UTF8.GetString($raw).Trim(); $txt = TryBytes ([Convert]::FromBase64String($t)) } catch {}
}
if (-not $txt) {                                   # ConvertFrom-SecureString text
  try { $t=[Text.Encoding]::UTF8.GetString($raw).Trim(); $ss=ConvertTo-SecureString $t
        $txt=[Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($ss)) } catch {}
}
if (-not $txt) { "Could not decrypt (wrong format, or it used extra entropy / another user). Stopping."; return }
$k=$null; $s=$null
try { $o = $txt | ConvertFrom-Json
      "Fields found: " + ($o.PSObject.Properties.Name -join ", ")
      $k = @($o.key,$o.key_id,$o.api_key,$o.APCA_API_KEY_ID,$o.id) | ? {$_} | select -First 1
      $s = @($o.secret,$o.secret_key,$o.api_secret,$o.APCA_API_SECRET_KEY) | ? {$_} | select -First 1 } catch {}
if (-not ($k -and $s)) {                           # KEY:SECRET or two-line text
  $parts = $txt -split "[:\r\n,\s]+" | ? {$_}
  if ($parts.Count -eq 2) { $k=$parts[0]; $s=$parts[1]; "Format: two plain values" }
}
if (-not ($k -and $s)) { "Decrypted, but could not find a key and secret. Stopping."; return }
@{key=$k; secret=$s} | ConvertTo-Json -Compress | python scripts\fetch_qqq_1min.py --out $Out --symbol QQQ --first-year $FirstYear
Remove-Variable txt,o,k,s -ErrorAction SilentlyContinue

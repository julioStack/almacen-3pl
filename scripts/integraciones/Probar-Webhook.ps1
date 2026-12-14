[CmdletBinding()]
param(
    [string] $BaseUrl = 'http://127.0.0.1:8080',
    [string] $ClaveVendedor = 'demo-venta-andina-local',
    [string] $Referencia = ('PED-WEB-' + [DateTime]::UtcNow.ToString('yyyyMMddHHmmssfff'))
)

$ErrorActionPreference = 'Stop'
$orden = @{
    external_id = $Referencia
    buyer = 'Comprador de prueba'
    country = 'Costa Rica'
    items = @(@{ sku = 'AND-CAJA'; quantity = 1 })
}

$solicitud = @{
    Method = 'Post'
    Uri = $BaseUrl.TrimEnd('/') + '/webhook/pedidos'
    Headers = @{ 'X-Seller-Key' = $ClaveVendedor }
    ContentType = 'application/json; charset=utf-8'
    Body = $orden | ConvertTo-Json -Depth 5
    TimeoutSec = 20
}

$primera = Invoke-RestMethod @solicitud
$repetida = Invoke-RestMethod @solicitud
if ($primera.id -ne $repetida.id -or $primera.external_id -ne $Referencia) {
    throw 'El webhook no conserva la referencia o la idempotencia de la orden.'
}

[PSCustomObject]@{
    Referencia = $primera.external_id
    Id = $primera.id
    Estado = $primera.status
    IdReintento = $repetida.id
}

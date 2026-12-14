"""Explicit identifier owners and expression shapes; never resolve ARM values."""

OUTPUT_OWNERS = {
    'storageId': 'storage', 'storageName': 'storage', 'planId': 'plan',
    'planName': 'plan', 'appId': 'web', 'appName': 'web', 'principalId': 'web',
    'vnetId': 'network', 'integrationSubnetId': 'network',
    'privateEndpointSubnetId': 'network', 'blobPrivateEndpointId': 'endpoints',
    'webPrivateEndpointId': 'endpoints',
    'blobPrivateDnsZoneId': 'dns', 'webPrivateDnsZoneId': 'dns',
    'vaultName': 'keyVault', 'containerName': 'blobContainer',
}
MAIN_OUTPUTS = {name: owner for name, owner in OUTPUT_OWNERS.items()
                if owner not in {'dns', 'keyVault', 'blobContainer'}}
MODULE_OUTPUT_PATTERNS = {
    'storageId': r"\[resourceId\('Microsoft.Storage/storageAccounts', parameters\('name'\)\)\]",
    'storageName': r"\[parameters\('name'\)\]",
    'planId': r"\[resourceId\('Microsoft.Web/serverfarms', parameters\('name'\)\)\]",
    'planName': r"\[parameters\('name'\)\]",
    'appId': r"\[resourceId\('Microsoft.Web/sites', parameters\('name'\)\)\]",
    'appName': r"\[parameters\('name'\)\]",
    'principalId': r"\[reference\(resourceId\('Microsoft.Web/sites', parameters\('name'\)\), '[^']+', 'full'\)\.identity\.principalId\]",
    'vnetId': r"\[resourceId\('Microsoft.Network/virtualNetworks', parameters\('name'\)\)\]",
    'integrationSubnetId': r"\[resourceId\('Microsoft.Network/virtualNetworks/subnets', parameters\('name'\), 'app-integration'\)\]",
    'privateEndpointSubnetId': r"\[resourceId\('Microsoft.Network/virtualNetworks/subnets', parameters\('name'\), 'private-endpoints'\)\]",
    'blobPrivateEndpointId': r"\[resourceId\('Microsoft.Network/privateEndpoints', parameters\('blobEndpointName'\)\)\]",
    'webPrivateEndpointId': r"\[resourceId\('Microsoft.Network/privateEndpoints', parameters\('webEndpointName'\)\)\]",
    'blobPrivateDnsZoneId': r"\[resourceId\('Microsoft.Network/privateDnsZones', 'privatelink.blob.core.windows.net'\)\]",
    'webPrivateDnsZoneId': r"\[resourceId\('Microsoft.Network/privateDnsZones', 'privatelink.azurewebsites.net'\)\]",
    'vaultName': r"\[parameters\('name'\)\]",
    'containerName': 'app-data',
}


def reference_pattern(module, output):
    return rf"\[reference\(resourceId\('Microsoft.Resources/deployments', '{module}'\), '[^']+'\)\.outputs\.{output}\.value\]"

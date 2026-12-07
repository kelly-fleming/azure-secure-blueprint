targetScope = 'resourceGroup'

@description('Resource ID of the VNet linked to both private DNS zones.')
param vnetId string
param tags object

resource blobZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  // This reference targets Azure public cloud and requires this exact Private Link zone.
  #disable-next-line no-hardcoded-env-urls
  name: 'privatelink.blob.core.windows.net'
  location: 'global'
  tags: tags
}

resource webZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: 'privatelink.azurewebsites.net'
  location: 'global'
  tags: tags
}

resource blobLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: blobZone
  name: 'blob-vnet-link'
  location: 'global'
  tags: tags
  properties: {
    virtualNetwork: {
      id: vnetId
    }
    registrationEnabled: false
  }
}

resource webLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: webZone
  name: 'web-vnet-link'
  location: 'global'
  tags: tags
  properties: {
    virtualNetwork: {
      id: vnetId
    }
    registrationEnabled: false
  }
}

output blobPrivateDnsZoneId string = blobZone.id
output webPrivateDnsZoneId string = webZone.id

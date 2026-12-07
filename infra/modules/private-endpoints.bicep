targetScope = 'resourceGroup'

param location string
param tags object
param blobEndpointName string
param webEndpointName string
param privateEndpointSubnetId string
param storageId string
param appId string
param blobPrivateDnsZoneId string
param webPrivateDnsZoneId string

resource blobEndpoint 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: blobEndpointName
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'blob-connection'
        properties: {
          privateLinkServiceId: storageId
          groupIds: [
            'blob'
          ]
        }
      }
    ]
  }
}

resource webEndpoint 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: webEndpointName
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'sites-connection'
        properties: {
          privateLinkServiceId: appId
          groupIds: [
            'sites'
          ]
        }
      }
    ]
  }
}

resource blobZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: blobEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'blob'
        properties: {
          privateDnsZoneId: blobPrivateDnsZoneId
        }
      }
    ]
  }
}

resource webZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: webEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'sites'
        properties: {
          privateDnsZoneId: webPrivateDnsZoneId
        }
      }
    ]
  }
}

output blobPrivateEndpointId string = blobEndpoint.id
output webPrivateEndpointId string = webEndpoint.id

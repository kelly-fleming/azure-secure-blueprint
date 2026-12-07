targetScope = 'resourceGroup'

// A source-only network module, not yet composed by main.bicep.
// The two subnets serve distinct traffic directions. No actual network is deployed.

@description('Fictional virtual network name, scoped to an existing resource group.')
@minLength(2)
param virtualNetworkName string

param location string
param tags object

@description('Fictional RFC1918 VNet CIDR, containing both subnets.')
param vnetCidr string = '10.42.0.0/16'

@description('Delegated App Service integration subnet (outbound only).')
param integrationSubnetCidr string = '10.42.1.0/26'

@description('Separate subnet for inbound App Service and Blob private endpoints.')
param privateEndpointSubnetCidr string = '10.42.2.0/27'

resource network 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: virtualNetworkName
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [
        vnetCidr
      ]
    }
    subnets: [
      {
        name: 'app-integration'
        properties: {
          addressPrefix: integrationSubnetCidr
          delegations: [
            {
              name: 'app-service'
              properties: {
                serviceName: 'Microsoft.Web/serverFarms'
              }
            }
          ]
        }
      }
      {
        name: 'private-endpoints'
        properties: {
          addressPrefix: privateEndpointSubnetCidr
          privateEndpointNetworkPolicies: 'Disabled'
        }
      }
    ]
  }
}

// Only nonsecret resource identifiers; no endpoints or DNS are provisioned yet.
output virtualNetworkId string = network.id
output integrationSubnetId string = resourceId('Microsoft.Network/virtualNetworks/subnets', virtualNetworkName, 'app-integration')
output privateEndpointSubnetId string = resourceId('Microsoft.Network/virtualNetworks/subnets', virtualNetworkName, 'private-endpoints')

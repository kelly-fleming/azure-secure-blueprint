// Fictional nonsecret example. Choose available names and a supported region.
using '../infra/main.bicep'

param environment = 'dev'
param location = 'eastus'
param projectPrefix = 'demo'
param uniqueSuffix = 'sample01'
param appServicePlanSku = 'B1'
param vnetAddressPrefix = '10.20.0.0/16'
param integrationSubnetPrefix = '10.20.1.0/24'
param privateEndpointSubnetPrefix = '10.20.2.0/24'
param tags = {
  environment: 'dev'
  project: 'fictional-blueprint'
  purpose: 'source-example'
}

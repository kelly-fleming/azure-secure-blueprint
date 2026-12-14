"""Offline example address policy; Bicep decorators do not enforce CIDR arithmetic."""

from ipaddress import ip_network

from arm_inspector import InspectionError


ADDRESS_PARAMETERS = ('vnetAddressPrefix', 'integrationSubnetPrefix', 'privateEndpointSubnetPrefix')
RFC1918 = tuple(ip_network(prefix) for prefix in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


def assert_address_contract(values):
    """Require canonical RFC1918 IPv4, containment, separation and capacity.

    The integration subnet follows the example's conservative /24 sizing.
    The three private endpoints need room for three addresses plus Azure's five
    reserved addresses.
    """
    networks = {}
    for name in ADDRESS_PARAMETERS:
        value = values.get(name)
        if not isinstance(value, str) or '/' not in value:
            raise InspectionError(f'{name}: expected canonical IPv4 CIDR string')
        try:
            network = ip_network(value, strict=True)
        except ValueError as error:
            raise InspectionError(f'{name}: invalid canonical network: {error}') from error
        if network.version != 4 or str(network) != value:
            raise InspectionError(f'{name}: expected canonical IPv4 CIDR')
        if not any(network.subnet_of(private) for private in RFC1918):
            raise InspectionError(f'{name}: expected RFC1918 address space')
        networks[name] = network
    vnet = networks['vnetAddressPrefix']
    integration = networks['integrationSubnetPrefix']
    endpoint = networks['privateEndpointSubnetPrefix']
    for name in ADDRESS_PARAMETERS[1:]:
        if not networks[name].subnet_of(vnet):
            raise InspectionError(f'{name}: subnet must be contained in vnetAddressPrefix')
    if integration.overlaps(endpoint):
        raise InspectionError('integrationSubnetPrefix/privateEndpointSubnetPrefix: subnets must not overlap')
    if integration.prefixlen > 24:
        raise InspectionError('integrationSubnetPrefix: conservative capacity requires /24 or larger')
    if endpoint.prefixlen > 29:
        raise InspectionError('privateEndpointSubnetPrefix: three private endpoints require /29 or larger')

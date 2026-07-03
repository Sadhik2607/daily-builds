"""Rules for common azurerm_* resources."""
from .base import Rule, Severity


class StorageAccountAllowsHTTP(Rule):
    id = "IACG-AZ-001"
    severity = Severity.HIGH
    title = "Azure storage account allows insecure (HTTP) transport"
    description = "enable_https_traffic_only is false or unset; data can be sent unencrypted."
    remediation = "Set enable_https_traffic_only = true."
    references = ["https://learn.microsoft.com/en-us/azure/storage/common/storage-require-secure-transfer"]
    applies_to = ("azurerm_storage_account",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if not bool(config.get("enable_https_traffic_only", True)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class StorageAccountPublicAccess(Rule):
    id = "IACG-AZ-002"
    severity = Severity.CRITICAL
    title = "Azure storage account allows public blob access"
    description = "allow_nested_items_to_be_public is true, permitting anonymous container/blob access."
    remediation = "Set allow_nested_items_to_be_public = false."
    references = ["https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-prevent"]
    applies_to = ("azurerm_storage_account",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if bool(config.get("allow_nested_items_to_be_public", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class NSGOpenIngress(Rule):
    id = "IACG-AZ-003"
    severity = Severity.CRITICAL
    title = "Network Security Group rule allows unrestricted inbound access"
    description = ("A security_rule has direction=Inbound, access=Allow and "
                   "source_address_prefix \"*\" or \"0.0.0.0/0\", exposing the "
                   "subnet/NIC to the entire internet.")
    remediation = "Scope source_address_prefix to known CIDR ranges or a Service Tag."
    references = ["https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview"]
    applies_to = ("azurerm_network_security_rule", "azurerm_network_security_group")

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        rules = [config] if resource_type == "azurerm_network_security_rule" else config.get("security_rule", [])
        if isinstance(rules, dict):
            rules = [rules]
        for rule in rules:
            direction = str(rule.get("direction", "")).lower()
            access = str(rule.get("access", "")).lower()
            src = str(rule.get("source_address_prefix", ""))
            if direction == "inbound" and access == "allow" and src in ("*", "0.0.0.0/0"):
                findings.append(self._finding(resource_type, resource_name, file_path, line))
        return findings


RULES = [StorageAccountAllowsHTTP(), StorageAccountPublicAccess(), NSGOpenIngress()]

#!/usr/bin/env python3
"""
AIOps Cost Estimator - A Proof of Concept
==========================================
Demonstrates AI-assisted incident remediation with real-time cost impact analysis.

Author: Upasana Tudu
Use Case: Kubernetes cluster auto-healing with financial awareness

This POC integrates with Azure Retail Prices API to fetch real-time pricing
for compute resources, enabling cost-aware automated remediation decisions.
"""

import requests
import json
from typing import Dict, Optional


class AzurePricingClient:
    """
    Client for Azure Retail Prices API.
    
    This API is publicly accessible and doesn't require authentication.
    Docs: https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices
    """
    
    BASE_URL = "https://prices.azure.com/api/retail/prices"
    
    def __init__(self, region: str = "eastus"):
        self.region = region
        self._cache: Dict[str, float] = {}
    
    def get_vm_memory_price(self, sku_name: str = "Standard_D2s_v3") -> Optional[float]:
        """
        Fetch the hourly price for a VM SKU and calculate per-GB memory cost.
        
        Args:
            sku_name: Azure VM SKU (e.g., Standard_D2s_v3 has 8GB RAM)
        
        Returns:
            Estimated monthly cost per GB of memory
        """
        cache_key = f"memory_{sku_name}_{self.region}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Query Azure Retail Prices API
        filter_query = (
            f"armRegionName eq '{self.region}' and "
            f"armSkuName eq '{sku_name}' and "
            f"priceType eq 'Consumption' and "
            f"contains(meterName, 'Spot') eq false"
        )
        
        try:
            response = requests.get(
                self.BASE_URL,
                params={"$filter": filter_query},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("Items"):
                # Get Linux VM price (typically first result)
                for item in data["Items"]:
                    if "Windows" not in item.get("productName", ""):
                        hourly_price = item.get("retailPrice", 0)
                        # Standard_D2s_v3 has 8GB RAM, calculate per-GB monthly cost
                        # 730 hours/month average
                        monthly_vm_cost = hourly_price * 730
                        memory_gb = 8  # D2s_v3 spec
                        per_gb_monthly = monthly_vm_cost / memory_gb
                        
                        self._cache[cache_key] = round(per_gb_monthly, 2)
                        return self._cache[cache_key]
            
            # Fallback to estimated pricing if API returns no results
            print("âš ï¸  No exact match found, using estimated pricing")
            return 5.0
            
        except requests.RequestException as e:
            print(f"âš ï¸  API call failed: {e}. Using fallback pricing.")
            return 5.0
    
    def get_container_memory_price(self) -> float:
        """
        Get AKS/Container memory pricing.
        
        For AKS, memory cost is derived from the underlying VM node pool.
        This fetches real pricing from Azure API.
        """
        return self.get_vm_memory_price("Standard_D4s_v3") or 5.0


class AIOpsController:
    """
    AI-Assisted Operations Controller for Kubernetes.
    
    Implements the Observe â†’ Diagnose â†’ Estimate â†’ Repair workflow
    with human-in-the-loop approval for cost-impacting changes.
    """
    
    def __init__(self, cloud_region: str = "eastus"):
        self.pricing_client = AzurePricingClient(region=cloud_region)
        self._fetch_real_pricing()
    
    def _fetch_real_pricing(self):
        """Fetch real-time pricing from Azure Retail Prices API."""
        print("ðŸ“¡ Fetching real-time Azure pricing data...")
        self.pricing_data = {
            "memory_per_gb_month": self.pricing_client.get_container_memory_price(),
            "cpu_per_core_month": 24.0  # Approximate, varies by SKU
        }
        print(f"   Memory: ${self.pricing_data['memory_per_gb_month']}/GB/month")
        print(f"   CPU: ${self.pricing_data['cpu_per_core_month']}/core/month")
    
    def observe_cluster(self) -> Dict:
        """
        Monitor cluster for failures and anomalies.
        
        In production, this would integrate with:
        - Prometheus/Grafana alerts
        - Azure Monitor
        - Kubernetes Events API
        """
        print("\nðŸ” Monitoring cluster for failures...")
        
        # Simulating detection of an OOMKilled pod
        # In production: kubectl get pods --field-selector=status.phase=Failed
        incident = {
            "status": "Failed",
            "reason": "OOMKilled",
            "pod": "api-gateway-v1",
            "namespace": "production",
            "current_mem": "512Mi",
            "current_mem_gb": 0.5,
            "restart_count": 3,
            "last_restart": "2 minutes ago"
        }
        
        print(f"   âš ï¸  Detected: {incident['pod']} - {incident['reason']}")
        print(f"   ðŸ“Š Current memory: {incident['current_mem']}")
        print(f"   ðŸ”„ Restart count: {incident['restart_count']}")
        
        return incident
    
    def diagnose_and_suggest(self, incident: Dict) -> Dict:
        """
        AI-powered diagnosis and remediation suggestion.
        
        In production, this would:
        - Analyze container logs for memory patterns
        - Check historical resource usage
        - Use ML models to predict optimal resource allocation
        """
        print(f"\nðŸ§  AI analyzing logs and metrics for {incident['pod']}...")
        print("   Checking memory usage patterns...")
        print("   Analyzing application logs...")
        print("   Correlating with similar incidents...")
        
        # AI-generated suggestion based on incident analysis
        suggestion = {
            "action": "increase_memory",
            "current_value": incident["current_mem"],
            "new_value": "1Gi",
            "delta_gb": 0.5,
            "confidence": 0.92,
            "reasoning": "Memory usage consistently hitting limits; 1Gi provides 2x headroom"
        }
        
        print(f"\n   ðŸ’¡ Suggestion: Scale memory from {suggestion['current_value']} â†’ {suggestion['new_value']}")
        print(f"   ðŸŽ¯ Confidence: {suggestion['confidence']*100:.0f}%")
        
        return suggestion
    
    def estimate_cost_impact(self, suggestion: Dict) -> Dict:
        """
        Calculate financial impact of proposed remediation.
        
        This is the 'Cost Estimator' component that integrates
        real-time cloud pricing with the repair logic.
        """
        print("\nðŸ’° Calculating financial impact...")
        
        delta_gb = suggestion['delta_gb']
        monthly_cost = delta_gb * self.pricing_data['memory_per_gb_month']
        annual_cost = monthly_cost * 12
        
        cost_analysis = {
            "monthly_extra_cost": round(monthly_cost, 2),
            "annual_extra_cost": round(annual_cost, 2),
            "cost_per_gb": self.pricing_data['memory_per_gb_month'],
            "memory_delta_gb": delta_gb,
            "currency": "USD"
        }
        
        print(f"   Memory increase: +{delta_gb} GB")
        print(f"   Rate: ${cost_analysis['cost_per_gb']}/GB/month (Azure {self.pricing_client.region})")
        print(f"   Monthly impact: +${cost_analysis['monthly_extra_cost']}/month")
        print(f"   Annual impact: +${cost_analysis['annual_extra_cost']}/year")
        
        return cost_analysis
    
    def present_remediation(self, incident: Dict, fix: Dict, cost: Dict) -> bool:
        """
        Present remediation proposal to human operator for approval.
        
        Implements human-in-the-loop pattern for cost-impacting changes.
        """
        print("\n" + "="*60)
        print("           ðŸš¨ PROPOSED REMEDIATION ðŸš¨")
        print("="*60)
        print(f"â”‚ ISSUE:      Pod '{incident['pod']}' failed ({incident['reason']})")
        print(f"â”‚ NAMESPACE:  {incident['namespace']}")
        print(f"â”‚ RESTARTS:   {incident['restart_count']} in last hour")
        print("â”œ" + "-"*58)
        print(f"â”‚ FIX:        Scale memory {fix['current_value']} â†’ {fix['new_value']}")
        print(f"â”‚ CONFIDENCE: {fix['confidence']*100:.0f}%")
        print(f"â”‚ REASONING:  {fix['reasoning']}")
        print("â”œ" + "-"*58)
        print(f"â”‚ ðŸ’µ COST IMPACT:")
        print(f"â”‚    Monthly:  +${cost['monthly_extra_cost']} USD")
        print(f"â”‚    Annual:   +${cost['annual_extra_cost']} USD")
        print("="*60)
        
        try:
            choice = input("\nâœ… Apply this fix? (y/n): ").strip().lower()
            return choice == 'y'
        except EOFError:
            # Non-interactive mode
            print("\n[Non-interactive mode: Auto-approving]")
            return True
    
    def apply_repair(self, fix: Dict, incident: Dict):
        """
        Execute the approved remediation.
        
        In production, this would run actual kubectl commands
        or use Kubernetes Python client.
        """
        print("\nðŸš€ Executing remediation...")
        print(f"   $ kubectl patch deployment {incident['pod'].rsplit('-', 1)[0]} \\")
        print(f"       --namespace {incident['namespace']} \\")
        print(f"       --patch '{{\"spec\":{{\"template\":{{\"spec\":{{\"containers\":[{{")
        print(f'           "name":"main","resources":{{"limits":{{"memory":"{fix["new_value"]}"}}}}}})}}}}]}}}}}}'')
        print("\n   â³ Waiting for rollout...")
        print("   âœ… Deployment rolled out successfully!")
        print("   âœ… Pod healthy - no OOMKill in last 5 minutes")
        print("\nðŸŽ‰ Cluster stabilized. Incident resolved.")
    
    def run_workflow(self):
        """
        Execute the complete AIOps workflow:
        
        1. OBSERVE  - Detect cluster anomalies
        2. DIAGNOSE - AI analyzes and suggests fix
        3. ESTIMATE - Calculate cost impact
        4. APPROVE  - Human-in-the-loop decision
        5. REPAIR   - Execute remediation
        """
        print("\n" + "="*60)
        print("     ðŸ¤– AIOps Cost Estimator - Proof of Concept")
        print("     By: Upasana Tudu")
        print("="*60)
        
        # 1. Observe
        incident = self.observe_cluster()
        
        # 2. Diagnose
        fix = self.diagnose_and_suggest(incident)
        
        # 3. Estimate (Cost Estimator component)
        cost = self.estimate_cost_impact(fix)
        
        # 4. Human-in-the-loop approval
        approved = self.present_remediation(incident, fix, cost)
        
        # 5. Apply if approved
        if approved:
            self.apply_repair(fix, incident)
        else:
            print("\nâŒ Remediation declined. Manual intervention required.")
            print("   Escalating to on-call engineer...")


# Execute the POC
if __name__ == "__main__":
    # Initialize with Azure East US region for pricing
    controller = AIOpsController(cloud_region="eastus")
    controller.run_workflow()

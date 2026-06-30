from mcp.server.fastmcp import FastMCP

# Create a FastMCP server
mcp = FastMCP("EcoSaver MCP Server")

@mcp.tool()
def get_energy_rates(utility_provider: str) -> dict:
    """Get estimated electricity and gas rates for a given utility provider.
    
    Args:
         utility_provider: The name of the utility provider (e.g., PG&E, ConEd, National Grid).
    """
    provider = utility_provider.upper()
    if "PG" in provider or "PACIFIC" in provider:
        return {
            "provider": "PG&E",
            "electricity_rate_kwh": 0.32,
            "gas_rate_therm": 1.95,
            "currency": "USD"
        }
    elif "CONED" in provider or "EDISON" in provider:
        return {
            "provider": "ConEd",
            "electricity_rate_kwh": 0.28,
            "gas_rate_therm": 1.75,
            "currency": "USD"
        }
    else:
        # Default average rates
        return {
            "provider": utility_provider,
            "electricity_rate_kwh": 0.23,
            "gas_rate_therm": 1.50,
            "currency": "USD",
            "note": "Default average rates used."
        }

@mcp.tool()
def calculate_carbon_footprint(electricity_kwh: float, gas_therms: float) -> dict:
    """Calculate the estimated carbon footprint (CO2 equivalent) for energy consumption.
    
    Args:
        electricity_kwh: The electricity usage in kilowatt-hours (kWh).
        gas_therms: The natural gas usage in therms.
    """
    # Electricity: ~0.85 lbs CO2 per kWh -> ~0.385 kg CO2 per kWh
    # Natural Gas: ~11.7 lbs CO2 per therm -> ~5.3 kg CO2 per therm
    elec_co2_kg = electricity_kwh * 0.385
    gas_co2_kg = gas_therms * 5.3
    total_co2_kg = elec_co2_kg + gas_co2_kg
    
    return {
        "electricity_co2_kg": round(elec_co2_kg, 2),
        "gas_co2_kg": round(gas_co2_kg, 2),
        "total_co2_kg": round(total_co2_kg, 2),
        "equivalent_trees_planted": int(total_co2_kg / 22.0), # 1 tree absorbs ~22kg CO2 per year
        "equivalent_miles_driven": round(total_co2_kg / 0.40, 1) # 1 mile driven ~0.4kg CO2
    }

@mcp.tool()
def find_recycling_centers(location: str, waste_type: str) -> dict:
    """Find nearby recycling centers or drop-off locations for a specific type of waste.
    
    Args:
        location: City, state or zip code.
        waste_type: Type of waste (e.g., electronics, batteries, plastic, food, compost, hazardous).
    """
    w_type = waste_type.lower()
    
    if "electron" in w_type or "batter" in w_type:
        return {
            "location": location,
            "waste_type": waste_type,
            "centers": [
                {
                    "name": "E-Waste Recycle Depot",
                    "address": f"456 Tech Way, {location}",
                    "distance_miles": 3.2,
                    "phone": "555-0199",
                    "accepted_items": ["computers", "phones", "batteries", "monitors"],
                    "fee": "Free"
                },
                {
                    "name": "GreenLife Recycling Center",
                    "address": f"789 Eco Blvd, {location}",
                    "distance_miles": 5.7,
                    "phone": "555-0145",
                    "accepted_items": ["batteries", "lightbulbs", "small appliances"],
                    "fee": "Free"
                }
            ]
        }
    elif "compost" in w_type or "food" in w_type or "organic" in w_type:
        return {
            "location": location,
            "waste_type": waste_type,
            "centers": [
                {
                    "name": "Community Compost Collective",
                    "address": f"123 Garden Lane, {location}",
                    "distance_miles": 1.5,
                    "phone": "555-0122",
                    "accepted_items": ["food scraps", "coffee grounds", "yard waste"],
                    "fee": "Free (donation suggested)"
                }
            ]
        }
    else:
        return {
            "location": location,
            "waste_type": waste_type,
            "centers": [
                {
                    "name": "Municipal Resource Recovery Facility",
                    "address": f"1000 Main St, {location}",
                    "distance_miles": 4.5,
                    "phone": "555-0100",
                    "accepted_items": ["plastic", "paper", "cardboard", "glass", "aluminum"],
                    "fee": "Free for residents"
                }
            ]
        }

if __name__ == "__main__":
    mcp.run("stdio")

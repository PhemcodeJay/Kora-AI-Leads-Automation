import re

# Read the file
with open('c:\\Users\\Phemcode\\Desktop\\kora-ai-sales\\kora_ai_sales.py', 'r') as f:
    content = f.read()

# Define the new functions to insert
new_functions = '''

# ---------------------------------------------------------------------------
# Web search lead discovery
# ---------------------------------------------------------------------------
def search_web_places(business_query, target_country=None, target_city=None):
    """Search for businesses using Serper.dev web search API.
    
    Args:
        business_query: Search query (e.g., "supermarkets in Nairobi")
        target_country: Optional country to focus on
        target_city: Optional city to focus on
    
    Returns:
        List of search results from Serper.dev
    """
    if not serp_client:
        print("SerpAI client not available - missing API key")
        return []
    
    try:
        # Build search query
        query = f"{business_query}"
        if target_city and target_country:
            query += f" {target_city}, {target_country}"
        elif target_city:
            query += f" {target_city}"
        elif target_country:
            query += f" {target_country}"
        
        # Perform the search
        search_result = serp_client.search(q=query)
        
        results = []
        if "organic_results" in search_result:
            for result in search_result["organic_results"][:10]:  # Limit to top 10
                place = {
                    "name": result.get("title", ""),
                    "address": result.get("snippet", ""),
                    "website": result.get("link", ""),
                    "place_id": "",
                    "types": [],
                    "rating": "",
                    "user_ratings_total": 0,
                }
                results.append(place)
        
        return results
        
    except Exception as e:
        print(f"SerpAI search error: {e}")
        return []


def web_to_lead_data(search_result):
    """Convert a Serper web search result to lead data format.
    
    Args:
        search_result: Dictionary from search_web_places
    
    Returns:
        Dictionary compatible with lead database format
    """
    # Determine business category from name/website hints
    name = search_result.get("name", "").lower()
    website = search_result.get("website", "").lower()
    
    category = "retail"  # default
    if any(kw in name or kw in website for kw in ["supermarket", "grocery", "food store"]):
        category = "supermarket"
    elif any(kw in name or kw in website for kw in ["restaurant", "cafe", "bakery"]):
        category = "restaurant"
    elif any(kw in name or kw in website for kw in ["pharmacy", "drugstore", "medical"]):
        category = "pharmacy"
    elif any(kw in name or kw in website for kw in ["retail", "store", "shop"]):
        category = "retail"
    
    return {
        "name": search_result.get("name", ""),
        "email": "",  # Will be researched later via OpenAI
        "phone": "",  # Will be researched later
        "website": search_result.get("website", ""),
        "country": "",  # To be filled if location provided
        "city": "",     # To be filled if location provided
        "business_category": category,
        "business_size": "Micro",  # Default
        "locations_count": 1,
        "source_url": search_result.get("website", ""),
        "source_type": "web_search",
        "confidence_score": 30,  # Lower confidence for web search source
        "priority_level": "low",
        "product_interest": "Both",
        "status": "new",
        "ai_research": None,
        "ai_score_json": None,
    }
'''


# Insert the new functions after google_maps_to_lead_data
# Find the position: after the google_maps_to_lead_data function's closing triple quotes
marker = "    }  # Will be researched later"

# Find the marker position
pos = content.find(marker)
if pos != -1:
    # Insert after the marker (including the newline after it)
    new_content = content[:pos + len(marker)] + new_functions + content[pos + len(marker):]
    with open('c:\\Users\\Phemcode\\Desktop\\kora-ai-sales\\kora_ai_sales.py', 'w') as f:
        f.write(new_content)
    print("Functions inserted successfully at marker position")
else:
    # Try finding the auth helpers section start
    pos2 = content.find("# ---------------------------------------------------------------------------\n# Auth helpers")
    if pos2 != -1:
        new_content = content[:pos2] + new_functions + "\n\n" + content[pos2:]
        with open('c:\\Users\\Phemcode\\Desktop\\kora-ai-sales\\kora_ai_sales.py', 'w') as f:
            f.write(new_content)
        print("Functions inserted at auth helpers position")
    else:
        print("Could not find insertion point, will append at end")
        # Just append at the end before the routes section
        pos3 = content.find("@app.route(\"/api/section\")")
        if pos3 != -1:
            new_content = content[:pos3] + new_functions + "\n\n" + content[pos3:]
            with open('c:\\Users\\Phemcode\\Desktop\\kora-ai-sales\\kora_ai_sales.py', 'w') as f:
                f.write(new_content)
            print("Functions inserted before routes section")
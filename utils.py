import re

def categorize_key(key):
    key_upper = key.upper()

    # ZOMBIES
    if (key_upper.startswith("ZOMBIE") or 
        "GARGANTUAR" in key_upper or 
        "IMP" in key_upper or
        "ZOMBOSS" in key_upper):
        return "Zombies"

    # NARRATIVES
    if (key_upper.startswith("NARRATIVE") or 
        key_upper.startswith("DIALOG") or 
        key_upper.startswith("ADVICE") or 
        "CRAZYDAVE" in key_upper or 
        "PENNY" in key_upper or 
        "QUEST" in key_upper or
        "STARCHALLENGE" in key_upper or
        key_upper.startswith("LEVEL_") or
        key_upper.startswith("WORLD_")):
        return "Narratives"

    # PLANTS
    plant_indicators = [
        "_DESCRIPTION", "_TOOLTIP", "_PLANTFOOD", "PLANT_", 
        "PEASHOOTER", "SUNFLOWER", "ZOYBEAN", "_SCIENTIFIC_NAME", "_SCIENTIFICNAME",
        "PULP", "MELON", "SHROOM", "BEAN", "BERRY", "NUT"
    ]
    if any(ind in key_upper for ind in plant_indicators):
        return "Plants"
    
    # Heuristics for Plants
    if "_" not in key_upper and key_upper.isalpha() and len(key_upper) > 5: 
        return "Plants"

    return "Misc"

def get_base_name(key):
    # This logic groups keys into a "Card" (Rich Editor)
    
    key_upper = key.upper()
    
    # 1. Narratives: Group by Sequence (e.g., INTRO_1, INTRO_2 -> INTRO)
    # Check if it ends in _number
    narrative_match = re.search(r"^(.*)_(\d+)$", key)
    if narrative_match:
        # Check if it's likely a narrative
        if categorize_key(key) == "Narratives":
            return narrative_match.group(1) # Return the base (e.g. NARRATIVE_INTRO)

    # 2. Plants/Zombies: Suffix Stripping
    suffixes = [
        "_SCIENTIFIC_NAME", 
        "_SCIENTIFICNAME",
        "_DESCRIPTION_HEADER", 
        "_DESCRIPTION", 
        "_TOOLTIP", 
        "_PLANTFOOD"
    ]
    
    for suffix in suffixes:
        if key_upper.endswith(suffix):
            return key[:-len(suffix)] 
            
    return key
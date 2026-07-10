import re

def categorize_key(key):
    key_upper = key.upper()

    if (key_upper.startswith("ZOMBIE") or 
        "GARGANTUAR" in key_upper or 
        "IMP" in key_upper or
        "ZOMBOSS" in key_upper):
        return "Zombies"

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

    plant_indicators = [
        "_DESCRIPTION", "_TOOLTIP", "_PLANTFOOD", "PLANT_", 
        "PEASHOOTER", "SUNFLOWER", "ZOYBEAN", "_SCIENTIFIC_NAME", "_SCIENTIFICNAME",
        "PULP", "MELON", "SHROOM", "BEAN", "BERRY", "NUT"
    ]
    if any(ind in key_upper for ind in plant_indicators):
        return "Plants"
    if "_" not in key_upper and key_upper.isalpha() and len(key_upper) > 5: 
        return "Plants"

    return "Misc"

def get_base_name(key):
    key_upper = key.upper()
    
    narrative_match = re.search(r"^(.*)_(\d+)$", key)
    if narrative_match:
        if categorize_key(key) == "Narratives":
            return narrative_match.group(1)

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
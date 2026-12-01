import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup

LOCATIONS = {
    "lenoir": {
        "name": "Top of Lenoir",
        "url": "https://dining.unc.edu/locations/top-of-lenoir/",
        "desc": "North Campus · Top of Lenoir (Live CDS Menu)"
    },
    "chase": {
        "name": "Chase Dining Hall",
        "url": "https://dining.unc.edu/locations/chase/",
        "desc": "South Campus · Chase Hall (Live CDS Menu)"
    }
}

# Keyword rules mapping live CDS dish names to SIMAP Coolfood Pledge (2025) factors:
# (regex_pattern, coolfood_category, group_key, default_grams, kg_co2e_per_kg, swap_set)
COOLFOOD_RULES = [
    # Plant-based & bean burgers / alternatives (must come BEFORE the generic "burger" rule)
    (r"\b(black bean burger|bean burger|veggie burger|plant[- ]based burger|impossible burger|beyond burger)\b", "Beans and pulses (dried)", "plant", 95, 1.68, "protein"),
    (r"\b(impossible|beyond|plant[- ]based|vegan sausage)\b", "Plant-based alternatives", "plant", 95, 2.05, "protein"),
    (r"\b(tofu|tempeh|edamame|soy)\b", "Soybeans/Tofu", "plant", 113, 1.75, "protein"),
    (r"\b(bean|chickpea|lentil|hummus|falafel|black beans|red beans)\b", "Beans and pulses (dried)", "plant", 60, 1.68, "protein"),

    # High-impact meats
    (r"\b(beef|burger|cheeseburger|meatball|steak|brisket|barbacoa)\b", "Beef & buffalo meat", "meat", 113, 41.35, "protein"),
    (r"\b(lamb|gyro|mutton)\b", "Lamb/mutton & goat meat", "meat", 113, 41.62, "protein"),
    (r"\b(pork|bacon|ham|sausage|carnitas|pepperoni|pulled pork)\b", "Pork (pig meat)", "meat", 85, 9.83, "protein"),
    (r"\b(shrimp|prawn|crab|lobster)\b", "Crustaceans", "meat", 85, 21.13, "protein"),

    # Moderate meats & seafood
    (r"\b(chicken|turkey|poultry|wings|nugget|tender)\b", "Poultry", "meat", 113, 4.40, "protein"),
    (r"\b(fish|catfish|salmon|tilapia|cod|tuna|pollock)\b", "Fish (finfish)", "meat", 113, 4.98, "protein"),

    # Dairy & eggs
    (r"\b(omelet|scrambled egg|boiled egg|fried egg|eggs|frittata)\b", "Eggs", "dairy", 100, 3.66, "protein"),
    (r"\b(cheese|cheddar|mozzarella|parmesan|quesadilla|mac & cheese|macaroni)\b", "Cheese", "dairy", 45, 8.69, ""),
    (r"\b(yogurt|parfait|cottage cheese)\b", "Yogurt", "dairy", 170, 2.93, ""),
    (r"\b(oatmilk|oat milk)\b", "Oat milk", "dairy", 245, 0.89, "milk"),
    (r"\b(soymilk|soy milk)\b", "Soy milk", "dairy", 245, 0.48, "milk"),
    (r"\b(cow's milk|whole milk|2%.*milk|skim milk|chocolate milk)\b", "Milk (cow's milk)", "dairy", 245, 2.17, "milk"),

    # Grains & baked goods
    (r"\b(pizza)\b", "Wheat/Rye & Cheese blend", "grain", 115, 3.35, ""),
    (r"\b(rice|fried rice|sushi|roll)\b", "Rice", "grain", 55, 2.53, ""),
    (r"\b(oatmeal|oats|grits|chia)\b", "Oats / Maize", "grain", 45, 2.30, ""),

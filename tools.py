"""
tools.py
--------
Simulated "tools" the agent can call to gather context before writing.

In a production system these would hit real APIs (a product catalog,
a CDP / customer data platform, a brand-guidelines service). Here they
return realistic mock data so the agent loop is fully runnable without
any external dependencies.

Each function is deliberately written to mimic the shape of a real API
response (dicts / lists of dicts) so the reasoning layer stays realistic.
"""

# ---------------------------------------------------------------------------
# TOOL 1: Complementary product lookup
# ---------------------------------------------------------------------------
# Maps a purchased category to a curated set of cross-sell / complementary
# pieces. In reality this would query Mytheresa's live catalog filtered by
# availability, price band, and stylist-curated affinities.

_COMPLEMENTARY_CATALOG = {
    "Bags": [
        {"name": "Bottega Veneta Intrecciato Cardholder", "price": "€430", "type": "complementary"},
        {"name": "The Row Margaux Leather Tote", "price": "€4,990", "type": "step-up"},
        {"name": "Saint Laurent Silk Twill Scarf", "price": "€320", "type": "accessory"},
    ],
    "Shoes": [
        {"name": "Bottega Veneta Leather Care Kit", "price": "€95", "type": "care"},
        {"name": "Khaite Marfa Ankle Boots", "price": "€1,480", "type": "complementary"},
        {"name": "Wolford Tights (Editor's pick)", "price": "€55", "type": "accessory"},
    ],
    "Ready-to-Wear": [
        {"name": "Toteme Wool Tailored Trousers", "price": "€590", "type": "complementary"},
        {"name": "Loro Piana Cashmere Knit", "price": "€1,650", "type": "step-up"},
        {"name": "Jacquemus Leather Belt", "price": "€340", "type": "accessory"},
    ],
}


def get_complementary_products(category: str) -> list:
    """Return a curated list of complementary products for a purchased category."""
    return _COMPLEMENTARY_CATALOG.get(category, _COMPLEMENTARY_CATALOG["Bags"])


# ---------------------------------------------------------------------------
# TOOL 2: Brand voice / guidelines
# ---------------------------------------------------------------------------
# Returns Mytheresa's tone-of-voice rules. The agent uses these both to
# write AND to self-check its draft in the reflection step.

def get_brand_guidelines() -> dict:
    """Return Mytheresa brand voice rules used for generation and self-review."""
    return {
        "voice": [
            "Refined, confident, and warm — never salesy or loud.",
            "Speak as an insider who knows fashion, not as a discount retailer.",
            "Short, elegant sentences. Restraint signals luxury.",
        ],
        "do": [
            "Reference the specific item by name.",
            "Make the customer feel personally known.",
            "Suggest, never push. One or two complementary pieces maximum.",
        ],
        "dont": [
            "No exclamation marks, no urgency tactics ('Buy now!', 'Don't miss out!').",
            "No percentage-off or discount language — luxury rarely discounts.",
            "No generic phrases like 'valued customer' or 'thank you for your order'.",
        ],
    }


# ---------------------------------------------------------------------------
# TOOL 3: Customer history
# ---------------------------------------------------------------------------
# Returns simulated prior behavior. A real version would query a CDP for
# purchase history, browsing sessions, wishlist items, and engagement.

_CUSTOMER_DB = {
    "new": {
        "previous_purchases": [],
        "browsed_not_bought": ["Toteme Wool Coat"],
        "lifetime_value": "€1,290",
        "engagement": "First-time buyer — no prior history.",
    },
    "loyal": {
        "previous_purchases": ["Khaite Knit Dress", "Saint Laurent Sunglasses"],
        "browsed_not_bought": ["The Row Margaux Tote", "Loro Piana Scarf"],
        "lifetime_value": "€8,640",
        "engagement": "Opens ~70% of emails. Buys 3-4x per year, often at season launch.",
    },
    "VIP": {
        "previous_purchases": [
            "Bottega Veneta Pouch", "The Row Coat", "Khaite Boots", "Loro Piana Cashmere",
        ],
        "browsed_not_bought": ["Hermès-style silk scarf", "Jacquemus mini bag"],
        "lifetime_value": "€41,500",
        "engagement": "Top 1% spender. Has a personal shopping contact. Expects early access.",
    },
}


def get_customer_history(segment: str) -> dict:
    """Return simulated purchase / browsing history for a customer segment."""
    return _CUSTOMER_DB.get(segment, _CUSTOMER_DB["new"])

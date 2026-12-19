# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Base Tier Validation Delegation Board",
    "summary": "My Delegated Reviews on the tier review dashboard",
    "version": "19.0.1.0.0",
    "development_status": "Beta",
    "category": "Tools",
    "website": "https://github.com/OCA/tier-validation",
    "author": "Odoo Community Association (OCA)",
    "maintainers": ["bosd"],
    "license": "AGPL-3",
    "depends": ["base_tier_validation_delegation", "base_tier_validation_board"],
    "data": ["views/tier_review_views.xml"],
    "auto_install": True,
    "uninstall_hook": "uninstall_hook",
}

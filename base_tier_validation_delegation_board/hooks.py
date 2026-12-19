# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def uninstall_hook(env):
    """Show the menu of the delegation module again."""
    menu = env.ref(
        "base_tier_validation_delegation.menu_my_delegated_reviews",
        raise_if_not_found=False,
    )
    if menu:
        menu.active = True

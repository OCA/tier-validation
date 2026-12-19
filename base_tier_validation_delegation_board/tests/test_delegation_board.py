# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests.common import tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.base_tier_validation.tests.common import CommonTierValidation

from ..hooks import uninstall_hook


@tagged("post_install", "-at_install")
class TestDelegationBoard(CommonTierValidation):
    def test_menu_on_dashboard(self):
        menu = self.env.ref(
            "base_tier_validation_delegation_board.menu_my_delegated_reviews"
        )
        self.assertEqual(
            menu.parent_id,
            self.env.ref("base_tier_validation_board.menu_tier_reviews_root"),
        )
        self.assertFalse(
            self.env.ref(
                "base_tier_validation_delegation.menu_my_delegated_reviews"
            ).active
        )

    def test_delegated_reviews(self):
        replacer = self.env["res.users"].create(
            {"name": "Replacer", "login": "replacer_board"}
        )
        self.test_user_1.write(
            {"on_holiday": True, "validation_replacer_id": replacer.id}
        )
        self.test_record.with_user(self.test_user_2).request_validation()
        review = self.test_record.review_ids
        action = self.env.ref(
            "base_tier_validation_delegation_board.action_my_delegated_reviews"
        )
        domain = safe_eval(action.domain, {"uid": self.test_user_1.id})
        self.assertIn(review, self.env["tier.review"].search(domain))
        list_view = self.env.ref(
            "base_tier_validation_board.tier_review_view_list_board"
        )
        arch = self.env["tier.review"].get_view(list_view.id, "list")["arch"]
        self.assertIn('name="delegated_by_ids"', arch)
        search = self.env["tier.review"].get_view(action.search_view_id.id, "search")[
            "arch"
        ]
        self.assertIn('name="state_pending"', search)

    def test_uninstall_hook(self):
        menu = self.env.ref("base_tier_validation_delegation.menu_my_delegated_reviews")
        uninstall_hook(self.env)
        self.assertTrue(menu.active)

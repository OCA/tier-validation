# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests.common import tagged

from .common import CommonTierValidation


@tagged("post_install", "-at_install")
class TestTierDefinitionChange(CommonTierValidation):
    """Changing who reviews on a tier definition: open reviews follow it and
    their documents get a note, closed reviews keep who was asked."""

    def _notes(self, record):
        return record.message_ids.filtered(
            lambda m: m.subtype_id == self.env.ref("mail.mt_note")
            and "tier definition" in (m.body or "")
        )

    def _to_group(self, definitions):
        definitions.write(
            {"review_type": "group", "reviewer_group_id": self.test_group.id}
        )

    def test_closed_review_keeps_reviewers(self):
        self.test_record.with_user(self.test_user_2).request_validation()
        self.test_record.with_user(self.test_user_1).validate_tier()
        review = self.test_record.review_ids
        self.assertEqual(review.status, "approved")
        self.assertEqual(review.todo_by, "John")
        self._to_group(self.definition_1)
        self.assertEqual(review.reviewer_ids, self.test_user_1)
        self.assertEqual(review.todo_by, "John")
        self.assertFalse(self._notes(self.test_record))

    def test_closed_review_keeps_group_members(self):
        """Members added to the group later were not asked to review."""
        self._to_group(self.definition_1)
        self.test_record.with_user(self.test_user_2).request_validation()
        self.test_record.with_user(self.test_user_1).validate_tier()
        review = self.test_record.review_ids
        self.test_group.user_ids = [Command.link(self.test_user_3_multi_company.id)]
        self.assertEqual(review.reviewer_ids, self.test_user_1 | self.test_user_2)

    def test_open_review_follows_definition_with_note(self):
        self.test_record.with_user(self.test_user_2).request_validation()
        review = self.test_record.review_ids
        self._to_group(self.definition_1)
        self.assertEqual(review.reviewer_ids, self.test_user_1 | self.test_user_2)
        note = self._notes(self.test_record)
        self.assertEqual(len(note), 1)
        self.assertIn("John", note.body)
        self.assertIn("Group TestGroup", note.body)

    def test_one_note_per_document(self):
        other = self._create_tier_definition(
            model_id=self.tester_model.id,
            review_type="individual",
            reviewer_id=self.test_user_2.id,
            definition_domain="[('test_field', '=', 1.0)]",
            sequence=40,
        )
        self.test_record.with_user(self.test_user_2).request_validation()
        self.assertEqual(len(self.test_record.review_ids), 2)
        (self.definition_1 | other).reviewer_id = self.test_user_3_multi_company
        note = self._notes(self.test_record)
        self.assertEqual(len(note), 1)
        self.assertEqual(note.body.count("<li>"), 2)

    def test_no_note_without_reviewer_change(self):
        self.test_record.with_user(self.test_user_2).request_validation()
        self.definition_1.write({"name": "Renamed", "sequence": 50})
        # Same reviewer again: nothing changes for the review
        self.definition_1.reviewer_id = self.test_user_1
        self.assertFalse(self._notes(self.test_record))

    def test_no_note_without_chatter(self):
        """Documents without chatter follow the definition, without note."""
        self.test_record_2.with_user(self.test_user_2).request_validation()
        review = self.test_record_2.review_ids.filtered(
            lambda r: r.definition_id == self.definition_7
        )
        self.assertTrue(review)
        self.definition_7.reviewer_id = self.test_user_2
        self.assertEqual(review.reviewer_ids, self.test_user_2)

    def test_new_group_user_joins_open_reviews_only(self):
        for sequence in (40, 50):
            self.tier_def_obj.create(
                {
                    "model_id": self.tester_model.id,
                    "review_type": "group",
                    "reviewer_group_id": self.test_group.id,
                    "definition_domain": "[('test_field', '=', 2.5)]",
                    "approve_sequence": True,
                    "sequence": sequence,
                }
            )
        closed_record = self.test_model.create({"test_field": 2.5})
        closed_record.with_user(self.test_user_2).request_validation()
        closed_record.with_user(self.test_user_1).reject_tier()
        rejected, cancelled = closed_record.review_ids
        self.assertEqual((rejected.status, cancelled.status), ("rejected", "cancel"))
        open_record = self.test_model.create({"test_field": 2.5})
        open_record.with_user(self.test_user_2).request_validation()
        pending, waiting = open_record.review_ids
        self.assertEqual((pending.status, waiting.status), ("pending", "waiting"))
        new_user = self.test_user_2.copy()
        self.assertNotIn(new_user, rejected.reviewer_ids)
        self.assertNotIn(new_user, cancelled.reviewer_ids)
        self.assertIn(new_user, pending.reviewer_ids)
        self.assertIn(new_user, waiting.reviewer_ids)

    def test_closed_review_keeps_archived_reviewer(self):
        self.test_record.with_user(self.test_user_2).request_validation()
        self.test_record.with_user(self.test_user_1).validate_tier()
        review = self.test_record.review_ids
        self.assertEqual(review.todo_by, "John")
        self.test_user_1.active = False
        self.definition_1.reviewer_id = self.test_user_2
        self.env.flush_all()
        self.assertEqual(review.todo_by, "John")
        self.assertEqual(
            review.with_context(active_test=False).reviewer_ids, self.test_user_1
        )

    def test_new_group_user_queries(self):
        """Closed reviews add no queries when a user joins the reviewer group."""
        definition = self.tier_def_obj.create(
            {
                "model_id": self.tester_model.id,
                "review_type": "group",
                "reviewer_group_id": self.test_group.id,
                "definition_domain": "[('test_field', '=', 2.5)]",
            }
        )
        review_vals = {
            "model": self.test_model._name,
            "res_id": self.test_record.id,
            "definition_id": definition.id,
            "status": "approved",
        }

        def add_user_queries():
            self.env.flush_all()
            self.env.invalidate_all()
            before = self.env.cr.sql_log_count
            self.test_group.user_ids += self.test_user_3_multi_company
            self.env.flush_all()
            return self.env.cr.sql_log_count - before

        self.env["tier.review"].create(review_vals)
        few_reviews_queries = add_user_queries()
        self.test_group.user_ids -= self.test_user_3_multi_company
        self.env["tier.review"].create([review_vals] * 20)
        self.assertLessEqual(add_user_queries(), few_reviews_queries)

    def test_review_created_closed(self):
        """A review created already closed gets its reviewers."""
        review = self.env["tier.review"].create(
            {
                "model": self.test_model._name,
                "res_id": self.test_record.id,
                "definition_id": self.definition_1.id,
                "status": "approved",
            }
        )
        self.assertEqual(review.reviewer_ids, self.test_user_1)
        self.assertEqual(review.todo_by, "John")

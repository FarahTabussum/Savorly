from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from home.models import Profile

from .models import Comment, Like, Notification, recipe


class ChefRecipeTests(TestCase):
    def setUp(self):
        self.chef = User.objects.create_user(
            username="chef_recipe",
            password="Savorly123!",
        )
        Profile.objects.create(
            user=self.chef,
            role=Profile.Role.CHEF,
            chef_approval_status=Profile.ChefApprovalStatus.APPROVED,
        )
        self.client.force_login(self.chef)

    def test_chef_can_see_add_recipe_form_and_table_link(self):
        response = self.client.get(reverse("recipes"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "recipe.html")
        self.assertContains(response, 'class="site-navbar"', count=1)
        self.assertContains(response, "Add Recipe")
        self.assertContains(response, "Chef's Table")
        self.assertContains(response, reverse("recipes"))
        self.assertContains(response, reverse("chefs_table"))

    def test_recipe_name_and_description_are_required(self):
        response = self.client.post(reverse("recipes"), {})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(recipe.objects.count(), 0)
        self.assertContains(response, "This field is required.")

    def test_recipe_can_be_added_without_image_and_redirects_to_table(self):
        response = self.client.post(
            reverse("recipes"),
            {
                "recipe_name": "Tomato Soup",
                "recipe_description": "A warm and simple soup.",
            },
        )

        self.assertRedirects(response, reverse("chefs_table"))
        added_recipe = recipe.objects.get()
        self.assertEqual(added_recipe.name, "Tomato Soup")
        self.assertEqual(added_recipe.recipe_description, "A warm and simple soup.")
        self.assertEqual(added_recipe.posted_by, self.chef)
        self.assertFalse(added_recipe.recipe_image)

    def test_table_lists_added_recipes(self):
        recipe.objects.create(
            name="Lemon Cake",
            recipe_description="Bright and soft.",
        )

        response = self.client.get(reverse("chefs_table"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chefs_table.html")
        self.assertContains(response, 'class="site-navbar"', count=1)
        self.assertContains(response, "Chef's Table")
        self.assertContains(response, reverse("recipes"))
        self.assertContains(response, "Lemon Cake")
        self.assertContains(response, "<strong>Lemon Cake</strong>")
        self.assertContains(
            response,
            reverse("recipe_details", args=[recipe.objects.get().pk]),
        )
        self.assertContains(response, "Bright and soft.")
        self.assertContains(response, "No image")

    def test_table_description_is_limited_to_thirty_words(self):
        description = " ".join(f"word{number}" for number in range(1, 41))
        recipe.objects.create(name="Long Recipe", recipe_description=description)

        response = self.client.get(reverse("chefs_table"))

        expected_preview = " ".join(f"word{number}" for number in range(1, 31))
        self.assertContains(response, expected_preview)

        content = response.content.decode()
        # The visible preview stops after thirty words...
        visible_cell = content.split('class="chefs-table__description"', 1)[1]
        visible_cell = visible_cell.split("</td>", 1)[0]
        self.assertNotIn("word31", visible_cell)
        # ...while the full text stays available for the ingredient search.
        self.assertIn(f'data-description="{description}"', content)

    def test_recipe_details_shows_complete_recipe_in_order(self):
        description = " ".join(f"word{number}" for number in range(1, 41))
        recipe_item = recipe.objects.create(
            name="Detailed Recipe",
            recipe_description=description,
            posted_by=self.chef,
        )

        response = self.client.get(
            reverse("recipe_details", args=[recipe_item.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "recipe_details.html")
        self.assertContains(response, 'class="site-navbar"', count=1)
        self.assertEqual(response.context["recipe"], recipe_item)
        self.assertContains(response, description)
        self.assertContains(response, "Posted by")
        self.assertContains(response, self.chef.username)
        self.assertContains(response, "No image")

        content = response.content.decode()
        name_position = content.index("<h1>Detailed Recipe</h1>")
        image_position = content.index("recipe-details-media")
        description_position = content.index("recipe-details-description")
        self.assertLess(name_position, image_position)
        self.assertLess(image_position, description_position)

    def test_chef_can_open_update_page_for_own_recipe(self):
        recipe_item = recipe.objects.create(
            name="Recipe to update",
            recipe_description="The original description.",
            posted_by=self.chef,
        )

        response = self.client.get(
            reverse("update_recipe", args=[recipe_item.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "update_recipe.html")
        self.assertContains(response, 'class="site-navbar"', count=1)
        self.assertContains(response, "Update Recipe")
        self.assertContains(response, "Recipe to update")
        self.assertContains(response, "The original description.")

    def test_chef_can_update_own_recipe_without_replacing_image(self):
        recipe_item = recipe.objects.create(
            name="Recipe to update",
            recipe_description="The original description.",
            posted_by=self.chef,
        )

        response = self.client.post(
            reverse("update_recipe", args=[recipe_item.pk]),
            {
                "recipe_name": "Updated recipe",
                "recipe_description": "The updated description.",
            },
        )

        self.assertRedirects(response, reverse("chefs_table"))
        recipe_item.refresh_from_db()
        self.assertEqual(recipe_item.name, "Updated recipe")
        self.assertEqual(
            recipe_item.recipe_description,
            "The updated description.",
        )
        self.assertEqual(recipe_item.posted_by, self.chef)

    def test_chef_cannot_update_another_chefs_recipe(self):
        other_chef = User.objects.create_user(
            username="other_recipe_chef",
            password="Savorly123!",
        )
        Profile.objects.create(
            user=other_chef,
            role=Profile.Role.CHEF,
            chef_approval_status=Profile.ChefApprovalStatus.APPROVED,
        )
        recipe_item = recipe.objects.create(
            name="Private recipe",
            recipe_description="This description must not change.",
            posted_by=other_chef,
        )

        response = self.client.get(
            reverse("update_recipe", args=[recipe_item.pk])
        )

        self.assertEqual(response.status_code, 404)
        recipe_item.refresh_from_db()
        self.assertEqual(recipe_item.name, "Private recipe")

    def test_non_chef_cannot_manage_recipes(self):
        user = User.objects.create_user(
            username="regular_recipe_user",
            password="Savorly123!",
        )
        Profile.objects.create(user=user, role=Profile.Role.USER)
        self.client.force_login(user)

        response = self.client.get(reverse("recipes"))

        self.assertRedirects(response, reverse("home"))

        existing_recipe = recipe.objects.create(
            name="Chef only",
            recipe_description="This page is chef only.",
        )
        # Everyone can browse a recipe's details read-only...
        details_response = self.client.get(
            reverse("recipe_details", args=[existing_recipe.pk])
        )
        self.assertEqual(details_response.status_code, 200)
        # ...but nobody but a chef can add recipes.
        response = self.client.post(
            reverse("recipes"),
            {
                "recipe_name": "Should not be added",
                "recipe_description": "This must be rejected.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(recipe.objects.count(), 1)


class InteractionNotificationTests(TestCase):
    """Like / comment / reply on a recipe, and the notifications they create."""

    def setUp(self):
        self.chef = User.objects.create_user(
            username="notif_chef",
            password="Savorly123!",
        )
        Profile.objects.create(
            user=self.chef,
            role=Profile.Role.CHEF,
            chef_approval_status=Profile.ChefApprovalStatus.APPROVED,
        )
        self.reader = User.objects.create_user(
            username="notif_reader",
            password="Savorly123!",
        )
        Profile.objects.create(user=self.reader, role=Profile.Role.USER)
        self.other = User.objects.create_user(
            username="notif_other",
            password="Savorly123!",
        )
        Profile.objects.create(user=self.other, role=Profile.Role.USER)

        self.recipe_item = recipe.objects.create(
            name="Notify Soup",
            recipe_description="A soup that pings everyone.",
            posted_by=self.chef,
        )
        self.details_url = reverse("recipe_details", args=[self.recipe_item.pk])

    def _post(self, user, url, data=None):
        """POST as `user` the way site.js does (XHR, JSON response expected)."""
        self.client.force_login(user)
        return self.client.post(
            url,
            data or {},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )

    def _reply(self, author, parent, text):
        response = self._post(
            author,
            self.details_url,
            {
                "action": "comment",
                "comment_text": text,
                "parent_id": parent.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        return Comment.objects.get(pk=response.json()["comment"]["id"])

    def test_comment_notifies_recipe_chef_only(self):
        response = self._post(
            self.reader,
            self.details_url,
            {"action": "comment", "comment_text": "Lovely soup!"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["comment"]["username"], "notif_reader")

        chef_notice = self.chef.notifications.get()
        self.assertEqual(
            chef_notice.notification_type,
            Notification.NotificationType.COMMENT,
        )
        self.assertEqual(chef_notice.sender, self.reader)
        self.assertEqual(chef_notice.recipe, self.recipe_item)
        self.assertEqual(chef_notice.text, "Lovely soup!")
        self.assertFalse(self.reader.notifications.exists())

    def test_reply_notifies_parent_author_and_recipe_chef(self):
        top_level = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.reader,
            text="How long does it simmer?",
        )

        reply = self._reply(self.other, top_level, "Ten minutes.")

        # The comment's author hears about the reply...
        reply_notice = self.reader.notifications.get()
        self.assertEqual(
            reply_notice.notification_type,
            Notification.NotificationType.REPLY,
        )
        self.assertEqual(reply_notice.sender, self.other)
        self.assertEqual(reply_notice.comment, reply)
        # ...the chef hears about the new comment on their recipe...
        chef_notice = self.chef.notifications.get()
        self.assertEqual(
            chef_notice.notification_type,
            Notification.NotificationType.COMMENT,
        )
        self.assertEqual(chef_notice.comment, reply)
        # ...and the person who replied never notifies themselves.
        self.assertFalse(self.other.notifications.exists())

    def test_chefs_own_reply_only_notifies_the_commenter(self):
        top_level = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.reader,
            text="Too salty?",
        )

        self._reply(self.chef, top_level, "Add a pinch of sugar.")

        reply_notice = self.reader.notifications.get()
        self.assertEqual(
            reply_notice.notification_type,
            Notification.NotificationType.REPLY,
        )
        # The chef is both sender and recipe owner: one notification per
        # event, and never one to themselves.
        self.assertFalse(self.chef.notifications.exists())

    def test_like_notifies_recipe_chef_exactly_once(self):
        first = self._post(self.reader, self.details_url, {"action": "like"})
        self.assertEqual(
            first.json(),
            {"likes_count": 1, "user_has_liked": True},
        )

        # Liking again must not send a second notification.
        again = self._post(self.reader, self.details_url, {"action": "like"})
        self.assertEqual(
            again.json(),
            {"likes_count": 1, "user_has_liked": True},
        )

        like_notice = self.chef.notifications.get()
        self.assertEqual(
            like_notice.notification_type,
            Notification.NotificationType.LIKE,
        )
        self.assertEqual(self.chef.notifications.count(), 1)

    def test_deleting_comment_cascades_its_notifications_only(self):
        # An unrelated like notification for the chef (no comment attached).
        self._post(self.other, self.details_url, {"action": "like"})
        # The parent comment comes through the view, so the chef is notified
        # about it as well.
        created = self._post(
            self.reader,
            self.details_url,
            {"action": "comment", "comment_text": "First comment!"},
        )
        parent = Comment.objects.get(pk=created.json()["comment"]["id"])
        self._reply(self.other, parent, "A reply to it.")

        self.assertEqual(self.chef.notifications.count(), 3)
        self.assertEqual(self.reader.notifications.count(), 1)

        response = self._post(
            self.reader,
            self.details_url,
            {"action": "delete_comment", "comment_id": parent.pk},
        )

        # The reply goes with the parent, so two comments are reported gone.
        self.assertEqual(
            response.json(),
            {"deleted": True, "id": str(parent.pk), "removed": 2},
        )
        self.assertFalse(Comment.objects.exists())
        # Every notification that pointed at those comments is gone too...
        self.assertFalse(self.reader.notifications.exists())
        survivor = self.chef.notifications.get()
        # ...while the comment-free like notification survives.
        self.assertEqual(
            survivor.notification_type,
            Notification.NotificationType.LIKE,
        )

    def test_user_cannot_delete_another_users_comment(self):
        foreign_comment = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.other,
            text="Someone else's words.",
        )

        response = self._post(
            self.reader,
            self.details_url,
            {"action": "delete_comment", "comment_id": foreign_comment.pk},
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=foreign_comment.pk).exists())

    def test_mark_notification_read_returns_comment_anchor(self):
        top_level = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.reader,
            text="Where do I buy this?",
        )
        self._reply(self.other, top_level, "Any grocer.")
        notice = self.reader.notifications.get()

        response = self._post(
            self.reader,
            reverse("mark_notification_read", args=[notice.pk]),
        )

        payload = response.json()
        self.assertTrue(payload["read"])
        self.assertEqual(payload["unread_count"], 0)
        self.assertEqual(payload["comment_id"], top_level.replies.get().pk)
        self.assertEqual(payload["notification_type"], "reply")
        notice.refresh_from_db()
        self.assertTrue(notice.is_read)

    def test_non_chef_sees_notifications_page_and_unread_count(self):
        top_level = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.reader,
            text="Looks delicious.",
        )
        self._reply(self.other, top_level, "It is!")

        self.client.force_login(self.reader)
        page = self.client.get(reverse("notifications"))

        self.assertEqual(page.status_code, 200)
        self.assertTemplateUsed(page, "notifications.html")
        self.assertContains(page, "notif_other")

        count = self.client.get(reverse("unread_notification_count"))
        self.assertEqual(count.json(), {"count": 1})

        # Marking everything read drains the bell badge.
        self.client.post(reverse("mark_notifications_read"))
        count = self.client.get(reverse("unread_notification_count"))
        self.assertEqual(count.json(), {"count": 0})

    def test_delete_notification_removes_only_own_card(self):
        top_level = Comment.objects.create(
            recipe=self.recipe_item,
            user=self.reader,
            text="Following this one.",
        )
        self._reply(self.other, top_level, "Same here.")
        notice = self.reader.notifications.get()

        # Another user cannot delete it.
        blocked = self._post(
            self.other,
            reverse("delete_notification", args=[notice.pk]),
        )
        self.assertEqual(blocked.status_code, 404)
        self.assertTrue(Notification.objects.filter(pk=notice.pk).exists())

        response = self._post(
            self.reader,
            reverse("delete_notification", args=[notice.pk]),
        )

        self.assertEqual(
            response.json(),
            {"deleted": True, "id": notice.pk, "unread_count": 0},
        )
        self.assertFalse(Notification.objects.filter(pk=notice.pk).exists())

"""Tests for the 'My Saved Recipes' bookmark feature.

Bookmarks are private and silent: any signed-in user (chef or regular
user) can save recipes, saving never notifies anyone, and saved lists
are per-user.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from home.models import Profile

from .models import Bookmark, Notification, recipe


class BookmarkTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="reader",
            password="Savorly123!",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="Savorly123!",
        )
        self.chef = User.objects.create_user(
            username="chef",
            password="Savorly123!",
        )
        Profile.objects.create(
            user=self.chef,
            role=Profile.Role.CHEF,
            chef_approval_status=Profile.ChefApprovalStatus.APPROVED,
        )
        self.recipe = recipe.objects.create(
            name="Tomato Soup",
            recipe_description="A warm and simple soup.",
            posted_by=self.chef,
        )

    # --- model basics -------------------------------------------------
    def test_bookmark_str(self):
        bookmark = Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.assertEqual(str(bookmark), "reader saved Tomato Soup")

    def test_user_related_name_saved_recipes(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.assertEqual(self.user.saved_recipes.count(), 1)
        self.assertEqual(self.recipe.bookmarks.count(), 1)

    # --- saving -------------------------------------------------------
    def test_regular_user_can_save_recipe(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("save_recipe", args=[self.recipe.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response, reverse("recipe_details", args=[self.recipe.pk])
        )
        self.assertTrue(
            Bookmark.objects.filter(recipe=self.recipe, user=self.user).exists()
        )

    def test_chef_can_save_recipe(self):
        self.client.force_login(self.chef)
        response = self.client.post(reverse("save_recipe", args=[self.recipe.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Bookmark.objects.filter(recipe=self.recipe, user=self.chef).exists()
        )

    def test_chef_can_save_own_recipe(self):
        self.client.force_login(self.chef)
        self.client.post(reverse("save_recipe", args=[self.recipe.pk]))
        self.assertTrue(
            Bookmark.objects.filter(recipe=self.recipe, user=self.chef).exists()
        )

    def test_anonymous_user_cannot_save(self):
        response = self.client.post(reverse("save_recipe", args=[self.recipe.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_save_is_idempotent(self):
        self.client.force_login(self.user)
        self.client.post(reverse("save_recipe", args=[self.recipe.pk]))
        self.client.post(reverse("save_recipe", args=[self.recipe.pk]))

        self.assertEqual(
            Bookmark.objects.filter(recipe=self.recipe, user=self.user).count(), 1
        )

    def test_save_unknown_recipe_404(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("save_recipe", args=[9999]))
        self.assertEqual(response.status_code, 404)

    def test_save_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("save_recipe", args=[self.recipe.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_saving_does_not_send_notification(self):
        self.client.force_login(self.user)
        self.client.post(reverse("save_recipe", args=[self.recipe.pk]))
        self.assertEqual(Notification.objects.count(), 0)

    def test_saving_does_not_affect_like_count(self):
        self.client.force_login(self.user)
        self.client.post(reverse("save_recipe", args=[self.recipe.pk]))
        self.assertEqual(self.recipe.likes.count(), 0)

    # --- unsaving -----------------------------------------------------
    def test_user_can_unsave_recipe(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.client.force_login(self.user)
        response = self.client.post(reverse("unsave_recipe", args=[self.recipe.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Bookmark.objects.filter(recipe=self.recipe, user=self.user).exists()
        )

    def test_unsave_when_not_saved_is_noop(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("unsave_recipe", args=[self.recipe.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_unsave_only_removes_own_bookmark(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        Bookmark.objects.create(recipe=self.recipe, user=self.other_user)

        self.client.force_login(self.user)
        self.client.post(reverse("unsave_recipe", args=[self.recipe.pk]))

        self.assertFalse(
            Bookmark.objects.filter(recipe=self.recipe, user=self.user).exists()
        )
        self.assertTrue(
            Bookmark.objects.filter(recipe=self.recipe, user=self.other_user).exists()
        )

    def test_anonymous_user_cannot_unsave(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        response = self.client.post(reverse("unsave_recipe", args=[self.recipe.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertEqual(Bookmark.objects.count(), 1)

    def test_unsave_requires_post(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.client.force_login(self.user)
        response = self.client.get(reverse("unsave_recipe", args=[self.recipe.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Bookmark.objects.count(), 1)

    # --- safe redirects -----------------------------------------------
    def test_safe_internal_next_is_used(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("save_recipe", args=[self.recipe.pk]),
            {"next": reverse("saved_recipes")},
        )
        self.assertRedirects(response, reverse("saved_recipes"))

    def test_unsafe_next_falls_back_to_recipe(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("save_recipe", args=[self.recipe.pk]),
            {"next": "https://evil.example.com/phish"},
        )
        self.assertRedirects(
            response, reverse("recipe_details", args=[self.recipe.pk])
        )

    def test_unsave_safe_internal_next_is_used(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("unsave_recipe", args=[self.recipe.pk]),
            {"next": reverse("saved_recipes")},
        )
        self.assertRedirects(response, reverse("saved_recipes"))

    # --- saved page ---------------------------------------------------
    def test_saved_page_requires_login(self):
        response = self.client.get(reverse("saved_recipes"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_saved_page_lists_only_own_saved_recipes(self):
        other_recipe = recipe.objects.create(
            name="Lemon Cake",
            recipe_description="Bright and soft.",
            posted_by=self.chef,
        )
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        Bookmark.objects.create(recipe=other_recipe, user=self.other_user)

        self.client.force_login(self.user)
        response = self.client.get(reverse("saved_recipes"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "saved_recipes.html")
        self.assertContains(response, "Tomato Soup")
        self.assertNotContains(response, "Lemon Cake")

    def test_saved_page_newest_saved_first(self):
        second = recipe.objects.create(
            name="Zucchini Noodles",
            recipe_description="Light pasta.",
            posted_by=self.chef,
        )
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        Bookmark.objects.create(recipe=second, user=self.user)

        self.client.force_login(self.user)
        response = self.client.get(reverse("saved_recipes"))

        body = response.content.decode()
        self.assertLess(body.index("Zucchini Noodles"), body.index("Tomato Soup"))

    def test_saved_page_empty_state(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("saved_recipes"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "haven't saved any recipes yet")

    def test_saved_page_remove_button_removes_bookmark(self):
        bookmark = Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("unsave_recipe", args=[self.recipe.pk]),
            {"next": reverse("saved_recipes")},
        )

        self.assertRedirects(response, reverse("saved_recipes"))
        self.assertFalse(Bookmark.objects.filter(pk=bookmark.pk).exists())

    def test_available_to_chefs_and_regular_users_on_page(self):
        for account in (self.user, self.chef):
            self.client.force_login(account)
            response = self.client.get(reverse("saved_recipes"))
            self.assertEqual(response.status_code, 200)

    # --- recipe detail integration ------------------------------------
    def test_recipe_detail_shows_save_button(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("recipe_details", args=[self.recipe.pk]))

        self.assertContains(response, reverse("save_recipe", args=[self.recipe.pk]))
        self.assertContains(response, "Save recipe")

    def test_recipe_detail_shows_saved_state(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.client.force_login(self.user)
        response = self.client.get(reverse("recipe_details", args=[self.recipe.pk]))

        self.assertContains(response, reverse("unsave_recipe", args=[self.recipe.pk]))
        self.assertContains(response, "Saved")

    def test_saved_state_is_per_user(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.other_user)
        self.client.force_login(self.user)
        response = self.client.get(reverse("recipe_details", args=[self.recipe.pk]))

        # Another user's bookmark must not mark this user's button as saved.
        self.assertContains(response, reverse("save_recipe", args=[self.recipe.pk]))
        self.assertNotContains(
            response, reverse("unsave_recipe", args=[self.recipe.pk])
        )

    # --- cleanup ------------------------------------------------------
    def test_bookmarks_removed_when_recipe_deleted(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.recipe.delete()
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_bookmarks_removed_when_user_deleted(self):
        Bookmark.objects.create(recipe=self.recipe, user=self.user)
        self.user.delete()
        self.assertEqual(Bookmark.objects.count(), 0)

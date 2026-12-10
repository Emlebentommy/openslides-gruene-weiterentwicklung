# GRUENE: Eigene Seiten (Wunsch 5)
from typing import Any, cast
from unittest.mock import MagicMock

from openslides_backend.action.actions.gruene_custom_page.content import (
    gruene_replace_content_ids,
)
from openslides_backend.permissions.permissions import Permissions
from openslides_backend.shared.export_helper import export_meeting
from tests.system.action.base import BaseActionTestCase

TEXT = {"type": "text", "text": "<p>Willkommen <strong>zur LDK</strong></p>"}


class GrueneCustomPageBase(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()
        self.create_meeting(4)
        self.set_models(
            {
                # 11: public picture, 12: PDF for group 3, 13: picture only
                # for the admins (group 2), 14: folder, 15: other meeting
                "mediafile/1": self.file("Logo", "image/png", "logo.png"),
                "meeting_mediafile/11": {
                    "meeting_id": 1,
                    "mediafile_id": 1,
                    "is_public": True,
                },
                "mediafile/2": self.file("Programm", "application/pdf", "p.pdf"),
                "meeting_mediafile/12": {
                    "meeting_id": 1,
                    "mediafile_id": 2,
                    "is_public": False,
                },
                "mediafile/3": self.file("Geheim", "image/jpeg", "g.jpg"),
                "meeting_mediafile/13": {
                    "meeting_id": 1,
                    "mediafile_id": 3,
                    "is_public": False,
                },
                "mediafile/4": {
                    "title": "Ordner",
                    "owner_id": "meeting/1",
                    "is_directory": True,
                },
                "meeting_mediafile/14": {
                    "meeting_id": 1,
                    "mediafile_id": 4,
                    "is_public": True,
                },
                "mediafile/5": {
                    **self.file("Fremd", "image/png", "f.png"),
                    "owner_id": "meeting/4",
                },
                "meeting_mediafile/15": {
                    "meeting_id": 4,
                    "mediafile_id": 5,
                    "is_public": True,
                },
            }
        )
        # The access groups are stored on the side of the groups.
        self.set_models(
            {
                "group/2": {
                    "meeting_mediafile_access_group_ids": [13],
                    "meeting_mediafile_inherited_access_group_ids": [13],
                },
                "group/3": {
                    "meeting_mediafile_access_group_ids": [12],
                    "meeting_mediafile_inherited_access_group_ids": [12],
                },
            }
        )

    def file(self, title: str, mimetype: str, filename: str) -> dict[str, Any]:
        return {
            "title": title,
            "owner_id": "meeting/1",
            "is_directory": False,
            "mimetype": mimetype,
            "filename": filename,
        }

    def message(self, response: Any) -> str:
        """The error message with its arguments filled in, as the client shows it."""
        message = response.json["message"]
        for key, value in (response.json.get("message_args") or {}).items():
            message = message.replace("{{" + key + "}}", str(value))
        return cast(str, message)

    def create_page(self, **data: Any) -> Any:
        return self.request(
            "gruene_custom_page.create",
            {"title": "Hilfe", "meeting_id": 1, **data},
        )

    def as_page_manager(self, *permissions: Permissions.Mediafile) -> None:
        """Logs in a user of group 3 who may manage pages."""
        user_id = self.create_user("seiten", [3])
        self.set_group_permissions(
            3, [Permissions.GrueneCustomPage.CAN_MANAGE, *permissions]
        )
        self.login(user_id)


class GrueneCustomPageCreateTest(GrueneCustomPageBase):
    def test_create_minimal(self) -> None:
        response = self.create_page()
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1",
            {"title": "Hilfe", "meeting_id": 1, "weight": 1, "published": False},
        )
        self.assert_model_exists("meeting/1", {"gruene_custom_page_ids": [1]})

    def test_create_full(self) -> None:
        content = [
            TEXT,
            {"type": "media", "meeting_mediafile_id": 12, "caption": " Programm "},
            {
                "type": "gallery",
                "size": "small",
                "items": [
                    {"meeting_mediafile_id": 11, "url": "https://gruene.de"},
                    {"meeting_mediafile_id": 13, "caption": "Geheim"},
                ],
            },
            {"type": "html", "code": "<script>alert(1)</script>", "height": 300},
            {"type": "iframe", "url": "https://example.org/karte", "title": "Karte"},
        ]
        response = self.create_page(
            title="  Sponsoren ",
            icon="handshake",
            published=True,
            group_ids=[1, 3],
            content=content,
        )
        self.assert_status_code(response, 200)
        page = self.assert_model_exists(
            "gruene_custom_page/1",
            {
                "title": "Sponsoren",
                "icon": "handshake",
                "published": True,
                "group_ids": [1, 3],
                "meeting_mediafile_ids": [11, 12, 13],
            },
        )
        self.assertEqual(
            page["content"],
            [
                TEXT,
                {"type": "media", "meeting_mediafile_id": 12, "caption": "Programm"},
                {
                    "type": "gallery",
                    "size": "small",
                    "items": [
                        {"meeting_mediafile_id": 11, "url": "https://gruene.de"},
                        {"meeting_mediafile_id": 13, "caption": "Geheim"},
                    ],
                },
                {"type": "html", "code": "<script>alert(1)</script>", "height": 300},
                {
                    "type": "iframe",
                    "url": "https://example.org/karte",
                    "title": "Karte",
                },
            ],
        )
        self.assert_model_exists(
            "meeting_mediafile/12", {"gruene_custom_page_ids": [1]}
        )
        self.assert_model_exists("group/3", {"gruene_custom_page_ids": [1]})

    def test_create_weight(self) -> None:
        self.create_page()
        self.request("gruene_custom_page.create", {"title": "Andere", "meeting_id": 4})
        response = self.create_page(title="Sponsoren")
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_custom_page/3", {"weight": 2})

    def test_text_is_cleaned(self) -> None:
        response = self.create_page(
            content=[{"type": "text", "text": "<p>Hallo<script>alert(1)</script></p>"}]
        )
        self.assert_status_code(response, 200)
        page = self.get_model("gruene_custom_page/1")
        self.assertNotIn("<script>", page["content"][0]["text"])
        self.assertIn("Hallo", page["content"][0]["text"])

    def test_empty_title(self) -> None:
        response = self.create_page(title="   ")
        self.assert_status_code(response, 400)
        self.assertIn("A page needs a title.", response.json["message"])

    def test_invalid_icon(self) -> None:
        response = self.create_page(icon="<b>")
        self.assert_status_code(response, 400)
        self.assertEqual("The icon <b> is not valid.", self.message(response))

    def test_group_of_other_meeting(self) -> None:
        response = self.create_page(group_ids=[4])
        self.assert_status_code(response, 400)

    def assert_content_error(self, content: Any, message: str) -> None:
        response = self.create_page(content=content)
        self.assert_status_code(response, 400)
        self.assertEqual(message, self.message(response))
        self.assert_model_not_exists("gruene_custom_page/1")

    def test_content_not_a_list(self) -> None:
        self.assert_content_error(
            {"type": "text"}, "The content of a page must be a list of blocks."
        )

    def test_too_many_blocks(self) -> None:
        self.assert_content_error([TEXT] * 101, "A page can have at most 100 blocks.")

    def test_unknown_type(self) -> None:
        self.assert_content_error(
            [TEXT, {"type": "video"}], "Block 2 has an unknown type: video"
        )

    def test_block_without_type(self) -> None:
        self.assert_content_error(["text"], "Block 1 is not valid.")

    def test_unknown_property(self) -> None:
        self.assert_content_error(
            [{"type": "text", "text": "", "style": "x", "onclick": "y"}],
            "Block 1 has unknown properties: onclick, style",
        )

    def test_media_without_file(self) -> None:
        self.assert_content_error([{"type": "media"}], "Block 1 needs a file.")

    def test_file_of_other_meeting(self) -> None:
        self.assert_content_error(
            [{"type": "media", "meeting_mediafile_id": 15}],
            "The file 15 in block 1 does not exist in this meeting.",
        )

    def test_unknown_file(self) -> None:
        self.assert_content_error(
            [{"type": "media", "meeting_mediafile_id": 99}],
            "The file 99 in block 1 does not exist in this meeting.",
        )

    def test_folder(self) -> None:
        self.assert_content_error(
            [{"type": "media", "meeting_mediafile_id": 14}],
            "The file in block 1 is a folder.",
        )

    def test_gallery_only_pictures(self) -> None:
        self.assert_content_error(
            [TEXT, {"type": "gallery", "items": [{"meeting_mediafile_id": 12}]}],
            "Block 2 only accepts pictures.",
        )

    def test_gallery_size(self) -> None:
        self.assert_content_error(
            [{"type": "gallery", "items": [], "size": "huge"}],
            "The size of block 1 must be small, medium or large.",
        )

    def test_empty_gallery(self) -> None:
        response = self.create_page(content=[{"type": "gallery"}])
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1",
            {"content": [{"type": "gallery", "size": "medium", "items": []}]},
        )

    def test_iframe_url(self) -> None:
        for url in ["javascript:alert(1)", "/system/media", "https://", "ftp://x.de"]:
            self.assert_content_error(
                [{"type": "iframe", "url": url}],
                "The address in block 1 must start with http:// or https://.",
            )
        self.assert_content_error([{"type": "iframe"}], "Block 1 needs an address.")

    def test_gallery_link(self) -> None:
        self.assert_content_error(
            [
                {
                    "type": "gallery",
                    "items": [{"meeting_mediafile_id": 11, "url": "data:text/html,x"}],
                }
            ],
            "The address in block 1 must start with http:// or https://.",
        )

    def test_height(self) -> None:
        for height in [10, 6000, "300", True]:
            self.assert_content_error(
                [{"type": "html", "code": "", "height": height}],
                "The height in block 1 must be between 50 and 5000 pixels.",
            )

    def test_caption_too_long(self) -> None:
        self.assert_content_error(
            [{"type": "media", "meeting_mediafile_id": 11, "caption": "x" * 501}],
            "The caption in block 1 is too long (at most 500 characters).",
        )

    def test_code_too_long(self) -> None:
        self.assert_content_error(
            [{"type": "html", "code": "x" * 200_001}],
            "The code of block 1 is too long (at most 200000 characters).",
        )


class GrueneCustomPageFileAccessTest(GrueneCustomPageBase):
    def test_manager_without_file_permission(self) -> None:
        self.as_page_manager()
        response = self.create_page(content=[TEXT])
        self.assert_status_code(response, 200)
        response = self.create_page(
            content=[{"type": "media", "meeting_mediafile_id": 11}]
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            "You may not use the file Logo in block 1.", self.message(response)
        )

    def test_files_the_manager_can_see(self) -> None:
        self.as_page_manager(Permissions.Mediafile.CAN_SEE)
        response = self.create_page(
            content=[
                {"type": "media", "meeting_mediafile_id": 11},
                {"type": "media", "meeting_mediafile_id": 12},
            ]
        )
        self.assert_status_code(response, 200)
        response = self.create_page(
            content=[{"type": "media", "meeting_mediafile_id": 13}]
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            "You may not use the file Geheim in block 1.", self.message(response)
        )

    def test_file_manager_may_use_all_files(self) -> None:
        self.as_page_manager(Permissions.Mediafile.CAN_MANAGE)
        response = self.create_page(
            content=[{"type": "media", "meeting_mediafile_id": 13}]
        )
        self.assert_status_code(response, 200)

    def test_files_on_the_page_stay_allowed(self) -> None:
        self.create_page(content=[{"type": "media", "meeting_mediafile_id": 13}])
        self.as_page_manager()
        response = self.request(
            "gruene_custom_page.update",
            {
                "id": 1,
                "content": [TEXT, {"type": "media", "meeting_mediafile_id": 13}],
            },
        )
        self.assert_status_code(response, 200)
        response = self.request(
            "gruene_custom_page.update",
            {"id": 1, "content": [{"type": "media", "meeting_mediafile_id": 11}]},
        )
        self.assert_status_code(response, 400)


class GrueneCustomPageUpdateDeleteSortTest(GrueneCustomPageBase):
    def test_update(self) -> None:
        self.create_page(
            content=[{"type": "media", "meeting_mediafile_id": 11}], group_ids=[3]
        )
        response = self.request(
            "gruene_custom_page.update",
            {
                "id": 1,
                "title": "Sponsoren",
                "icon": "",
                "published": True,
                "group_ids": [],
                "content": [{"type": "media", "meeting_mediafile_id": 12}],
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1",
            {
                "title": "Sponsoren",
                "icon": None,
                "published": True,
                "group_ids": None,
                "meeting_mediafile_ids": [12],
            },
        )
        self.assert_model_exists(
            "meeting_mediafile/11", {"gruene_custom_page_ids": None}
        )
        self.assert_model_exists(
            "meeting_mediafile/12", {"gruene_custom_page_ids": [1]}
        )

    def test_update_without_content_keeps_files(self) -> None:
        self.create_page(content=[{"type": "media", "meeting_mediafile_id": 11}])
        response = self.request(
            "gruene_custom_page.update", {"id": 1, "published": True}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1", {"meeting_mediafile_ids": [11]}
        )

    def test_delete(self) -> None:
        self.create_page(
            content=[{"type": "media", "meeting_mediafile_id": 11}], group_ids=[3]
        )
        response = self.request("gruene_custom_page.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_custom_page/1")
        self.assert_model_exists(
            "meeting_mediafile/11", {"gruene_custom_page_ids": None}
        )
        self.assert_model_exists("group/3", {"gruene_custom_page_ids": None})
        self.assert_model_exists("meeting/1", {"gruene_custom_page_ids": None})

    def test_delete_file_of_a_page(self) -> None:
        self.create_page(
            content=[
                {"type": "media", "meeting_mediafile_id": 11},
                {"type": "media", "meeting_mediafile_id": 12},
            ]
        )
        response = self.request("mediafile.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1", {"meeting_mediafile_ids": [12]}
        )

    def test_delete_meeting(self) -> None:
        self.create_page()
        response = self.request("meeting.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_custom_page/1")

    def test_sort(self) -> None:
        self.create_page(title="A")
        self.create_page(title="B")
        self.create_page(title="C")
        response = self.request(
            "gruene_custom_page.sort",
            {"meeting_id": 1, "gruene_custom_page_ids": [3, 1, 2]},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_custom_page/3", {"weight": 1})
        self.assert_model_exists("gruene_custom_page/1", {"weight": 2})
        self.assert_model_exists("gruene_custom_page/2", {"weight": 3})

    def test_sort_incomplete(self) -> None:
        self.create_page(title="A")
        self.create_page(title="B")
        response = self.request(
            "gruene_custom_page.sort",
            {"meeting_id": 1, "gruene_custom_page_ids": [2]},
        )
        self.assert_status_code(response, 400)


class GrueneCustomPagePermissionTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.page = {
            "gruene_custom_page/1": {"title": "Hilfe", "meeting_id": 1, "weight": 1}
        }

    def test_create_no_permission(self) -> None:
        self.base_permission_test(
            {}, "gruene_custom_page.create", {"title": "Hilfe", "meeting_id": 1}
        )

    def test_create_permission(self) -> None:
        self.base_permission_test(
            {},
            "gruene_custom_page.create",
            {"title": "Hilfe", "meeting_id": 1},
            Permissions.GrueneCustomPage.CAN_MANAGE,
        )

    def test_update_no_permission(self) -> None:
        self.base_permission_test(
            self.page, "gruene_custom_page.update", {"id": 1, "title": "Neu"}
        )

    def test_update_permission(self) -> None:
        self.base_permission_test(
            self.page,
            "gruene_custom_page.update",
            {"id": 1, "title": "Neu"},
            Permissions.GrueneCustomPage.CAN_MANAGE,
        )

    def test_delete_no_permission(self) -> None:
        self.base_permission_test(self.page, "gruene_custom_page.delete", {"id": 1})

    def test_delete_permission(self) -> None:
        self.base_permission_test(
            self.page,
            "gruene_custom_page.delete",
            {"id": 1},
            Permissions.GrueneCustomPage.CAN_MANAGE,
        )

    def test_sort_no_permission(self) -> None:
        self.base_permission_test(
            self.page,
            "gruene_custom_page.sort",
            {"meeting_id": 1, "gruene_custom_page_ids": [1]},
        )

    def test_sort_permission(self) -> None:
        self.base_permission_test(
            self.page,
            "gruene_custom_page.sort",
            {"meeting_id": 1, "gruene_custom_page_ids": [1]},
            Permissions.GrueneCustomPage.CAN_MANAGE,
        )

    def test_create_locked_meeting(self) -> None:
        self.base_permission_test(
            {},
            "gruene_custom_page.create",
            {"title": "Hilfe", "meeting_id": 1},
            Permissions.GrueneCustomPage.CAN_MANAGE,
            lock_meeting=True,
        )


class GrueneCustomPageCloneTest(GrueneCustomPageBase):
    def test_clone(self) -> None:
        self.set_models({"meeting/1": {"template_for_organization_id": 1}})
        self.set_user_groups(1, [2])
        self.create_page(
            published=True,
            group_ids=[3],
            content=[
                TEXT,
                {"type": "media", "meeting_mediafile_id": 12},
                {
                    "type": "gallery",
                    "items": [
                        {"meeting_mediafile_id": 11, "caption": "Logo"},
                        {"meeting_mediafile_id": 13},
                    ],
                },
            ],
        )
        self.media.duplicate_mediafile = MagicMock()
        response = self.request("meeting.clone", {"meeting_id": 1})
        self.assert_status_code(response, 200)
        meeting = self.get_model(f"meeting/{response.json['results'][0][0]['id']}")
        [page_id] = meeting["gruene_custom_page_ids"]
        page = self.get_model(f"gruene_custom_page/{page_id}")
        new_ids = page["meeting_mediafile_ids"]
        self.assertEqual(len(new_ids), 3)
        self.assertTrue(set(new_ids).isdisjoint({11, 12, 13}))
        by_file = {
            self.get_model(f"meeting_mediafile/{id_}")["mediafile_id"]: id_
            for id_ in new_ids
        }
        titles = {
            self.get_model(f"mediafile/{mediafile_id}")["title"]: id_
            for mediafile_id, id_ in by_file.items()
        }
        self.assertEqual(
            page["content"],
            [
                TEXT,
                {"type": "media", "meeting_mediafile_id": titles["Programm"]},
                {
                    "type": "gallery",
                    "size": "medium",
                    "items": [
                        {"meeting_mediafile_id": titles["Logo"], "caption": "Logo"},
                        {"meeting_mediafile_id": titles["Geheim"]},
                    ],
                },
            ],
        )
        self.assertEqual(page["published"], True)
        self.assertEqual(len(page["group_ids"]), 1)
        self.assertNotEqual(page["group_ids"], [3])

    def test_import(self) -> None:
        self.create_page(
            content=[
                {"type": "media", "meeting_mediafile_id": 12},
                {"type": "gallery", "items": [{"meeting_mediafile_id": 11}]},
            ],
        )
        meeting_json = export_meeting(
            self.datastore, 1, transform_datetime_decimal=True
        )
        response = self.request(
            "meeting.import", {"committee_id": 60, "meeting": meeting_json}
        )
        self.assert_status_code(response, 200)
        meeting_id = response.json["results"][0][0]["id"]
        meeting = self.get_model(f"meeting/{meeting_id}")
        [page_id] = meeting["gruene_custom_page_ids"]
        page = self.get_model(f"gruene_custom_page/{page_id}")
        files = {
            self.get_model(
                f"mediafile/{self.get_model(f'meeting_mediafile/{id_}')['mediafile_id']}"
            )["title"]: id_
            for id_ in page["meeting_mediafile_ids"]
        }
        self.assertEqual(set(files), {"Logo", "Programm"})
        self.assertTrue(set(files.values()).isdisjoint({11, 12}))
        self.assertEqual(
            page["content"],
            [
                {"type": "media", "meeting_mediafile_id": files["Programm"]},
                {
                    "type": "gallery",
                    "size": "medium",
                    "items": [{"meeting_mediafile_id": files["Logo"]}],
                },
            ],
        )


class GrueneReplaceContentIdsTest(BaseActionTestCase):
    def test_replace(self) -> None:
        content = [
            TEXT,
            {"type": "media", "meeting_mediafile_id": 1},
            {"type": "media", "meeting_mediafile_id": 2},
            {
                "type": "gallery",
                "items": [{"meeting_mediafile_id": 1}, {"meeting_mediafile_id": 3}],
            },
        ]
        self.assertEqual(
            gruene_replace_content_ids(content, {1: 10, 3: 30}),
            [
                TEXT,
                {"type": "media", "meeting_mediafile_id": 10},
                {
                    "type": "gallery",
                    "items": [
                        {"meeting_mediafile_id": 10},
                        {"meeting_mediafile_id": 30},
                    ],
                },
            ],
        )
        self.assertIsNone(gruene_replace_content_ids(None, {}))


class GrueneCustomPageLinkTest(GrueneCustomPageBase):
    """Weiterentwicklungen II, Ä3: Seiten als externe Links."""

    def test_create_link(self) -> None:
        response = self.create_page(
            title="Antragsgrün",
            external_url="  https://antraege.example.org/ldk?x=1  ",
            published=True,
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1",
            {
                "title": "Antragsgrün",
                "external_url": "https://antraege.example.org/ldk?x=1",
                "published": True,
            },
        )

    def test_empty_link_is_no_link(self) -> None:
        response = self.create_page(external_url="   ")
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_custom_page/1", {"external_url": None})

    def test_invalid_link(self) -> None:
        for url in [
            "javascript:alert(1)",
            "/1/motions",
            "https://",
            "ftp://x.de",
            "https://x.de/a b",
            "www.gruene.de",
        ]:
            response = self.create_page(external_url=url)
            self.assert_status_code(response, 400)
            self.assertEqual(
                self.message(response),
                "The address of the link must start with http:// or https://.",
            )
        self.assert_model_not_exists("gruene_custom_page/1")

    def test_link_too_long(self) -> None:
        response = self.create_page(external_url="https://x.de/" + "a" * 2000)
        self.assert_status_code(response, 400)

    def test_update_link_keeps_content(self) -> None:
        self.create_page(content=[TEXT, {"type": "media", "meeting_mediafile_id": 11}])
        response = self.request(
            "gruene_custom_page.update",
            {"id": 1, "external_url": "http://gruene.de"},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_custom_page/1",
            {
                "external_url": "http://gruene.de",
                "meeting_mediafile_ids": [11],
            },
        )
        self.assertEqual(len(self.get_model("gruene_custom_page/1")["content"]), 2)
        response = self.request(
            "gruene_custom_page.update", {"id": 1, "external_url": ""}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_custom_page/1", {"external_url": None})

    def test_link_no_permission(self) -> None:
        self.create_page()
        user_id = self.create_user("ohne", [3])
        self.login(user_id)
        response = self.request(
            "gruene_custom_page.update",
            {"id": 1, "external_url": "https://gruene.de"},
        )
        self.assert_status_code(response, 403)

    def test_clone_link(self) -> None:
        self.set_models({"meeting/1": {"template_for_organization_id": 1}})
        self.set_user_groups(1, [2])
        self.create_page(external_url="https://gruene.de", published=True)
        response = self.request("meeting.clone", {"meeting_id": 1})
        self.assert_status_code(response, 200)
        meeting = self.get_model(f"meeting/{response.json['results'][0][0]['id']}")
        [page_id] = meeting["gruene_custom_page_ids"]
        self.assert_model_exists(
            f"gruene_custom_page/{page_id}", {"external_url": "https://gruene.de"}
        )

"""GRUENE (Wunsch 5): Eigene Seiten, Prüfung der Bausteine.

Der Inhalt einer Seite (gruene_custom_page/content) ist eine Liste von
Bausteinen:

    {"type": "text", "text": "<p>…</p>"}
    {"type": "media", "meeting_mediafile_id": 3, "caption": "…"}
    {"type": "gallery", "size": "medium",
     "items": [{"meeting_mediafile_id": 4, "caption": "…", "url": "https://…"}]}
    {"type": "html", "code": "<h2>…</h2><script>…</script>", "height": 400}
    {"type": "iframe", "url": "https://…", "height": 600, "title": "…"}

- text: formatierter Text aus dem Editor, bereinigt wie Antragstexte.
- media: eine Datei aus der Dateiverwaltung. Bilder, Videos, Audio und PDFs
  zeigt der Client an, andere Dateien bietet er zum Herunterladen an.
- gallery: mehrere Bilder als Raster, z. B. eine Sponsorenwand. Jedes Bild
  kann eine Unterschrift und einen Link haben.
- html: eigener Code. Der Client zeigt ihn in einem abgeschotteten iframe
  (sandbox ohne allow-same-origin). Der Code kommt so nicht an die Anmeldung
  der Teilnehmenden. Ohne height passt sich die Höhe dem Inhalt an.
- iframe: eine fremde Seite (http oder https).

Die Dateien aller Bausteine setzt das Backend zusätzlich in
gruene_custom_page/meeting_mediafile_ids. Darüber dürfen alle, die die Seite
sehen, auch die Dateien sehen und herunterladen (Autoupdate-Dienst,
gruene_custom_page.go). Deshalb darf nur Dateien einbinden, wer sie selbst
sehen darf.
"""

import re
from typing import Any, TypeGuard
from urllib.parse import urlsplit

from psycopg.types.json import Jsonb

from ....permissions.permission_helper import has_perm
from ....permissions.permissions import Permissions
from ....services.database.commands import GetManyRequest
from ....shared.exceptions import ActionException
from ....shared.util import ALLOWED_HTML_TAGS_STRICT, validate_html
from ...action import Action
from ...mixins.meeting_user_helper import get_meeting_user

GRUENE_BLOCK_PROPERTIES = {
    "text": {"type", "text"},
    "media": {"type", "meeting_mediafile_id", "caption"},
    "gallery": {"type", "items", "size"},
    "html": {"type", "code", "height"},
    "iframe": {"type", "url", "height", "title"},
}
GRUENE_GALLERY_ITEM_PROPERTIES = {"meeting_mediafile_id", "caption", "url"}
GRUENE_GALLERY_SIZES = ("small", "medium", "large")
GRUENE_ICON_PATTERN = re.compile(r"^[a-z0-9_]{1,64}$")
GRUENE_MAX_BLOCKS = 100
GRUENE_MAX_TEXT_LENGTH = 200_000
GRUENE_MAX_CODE_LENGTH = 200_000
GRUENE_MAX_CAPTION_LENGTH = 500
GRUENE_MAX_TITLE_LENGTH = 200
GRUENE_MAX_URL_LENGTH = 2_000
GRUENE_MAX_GALLERY_ITEMS = 100
GRUENE_MIN_HEIGHT = 50
GRUENE_MAX_HEIGHT = 5_000


def gruene_prepare_page(
    action: Action,
    instance: dict[str, Any],
    meeting_id: int,
    linked_meeting_mediafile_ids: set[int],
) -> None:
    """
    Checks title, icon and content of a page in a create or update payload.
    Sets gruene_custom_page/meeting_mediafile_ids from the content.
    linked_meeting_mediafile_ids are the files the page already shows; they
    stay allowed without a new permission check.
    """
    if "title" in instance:
        title = (instance["title"] or "").strip()
        if not title:
            raise ActionException("A page needs a title.")
        instance["title"] = title
    if "icon" in instance:
        icon = (instance["icon"] or "").strip()
        if icon and not GRUENE_ICON_PATTERN.match(icon):
            raise ActionException(
                "The icon {{icon}} is not valid.", message_args={"icon": icon}
            )
        instance["icon"] = icon or None
    # GRUENE (Weiterentwicklungen II, Ä3): Seite als externer Link.
    if "external_url" in instance:
        instance["external_url"] = gruene_check_external_url(instance["external_url"])
    if "content" in instance:
        blocks, meeting_mediafile_ids = gruene_validate_content(
            action, meeting_id, instance["content"], linked_meeting_mediafile_ids
        )
        instance["content"] = Jsonb(blocks)
        instance["meeting_mediafile_ids"] = meeting_mediafile_ids


def gruene_validate_content(
    action: Action,
    meeting_id: int,
    content: Any,
    linked_meeting_mediafile_ids: set[int] | None = None,
) -> tuple[list[dict[str, Any]], list[int]]:
    """Returns the cleaned blocks and the ids of all files they show."""
    if content is None:
        content = []
    if not isinstance(content, list):
        raise ActionException("The content of a page must be a list of blocks.")
    if len(content) > GRUENE_MAX_BLOCKS:
        raise ActionException(
            "A page can have at most {{max}} blocks.",
            message_args={"max": GRUENE_MAX_BLOCKS},
        )
    blocks: list[dict[str, Any]] = []
    # (file id, number of the block, only pictures allowed)
    files: list[tuple[int, int, bool]] = []
    for index, block in enumerate(content):
        number = index + 1
        if not isinstance(block, dict) or not isinstance(block.get("type"), str):
            raise ActionException(
                "Block {{number}} is not valid.", message_args={"number": number}
            )
        type_ = block["type"]
        if type_ not in GRUENE_BLOCK_PROPERTIES:
            raise ActionException(
                "Block {{number}} has an unknown type: {{type}}",
                message_args={"number": number, "type": type_},
            )
        check_properties(block, GRUENE_BLOCK_PROPERTIES[type_], number)
        cleaned: dict[str, Any] = {"type": type_}
        if type_ == "text":
            text = block.get("text") or ""
            if not isinstance(text, str):
                raise invalid_block(number)
            if len(text) > GRUENE_MAX_TEXT_LENGTH:
                raise ActionException(
                    "The text of block {{number}} is too long (at most {{max}} characters).",
                    message_args={"number": number, "max": GRUENE_MAX_TEXT_LENGTH},
                )
            cleaned["text"] = validate_html(text, ALLOWED_HTML_TAGS_STRICT)
        elif type_ == "media":
            file_id = block.get("meeting_mediafile_id")
            if not is_id(file_id):
                raise ActionException(
                    "Block {{number}} needs a file.", message_args={"number": number}
                )
            files.append((file_id, number, False))
            cleaned["meeting_mediafile_id"] = file_id
            set_optional_text(cleaned, block, "caption", number)
        elif type_ == "gallery":
            items = block.get("items") or []
            if not isinstance(items, list):
                raise invalid_block(number)
            if len(items) > GRUENE_MAX_GALLERY_ITEMS:
                raise ActionException(
                    "Block {{number}} can have at most {{max}} pictures.",
                    message_args={"number": number, "max": GRUENE_MAX_GALLERY_ITEMS},
                )
            size = block.get("size") or "medium"
            if size not in GRUENE_GALLERY_SIZES:
                raise ActionException(
                    "The size of block {{number}} must be small, medium or large.",
                    message_args={"number": number},
                )
            cleaned_items = []
            for item in items:
                if not isinstance(item, dict):
                    raise invalid_block(number)
                check_properties(item, GRUENE_GALLERY_ITEM_PROPERTIES, number)
                file_id = item.get("meeting_mediafile_id")
                if not is_id(file_id):
                    raise ActionException(
                        "Block {{number}} needs a file.",
                        message_args={"number": number},
                    )
                files.append((file_id, number, True))
                cleaned_item: dict[str, Any] = {"meeting_mediafile_id": file_id}
                set_optional_text(cleaned_item, item, "caption", number)
                if item.get("url"):
                    cleaned_item["url"] = check_url(item["url"], number)
                cleaned_items.append(cleaned_item)
            cleaned["size"] = size
            cleaned["items"] = cleaned_items
        elif type_ == "html":
            code = block.get("code") or ""
            if not isinstance(code, str):
                raise invalid_block(number)
            if len(code) > GRUENE_MAX_CODE_LENGTH:
                raise ActionException(
                    "The code of block {{number}} is too long (at most {{max}} characters).",
                    message_args={"number": number, "max": GRUENE_MAX_CODE_LENGTH},
                )
            cleaned["code"] = code
            set_height(cleaned, block, number)
        else:  # iframe
            url = block.get("url")
            if not url:
                raise ActionException(
                    "Block {{number}} needs an address.",
                    message_args={"number": number},
                )
            cleaned["url"] = check_url(url, number)
            set_height(cleaned, block, number)
            if block.get("title"):
                if not isinstance(block["title"], str):
                    raise invalid_block(number)
                title = block["title"].strip()
                if len(title) > GRUENE_MAX_TITLE_LENGTH:
                    raise ActionException(
                        "The title in block {{number}} is too long (at most {{max}} characters).",
                        message_args={"number": number, "max": GRUENE_MAX_TITLE_LENGTH},
                    )
                if title:
                    cleaned["title"] = title
        blocks.append(cleaned)

    check_files(action, meeting_id, files, linked_meeting_mediafile_ids or set())
    return blocks, sorted({file_id for file_id, _, _ in files})


def check_properties(value: dict[str, Any], allowed: set[str], number: int) -> None:
    if unknown := set(value) - allowed:
        raise ActionException(
            "Block {{number}} has unknown properties: {{properties}}",
            message_args={"number": number, "properties": ", ".join(sorted(unknown))},
        )


def invalid_block(number: int) -> ActionException:
    return ActionException(
        "Block {{number}} is not valid.", message_args={"number": number}
    )


def is_id(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def set_optional_text(
    cleaned: dict[str, Any], value: dict[str, Any], key: str, number: int
) -> None:
    text = value.get(key)
    if text is None or text == "":
        return
    if not isinstance(text, str):
        raise invalid_block(number)
    text = text.strip()
    if len(text) > GRUENE_MAX_CAPTION_LENGTH:
        raise ActionException(
            "The caption in block {{number}} is too long (at most {{max}} characters).",
            message_args={"number": number, "max": GRUENE_MAX_CAPTION_LENGTH},
        )
    if text:
        cleaned[key] = text


def set_height(cleaned: dict[str, Any], block: dict[str, Any], number: int) -> None:
    height = block.get("height")
    if height is None:
        return
    if (
        not isinstance(height, int)
        or isinstance(height, bool)
        or not GRUENE_MIN_HEIGHT <= height <= GRUENE_MAX_HEIGHT
    ):
        raise ActionException(
            "The height in block {{number}} must be between {{min}} and {{max}} pixels.",
            message_args={
                "number": number,
                "min": GRUENE_MIN_HEIGHT,
                "max": GRUENE_MAX_HEIGHT,
            },
        )
    cleaned["height"] = height


def check_url(url: Any, number: int) -> str:
    error = ActionException(
        "The address in block {{number}} must start with http:// or https://.",
        message_args={"number": number},
    )
    if not isinstance(url, str):
        raise error
    url = url.strip()
    if len(url) > GRUENE_MAX_URL_LENGTH:
        raise ActionException(
            "The address in block {{number}} is too long (at most {{max}} characters).",
            message_args={"number": number, "max": GRUENE_MAX_URL_LENGTH},
        )
    if any(char.isspace() or ord(char) < 32 for char in url):
        raise error
    try:
        parts = urlsplit(url)
    except ValueError:
        raise error
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise error
    return url


def gruene_check_external_url(url: Any) -> str | None:
    """
    Ä3: The address of a page that is a link: http or https, at most
    GRUENE_MAX_URL_LENGTH characters. Empty means the page is no link.
    """
    if url is None:
        return None
    if not isinstance(url, str):
        raise ActionException(
            "The address of the link must start with http:// or https://."
        )
    url = url.strip()
    if not url:
        return None
    if len(url) > GRUENE_MAX_URL_LENGTH:
        raise ActionException(
            "The address of the link is too long (at most {{max}} characters).",
            message_args={"max": GRUENE_MAX_URL_LENGTH},
        )
    error = ActionException(
        "The address of the link must start with http:// or https://."
    )
    if any(char.isspace() or ord(char) < 32 for char in url):
        raise error
    try:
        parts = urlsplit(url)
    except ValueError:
        raise error
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise error
    return url


def check_files(
    action: Action,
    meeting_id: int,
    files: list[tuple[int, int, bool]],
    linked_meeting_mediafile_ids: set[int],
) -> None:
    """
    The files must belong to the meeting and must not be folders. Galleries
    only take pictures. Files that the page does not show yet need the
    permission to see them: otherwise a page could make visible what is only
    meant for some groups.
    """
    if not files:
        return
    file_ids = sorted({file_id for file_id, _, _ in files})
    meeting_mediafiles = action.datastore.get_many(
        [
            GetManyRequest(
                "meeting_mediafile",
                file_ids,
                [
                    "meeting_id",
                    "mediafile_id",
                    "is_public",
                    "inherited_access_group_ids",
                ],
            )
        ],
        lock_result=False,
    ).get("meeting_mediafile", {})
    mediafile_ids = sorted(
        {
            meeting_mediafile["mediafile_id"]
            for meeting_mediafile in meeting_mediafiles.values()
            if meeting_mediafile.get("mediafile_id")
        }
    )
    mediafiles = (
        action.datastore.get_many(
            [
                GetManyRequest(
                    "mediafile", mediafile_ids, ["title", "is_directory", "mimetype"]
                )
            ],
            lock_result=False,
        ).get("mediafile", {})
        if mediafile_ids
        else {}
    )
    may_use_all: bool | None = None
    may_see_files: bool | None = None
    group_ids: set[int] = set()
    for file_id, number, only_pictures in files:
        meeting_mediafile = meeting_mediafiles.get(file_id)
        if not meeting_mediafile or meeting_mediafile.get("meeting_id") != meeting_id:
            raise ActionException(
                "The file {{id}} in block {{number}} does not exist in this meeting.",
                message_args={"id": file_id, "number": number},
            )
        mediafile = mediafiles.get(meeting_mediafile.get("mediafile_id") or 0, {})
        if mediafile.get("is_directory"):
            raise ActionException(
                "The file in block {{number}} is a folder.",
                message_args={"number": number},
            )
        if only_pictures and not (mediafile.get("mimetype") or "").startswith("image/"):
            raise ActionException(
                "Block {{number}} only accepts pictures.",
                message_args={"number": number},
            )
        if file_id in linked_meeting_mediafile_ids:
            continue
        if may_use_all is None:
            may_use_all = has_perm(
                action.datastore,
                action.user_id,
                Permissions.Mediafile.CAN_MANAGE,
                meeting_id,
            )
        if may_use_all:
            continue
        if may_see_files is None:
            may_see_files = has_perm(
                action.datastore,
                action.user_id,
                Permissions.Mediafile.CAN_SEE,
                meeting_id,
            )
            if may_see_files:
                meeting_user = get_meeting_user(
                    action.datastore, meeting_id, action.user_id, ["group_ids"]
                )
                group_ids = set((meeting_user or {}).get("group_ids") or [])
        if may_see_files and (
            meeting_mediafile.get("is_public")
            or group_ids
            & set(meeting_mediafile.get("inherited_access_group_ids") or [])
        ):
            continue
        raise ActionException(
            "You may not use the file {{title}} in block {{number}}.",
            message_args={"title": mediafile.get("title") or file_id, "number": number},
        )


def gruene_replace_content_ids(content: Any, replace_map: dict[int, int]) -> Any:
    """
    For meeting.import and meeting.clone: gives the files in the blocks their
    new ids. Files that do not exist any more are left out.
    """
    if not isinstance(content, list):
        return content
    result = []
    for block in content:
        if not isinstance(block, dict):
            continue
        block = dict(block)
        if block.get("type") == "media":
            new_id = new_file_id(block.get("meeting_mediafile_id"), replace_map)
            if new_id is None:
                continue
            block["meeting_mediafile_id"] = new_id
        elif block.get("type") == "gallery":
            items = []
            for item in block.get("items") or []:
                if not isinstance(item, dict):
                    continue
                new_id = new_file_id(item.get("meeting_mediafile_id"), replace_map)
                if new_id is not None:
                    items.append({**item, "meeting_mediafile_id": new_id})
            block["items"] = items
        result.append(block)
    return result


def new_file_id(file_id: Any, replace_map: dict[int, int]) -> int | None:
    return replace_map.get(file_id) if is_id(file_id) else None

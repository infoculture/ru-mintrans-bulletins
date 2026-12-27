"""Бюллетени среди вложений материалов коллегий Минтранса."""

from __future__ import annotations

import re
from dataclasses import replace
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from ..classify import is_bulletin
from ..config import BASE_URL
from ..utils import normalize_text, parse_ru_date
from .documents import (
    SIZE_IN_PARENS_RE,
    DocumentPage,
    file_id_from_href,
    parse_attachments,
)

SITTING_BULLETIN_URLS = (f"{BASE_URL}/ministry/councils/1/advsittings/87",)
LEADING_NUMBER_RE = re.compile(r"^\s*\d+[.)]\s*")


def _published_at(soup: BeautifulSoup):
    for element in soup.find_all(string=re.compile("Опубликовано")):
        if parsed := parse_ru_date(element):
            return parsed
    return None


def _size_from_container(link: Tag) -> str:
    container = link.find_parent(class_="file-item")
    if container is None:
        return ""
    match = SIZE_IN_PARENS_RE.search(normalize_text(container.get_text(" ")))
    return normalize_text(match.group(1)) if match else ""


def parse_sitting_bulletins(html: str, url: str) -> list[DocumentPage]:
    soup = BeautifulSoup(html, "lxml")
    attachments = {a.file_id: a for a in parse_attachments(soup)}
    h1 = soup.find("h1")
    description = normalize_text(h1.get_text(" ")) if h1 else ""
    published_at = _published_at(soup)
    pages = []
    for link in soup.find_all("a", href=True):
        file_id = file_id_from_href(urljoin(url, link["href"]))
        if not file_id or file_id not in attachments:
            continue
        title = LEADING_NUMBER_RE.sub("", normalize_text(link.get_text(" ")))
        if not is_bulletin(title):
            continue
        attachment = replace(
            attachments[file_id],
            title=title,
            size_text=attachments[file_id].size_text or _size_from_container(link),
            file_type=attachments[file_id].file_type or "pdf",
        )
        pages.append(
            DocumentPage(
                document_id=f"-{file_id}",
                url=url,
                title=title,
                published_at=published_at,
                description=description,
                attachments=[attachment],
            )
        )
    return pages

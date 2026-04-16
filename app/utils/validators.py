from __future__ import annotations

import re

ILLEGAL_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")


def validate_task_input(text: str) -> tuple[bool, str]:
    if not text or not text.strip():
        return False, "浠诲姟杈撳叆涓嶈兘涓虹┖銆?"

    if len(text) > 2000:
        return False, "浠诲姟杈撳叆闀垮害涓嶈兘瓒呰繃 2000 瀛椼€?"

    if ILLEGAL_CONTROL_CHAR_RE.search(text):
        return False, "浠诲姟杈撳叆鍖呭惈涓嶅彲瑙佹帶鍒跺瓧绗︼紝璇锋竻鐞嗗悗閲嶈瘯銆?"

    return True, "OK"

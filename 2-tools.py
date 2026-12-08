"""Tools Gemini can call during the hotline conversation.

All data is fictional (see site_data.py). Action notes are kept in memory
for the demo and also appended to action_notes.jsonl so the demo video can
show the structured output.
"""

import json
from datetime import datetime, timezone

from site_data import PROJECT, ACTION_NOTES, next_action_id

NOTES_FILE = "action_notes.jsonl"


def get_project_info(topic: str) -> str:
    """Get fictional project info: work areas, progress, or crew details.

    Args:
        topic: What the caller asks about, for example a work area name
            like "الطابق الأول" or a crew name like "فريق العزل".

    Returns:
        A voice-friendly Arabic sentence with the fictional answer, or a
        note that the topic was not found.
    """
    print(f"Tool called: get_project_info(topic={topic})")
    topic_clean = topic.strip()

    for area_name, area in PROJECT["areas"].items():
        if area_name in topic_clean:
            return (
                f"منطقة {area_name}: الحالة الحالية {area['status']}، "
                f"ونسبة الإنجاز {area['progress']}، "
                f"والفريق المسؤول هو {area['crew']}."
            )

    for crew_name, crew in PROJECT["crews"].items():
        if crew_name in topic_clean:
            return (
                f"{crew_name} بقيادة {crew['lead']} "
                f"وعدده {crew['size']}."
            )

    if "مشروع" in topic_clean or "اسم" in topic_clean:
        return f"المشروع التجريبي هو {PROJECT['name']}، وكل بياناته خيالية للعرض فقط."

    areas_list = "، ".join(PROJECT["areas"].keys())
    return (
        f"لم أجد معلومة عن {topic_clean}. "
        f"المناطق المتاحة هي: {areas_list}."
    )


def save_action_note(summary: str, area: str, owner: str, deadline: str) -> str:
    """Save a confirmed action note from the caller's status update.

    Only call this AFTER the caller has confirmed the read-back.

    Args:
        summary: One-sentence summary of the action, in Arabic.
        area: The work area the action belongs to, in Arabic.
        owner: The person responsible for the action.
        deadline: The agreed deadline, spelled out in words.

    Returns:
        A voice-friendly Arabic confirmation with the note number.
    """
    print(
        "Tool called: save_action_note"
        f"(summary={summary}, area={area}, owner={owner}, deadline={deadline})"
    )
    note = {
        "id": next_action_id(),
        "summary": summary,
        "area": area,
        "owner": owner,
        "deadline": deadline,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    ACTION_NOTES.append(note)
    with open(NOTES_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(note, ensure_ascii=False) + "\n")

    number_words = {1: "واحد", 2: "اتنين", 3: "تلاتة", 4: "أربعة", 5: "خمسة"}
    spoken_id = number_words.get(note["id"], str(note["id"]))
    return f"تم حفظ ملاحظة الإجراء رقم {spoken_id} بنجاح."


def list_open_actions() -> str:
    """List the action notes saved so far in this demo run.

    Returns:
        A voice-friendly Arabic listing, or a note that nothing is saved yet.
    """
    print("Tool called: list_open_actions()")
    if not ACTION_NOTES:
        return "لا توجد ملاحظات إجراء محفوظة حتى الآن في هذه الجلسة."

    parts = []
    for note in ACTION_NOTES:
        parts.append(
            f"ملاحظة رقم {note['id']}: {note['summary']}، "
            f"المسؤول {note['owner']}، والموعد النهائي {note['deadline']}."
        )
    return " ".join(parts)

"""Fictional project data for the demo hotline.

Everything here is made up for the hackathon demo. No real employer,
project, or person data. The fictional project is a mid-rise tower called
"Burj Al-Wajha" (برج الواجهة).
"""

PROJECT = {
    "name": "برج الواجهة",
    "name_en": "Burj Al-Wajha (fictional demo project)",
    "location": "موقع تجريبي، بيانات خيالية",
    "areas": {
        "القبو": {
            "name_en": "basement",
            "status": "أعمال العزل المائي جارية",
            "progress": "ستين في المية",
            "crew": "فريق العزل",
        },
        "الطابق الأرضي": {
            "name_en": "ground floor",
            "status": "صب الخرسانة المسلحة اكتمل",
            "progress": "تسعين في المية",
            "crew": "فريق الهيكل الخرساني",
        },
        "الطابق الأول": {
            "name_en": "first floor",
            "status": "أعمال الحدادة والنجارة للسقف",
            "progress": "أربعين في المية",
            "crew": "فريق الهيكل الخرساني",
        },
        "واجهة المبنى": {
            "name_en": "facade",
            "status": "تركيب الألمنيوم والزجاج لم يبدأ",
            "progress": "صفر في المية",
            "crew": "فريق الواجهات",
        },
    },
    "crews": {
        "فريق الهيكل الخرساني": {"lead": "م. خالد النجار", "size": "اثنى عشر عاملاً"},
        "فريق العزل": {"lead": "م. سامي الحربي", "size": "خمسة عمال"},
        "فريق الواجهات": {"lead": "م. عمرو فؤاد", "size": "ثمانية عمال"},
        "فريق الكهرباء": {"lead": "م. طارق عادل", "size": "ستة عمال"},
    },
}

# In-memory store for action notes saved during the demo call.
# Each note: id, summary, area, owner, deadline, raw_update, created_at.
ACTION_NOTES = []
_next_id = 1


def next_action_id() -> int:
    global _next_id
    note_id = _next_id
    _next_id += 1
    return note_id

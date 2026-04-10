import json
import random
import time
import requests


FORM_ID = "1FAIpQLSfa02eef7hfH4fMJbhP7j8gufRuj42YL_hkjc6FZCzC0uwO5Q"
FORM_RESPONSE_URL = f"https://docs.google.com/forms/d/e/{FORM_ID}/formResponse"

TOTAL_SUBMISSIONS = 500
DELAY_BETWEEN_SUBMISSIONS_MIN = 0.2
DELAY_BETWEEN_SUBMISSIONS_MAX = 0.6


JAMU_OPTIONS = [
    "Tidak Pernah (0 Kali)",
    "Jarang (1-2 Kali)",
    "Kadang-kadang (3-5 Kali)",
    "Sering (>5 Kali)"
]

# nanti script akan coba ambil label asli dari hasil inspect
DEFAULT_LIKERT_OPTIONS = [
    "Sangat Tidak Setuju",
    "Tidak Setuju",
    "Netral",
    "Setuju",
    "Sangat Setuju"
]

PEKERJAAN_OPTIONS = [
    "Mahasiswa",
    "Pelajar",
    "Wiraswasta",
    "Karyawan Swasta",
    "PNS",
    "Ibu Rumah Tangga",
    "Lainnya"
]


def random_name():
    first_names = [
        "Ahmad", "Budi", "Siti", "Rina", "Dewi", "Andi", "Rizky",
        "Putri", "Nanda", "Fajar", "Aulia", "Bagas", "Lina"
    ]
    last_names = [
        "Saputra", "Pratama", "Lestari", "Permata", "Wijaya",
        "Hidayat", "Utami", "Rahma", "Nugroho"
    ]
    return f"{random.choice(first_names)} {random.choice(last_names)}"


def random_pekerjaan():
    return random.choice(PEKERJAAN_OPTIONS)


def random_age(pekerjaan):
    if pekerjaan == "Mahasiswa":
        return str(random.randint(19, 23))
    if pekerjaan == "Pelajar":
        return str(random.randint(15, 18))
    return str(random.randint(25, 55))


def random_jamu_option():
    return random.choice(JAMU_OPTIONS)


def random_likert(likert_options, weighted=True):
    if weighted and len(likert_options) == 5:
        return random.choices(
            likert_options,
            weights=[4, 8, 12, 36, 40],
            k=1
        )[0]
    return random.choice(likert_options)


def load_structure():
    with open("form_structure.json", "r", encoding="utf-8") as f:
        return json.load(f)


def get_page_data(structure, page_name):
    for page in structure:
        if page["page"] == page_name:
            return page
    raise Exception(f"Page {page_name} tidak ditemukan di form_structure.json")


def build_base_payload(hidden_inputs):
    payload = {}

    for key in ["fvv", "fbzx", "draftResponse", "partialResponse", "submissionTimestamp"]:
        if hidden_inputs.get(key) is not None:
            payload[key] = hidden_inputs[key]

    return payload


def collect_entry_names(page_data):
    names = []
    for item in page_data.get("entries", []):
        name = item.get("name")
        if not name or not name.startswith("entry."):
            continue

        # Google Forms sering menampilkan hidden "<entry>_sentinel".
        # Field jawaban aslinya tetap memakai nama "entry.<id>".
        if name.endswith("_sentinel"):
            name = name[:-len("_sentinel")]

        if name not in names:
            names.append(name)
    return names


def extract_likert_from_radio_questions(page_data):
    """
    Ambil 5 label unik yang paling sering muncul.
    Berguna jika label aslinya bukan "3 (Netral)" tapi cuma "Netral", dll.
    """
    labels = []
    for q in page_data.get("radio_questions", []):
        opts = [o.get("aria-label") for o in q.get("options", []) if o.get("aria-label")]
        if len(opts) == 5:
            for opt in opts:
                if opt not in labels:
                    labels.append(opt)

    if len(labels) >= 5:
        return labels[:5]

    return DEFAULT_LIKERT_OPTIONS


def make_page_payload(page_hidden, page_history, answers):
    payload = build_base_payload(page_hidden)
    payload["pageHistory"] = page_history
    payload.update(answers)
    return payload


def is_success_response(text):
    success_markers = [
        "Jawaban Anda telah direkam",
        "Tanggapan Anda telah direkam",
        "Your response has been recorded",
        "usp=form_confirm",
        "Kirim jawaban lain",
        "Submit another response",
    ]
    return any(marker in text for marker in success_markers)


def build_answers(page1_entries, page2_entries, page3_entries, page4_entries, likert_options):
    """
    Mapping default berdasarkan struktur form kamu sekarang:
    - page 1: 4 field
    - page 2: 10 field
    - page 3: 9 field
    - page 4: 15 field

    Kalau jumlah entry hasil inspect beda, script tetap jalan selama urutan field sesuai.
    """
    pekerjaan = random_pekerjaan()

    # Page 1
    page1_answers = {}
    if len(page1_entries) >= 1:
        page1_answers[page1_entries[0]] = random_name()
    if len(page1_entries) >= 2:
        page1_answers[page1_entries[1]] = random_age(pekerjaan)
    if len(page1_entries) >= 3:
        page1_answers[page1_entries[2]] = pekerjaan
    if len(page1_entries) >= 4:
        page1_answers[page1_entries[3]] = random_jamu_option()

    # Page 2
    page2_answers = {}
    for name in page2_entries:
        page2_answers[name] = random_likert(likert_options)

    # Page 3
    page3_answers = {}
    for name in page3_entries:
        page3_answers[name] = random_likert(likert_options)

    # Page 4
    page4_answers = {}
    for name in page4_entries:
        page4_answers[name] = random_likert(likert_options)

    return page1_answers, page2_answers, page3_answers, page4_answers


def submit_one(session, structure, index):
    p1 = get_page_data(structure, "page_1_after_fill")
    p2 = get_page_data(structure, "page_2")
    p3 = get_page_data(structure, "page_3")
    p4 = get_page_data(structure, "page_4")

    page1_entries = collect_entry_names(p1)
    page2_entries = collect_entry_names(p2)
    page3_entries = collect_entry_names(p3)
    page4_entries = collect_entry_names(p4)

    likert_options = extract_likert_from_radio_questions(p2)

    page1_answers, page2_answers, page3_answers, page4_answers = build_answers(
        page1_entries, page2_entries, page3_entries, page4_entries, likert_options
    )

    statuses = []

    # page 1
    payload1 = make_page_payload(
        p1.get("hidden_inputs", {}),
        "0",
        page1_answers
    )
    r1 = session.post(FORM_RESPONSE_URL, data=payload1, timeout=20)
    statuses.append(r1.status_code)

    # page 2
    payload2 = make_page_payload(
        p2.get("hidden_inputs", {}),
        "0,1",
        page2_answers
    )
    r2 = session.post(FORM_RESPONSE_URL, data=payload2, timeout=20)
    statuses.append(r2.status_code)

    # page 3
    payload3 = make_page_payload(
        p3.get("hidden_inputs", {}),
        "0,1,2",
        page3_answers
    )
    r3 = session.post(FORM_RESPONSE_URL, data=payload3, timeout=20)
    statuses.append(r3.status_code)

    # page 4 / final
    payload4 = make_page_payload(
        p4.get("hidden_inputs", {}),
        "0,1,2,3",
        page4_answers
    )
    r4 = session.post(FORM_RESPONSE_URL, data=payload4, timeout=20)
    statuses.append(r4.status_code)

    ok = (r4.status_code in [200, 302]) and is_success_response(r4.text)
    return ok, statuses


def main():
    structure = load_structure()
    session = requests.Session()

    success = 0
    failed = 0

    for i in range(1, TOTAL_SUBMISSIONS + 1):
        try:
            ok, statuses = submit_one(session, structure, i)
            if ok:
                success += 1
                print(f"[OK] Submit ke-{i} | statuses={statuses}")
            else:
                failed += 1
                print(f"[FAIL] Submit ke-{i} | statuses={statuses}")
        except Exception as e:
            failed += 1
            print(f"[ERROR] Submit ke-{i}: {e}")

        time.sleep(random.uniform(
            DELAY_BETWEEN_SUBMISSIONS_MIN,
            DELAY_BETWEEN_SUBMISSIONS_MAX
        ))

    print("\n=== SELESAI ===")
    print(f"Berhasil: {success}")
    print(f"Gagal   : {failed}")


if __name__ == "__main__":
    main()

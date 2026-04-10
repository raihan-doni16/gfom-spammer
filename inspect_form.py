import json
import random
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


FORM_URL = "FORM URL_MU_DARI_URL_FORM"  # ganti dengan URL form kamu

DELAY_BETWEEN_ACTIONS_MIN = 0.4
DELAY_BETWEEN_ACTIONS_MAX = 1.0
NEXT_PAGE_TIMEOUT_SECONDS = 10
MAX_PAGES_TO_INSPECT = 10
MAX_REINSPECT_ATTEMPTS = 3


JAMU_OPTIONS = [
    "Tidak Pernah (0 Kali)",
    "Jarang (1-2 Kali)",
    "Kadang-kadang (3-5 Kali)",
    "Sering (>5 Kali)",
]

PEKERJAAN_OPTIONS = [
    "Mahasiswa",
    "Pelajar",
    "Wiraswasta",
    "Karyawan Swasta",
    "PNS",
    "Ibu Rumah Tangga",
    "Lainnya",
]


def pause(a=DELAY_BETWEEN_ACTIONS_MIN, b=DELAY_BETWEEN_ACTIONS_MAX):
    time.sleep(random.uniform(a, b))


def random_name():
    first_names = [
        "Ahmad",
        "Budi",
        "Siti",
        "Rina",
        "Dewi",
        "Andi",
        "Rizky",
        "Putri",
        "Nanda",
        "Fajar",
        "Aulia",
        "Bagas",
        "Lina",
    ]
    last_names = [
        "Saputra",
        "Pratama",
        "Lestari",
        "Permata",
        "Wijaya",
        "Hidayat",
        "Utami",
        "Rahma",
        "Nugroho",
    ]
    return f"{random.choice(first_names)} {random.choice(last_names)}"


def random_age(pekerjaan):
    if pekerjaan == "Mahasiswa":
        return str(random.randint(19, 23))
    if pekerjaan == "Pelajar":
        return str(random.randint(15, 18))
    return str(random.randint(25, 55))


def random_pekerjaan():
    return random.choice(PEKERJAAN_OPTIONS)


def random_jamu_option():
    return random.choice(JAMU_OPTIONS)


def create_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )
    driver.set_page_load_timeout(60)
    return driver


def wait_for_form_items(driver, minimum=1, timeout=15):
    WebDriverWait(driver, timeout).until(
        lambda d: len(d.find_elements(By.XPATH, '//div[@role="listitem"]')) >= minimum
    )
    return driver.find_elements(By.XPATH, '//div[@role="listitem"]')


def find_text_input_in_question(question_el):
    inputs = question_el.find_elements(
        By.XPATH,
        './/input[@type="text" or @type="email" or not(@type)]',
    )
    for inp in inputs:
        if inp.is_displayed() and inp.is_enabled():
            return inp
    raise Exception("Input text tidak ditemukan pada pertanyaan ini.")


def fill_text_by_question_index(driver, question_index, value):
    questions = wait_for_form_items(driver, minimum=question_index + 1)
    question = questions[question_index]
    input_el = find_text_input_in_question(question)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    pause()
    input_el.clear()
    input_el.send_keys(value)
    pause()


def click_option_in_question(driver, question_index, option_text, only_radio=False):
    questions = wait_for_form_items(driver, minimum=question_index + 1)

    if only_radio:
        questions = [q for q in questions if q.find_elements(By.XPATH, './/*[@role="radio"]')]
        if len(questions) < question_index + 1:
            raise Exception(
                f"Pertanyaan radio tidak cukup. Ditemukan {len(questions)}, "
                f"butuh minimal {question_index + 1}."
            )

    question = questions[question_index]
    option = None

    xpaths = [
        f'.//*[@role="radio" and @aria-label="{option_text}"]',
        f'.//*[@role="radio" and contains(@aria-label, "{option_text}")]',
        f'.//input[@type="radio" and @value="{option_text}"]/ancestor::*[@role="radio"][1]',
        f'.//span[normalize-space()="{option_text}"]/ancestor::*[@role="radio"][1]',
        f'.//span[contains(normalize-space(), "{option_text}")]/ancestor::*[@role="radio"][1]',
    ]

    for xp in xpaths:
        found = question.find_elements(By.XPATH, xp)
        if found:
            option = found[0]
            break

    if option is None:
        radios = question.find_elements(By.XPATH, './/*[@role="radio"]')
        debug_info = [
            {
                "aria-label": r.get_attribute("aria-label"),
                "data-value": r.get_attribute("data-value"),
            }
            for r in radios
        ]
        raise Exception(
            f'Opsi "{option_text}" tidak ditemukan pada pertanyaan index {question_index}. '
            f"Pilihan yang terbaca: {debug_info}"
        )

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option)
    pause()
    driver.execute_script("arguments[0].click();", option)
    pause()


def click_button(driver, texts, timeout=15):
    xpath_parts = [f'normalize-space()="{text}"' for text in texts]
    xpath_text = " or ".join(xpath_parts)

    button = WebDriverWait(driver, timeout).until(
        lambda d: d.find_element(
            By.XPATH,
            f'//span[{xpath_text}]/ancestor::div[@role="button"][1]',
        )
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
    pause()
    driver.execute_script("arguments[0].click();", button)
    pause()


def click_next(driver):
    click_button(driver, ["Berikutnya", "Next"])


def has_next_button(driver):
    els = driver.find_elements(
        By.XPATH,
        '//span[normalize-space()="Berikutnya" or normalize-space()="Next"]'
        '/ancestor::div[@role="button"][1]',
    )
    return any(el.is_displayed() for el in els)


def get_hidden_value(driver, name):
    els = driver.find_elements(By.XPATH, f'//input[@name="{name}"]')
    if not els:
        return None
    return els[0].get_attribute("value")


def page_signature(driver):
    names = []
    for el in driver.find_elements(By.XPATH, '//*[@name]'):
        name = el.get_attribute("name")
        if name and name.startswith("entry."):
            names.append(name)
    names = sorted(set(names))
    return get_hidden_value(driver, "pageHistory"), tuple(names)


def click_next_and_wait_transition(driver, timeout=NEXT_PAGE_TIMEOUT_SECONDS):
    before = page_signature(driver)
    click_next(driver)

    try:
        WebDriverWait(driver, timeout).until(lambda d: page_signature(d) != before)
        pause(0.6, 1.0)
        return True
    except Exception:
        return False


def fill_current_page_for_progress(driver):
    questions = driver.find_elements(By.XPATH, '//div[@role="listitem"]')
    radio_questions = [q for q in questions if q.find_elements(By.XPATH, './/*[@role="radio"]')]

    for q in radio_questions:
        radios = q.find_elements(By.XPATH, './/*[@role="radio"]')
        if not radios:
            continue
        pick = random.choice(radios)
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", pick)
            pause(0.2, 0.4)
            driver.execute_script("arguments[0].click();", pick)
            pause(0.2, 0.4)
        except Exception:
            continue


def fill_page_1(driver):
    pekerjaan = random_pekerjaan()

    fill_text_by_question_index(driver, 0, random_name())
    fill_text_by_question_index(driver, 1, random_age(pekerjaan))
    fill_text_by_question_index(driver, 2, pekerjaan)
    click_option_in_question(driver, 3, random_jamu_option())


def inspect_current_page(driver, page_name):
    data = {
        "page": page_name,
        "url": driver.current_url,
        "hidden_inputs": {},
        "named_elements": [],
        "entries": [],
        "radios": [],
        "radio_questions": [],
    }

    named = driver.find_elements(By.XPATH, '//*[@name]')
    for el in named:
        try:
            item = {
                "tag": el.tag_name,
                "name": el.get_attribute("name"),
                "type": el.get_attribute("type"),
                "value": el.get_attribute("value"),
                "aria_label": el.get_attribute("aria-label"),
            }
            data["named_elements"].append(item)

            if item["name"] in [
                "fbzx",
                "draftResponse",
                "partialResponse",
                "submissionTimestamp",
                "pageHistory",
                "fvv",
            ]:
                data["hidden_inputs"][item["name"]] = item["value"]

            if item["name"] and item["name"].startswith("entry."):
                data["entries"].append(item)
        except Exception:
            pass

    radios = driver.find_elements(By.XPATH, '//*[@role="radio"]')
    for r in radios:
        data["radios"].append(
            {
                "aria-label": r.get_attribute("aria-label"),
                "data-value": r.get_attribute("data-value"),
            }
        )

    questions = driver.find_elements(By.XPATH, '//div[@role="listitem"]')
    radio_questions = [q for q in questions if q.find_elements(By.XPATH, './/*[@role="radio"]')]

    for qi, q in enumerate(radio_questions):
        qdata = {
            "question_index": qi,
            "options": [],
        }
        radios_in_q = q.find_elements(By.XPATH, './/*[@role="radio"]')
        for r in radios_in_q:
            qdata["options"].append(
                {
                    "aria-label": r.get_attribute("aria-label"),
                    "data-value": r.get_attribute("data-value"),
                }
            )
        data["radio_questions"].append(qdata)

    return data


def inspect_once():
    driver = create_driver()

    try:
        all_pages = []

        driver.get(FORM_URL)
        pause(2, 3)

        all_pages.append(inspect_current_page(driver, "page_1_before_fill"))

        fill_page_1(driver)
        all_pages.append(inspect_current_page(driver, "page_1_after_fill"))

        if not has_next_button(driver):
            return all_pages

        if not click_next_and_wait_transition(driver):
            raise Exception("Tidak bisa pindah dari page 1 ke page 2.")

        page_number = 2
        while page_number <= MAX_PAGES_TO_INSPECT:
            page_name = f"page_{page_number}"
            all_pages.append(inspect_current_page(driver, page_name))

            if not has_next_button(driver):
                return all_pages

            fill_current_page_for_progress(driver)
            if not click_next_and_wait_transition(driver):
                raise Exception(f"Gagal pindah dari {page_name} ke halaman berikutnya.")

            page_number += 1

        raise Exception(f"Jumlah page melebihi batas ({MAX_PAGES_TO_INSPECT}).")
    finally:
        driver.quit()


def structure_looks_suspicious(all_pages):
    numbered_pages = [
        p
        for p in all_pages
        if p["page"] not in ("page_1_before_fill", "page_1_after_fill")
    ]
    if len(numbered_pages) <= 1:
        return False

    histories = [p.get("hidden_inputs", {}).get("pageHistory") for p in numbered_pages]
    if any(h is None for h in histories):
        return True
    if len(histories) != len(set(histories)):
        return True
    return False


def write_structure(all_pages, path="form_structure.json"):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_pages, f, indent=2, ensure_ascii=False)


def main():
    last_error = None

    for attempt in range(1, MAX_REINSPECT_ATTEMPTS + 1):
        print(f"[INFO] Inspect attempt {attempt}/{MAX_REINSPECT_ATTEMPTS}")
        try:
            all_pages = inspect_once()
        except Exception as e:
            last_error = e
            print(f"[WARN] Attempt {attempt} gagal: {e}")
            continue

        if structure_looks_suspicious(all_pages):
            print("[WARN] Struktur terlihat tidak valid. Coba inspect ulang...")
            continue

        write_structure(all_pages, "form_structure.json")
        print(f"Selesai. File form_structure.json berhasil dibuat ({len(all_pages)} snapshot).")
        return

    raise SystemExit(
        f"Gagal inspect setelah {MAX_REINSPECT_ATTEMPTS} percobaan. "
        f"Error terakhir: {last_error}"
    )


if __name__ == "__main__":
    main()

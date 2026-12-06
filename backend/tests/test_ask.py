"""Functional tests for F5 (answers computed by code) and F6 (reminders only after approval)."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from sniff import api, ask, gcal
from sniff.ask import Filters, Route
from sniff.schemas import Answer

TODAY = date(2026, 11, 22)


@pytest.fixture
def docs(conn, add_doc):
    for month, amount in [("2026-01", "3000.0"), ("2026-02", "2500.5"), ("2025-12", "9999.0")]:
        add_doc(f"/x/bill_{month}.pdf", "utility_bill", {"provider": "Northern Electric Supply Co.", "account_number": "ELC-1",
                                                         "billing_month": month, "current_charges": amount, "amount_due": amount})
    add_doc("/x/gas.pdf", "utility_bill", {"provider": "Metro Gas", "billing_month": "2026-01", "current_charges": "700.0", "amount_due": "700.0"})
    add_doc("/x/id_ali.jpg", "id_card", {"name": "Ali Khan", "id_number": "11111-1111111-1", "expiry_date": "2027-01-10"})
    add_doc("/x/id_sara.jpg", "id_card", {"name": "Sara Khan", "id_number": "22222-2222222-2", "expiry_date": "2026-12-05"})
    add_doc("/x/id_old.jpg", "id_card", {"name": "Omar Khan", "id_number": "33333-3333333-3", "expiry_date": "2026-03-01"})
    return conn


def run(conn, monkeypatch, r: Route):  # the calculation for a given query, however the question was read
    monkeypatch.setattr(ask, "understand", lambda conn, q, today: (r, "model"))
    return ask.ask(conn, "question", today=TODAY)


def test_sum_with_provider_and_year(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                     filters=Filters(provider="electric", year=2026)))
    assert a.route == "facts" and a.answer.startswith("5,500.50 in total, from 2 documents")
    assert len(a.sources) == 2 and len(a.counted) == 2


def test_period_is_resolved_by_code(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="amount_due", op="count",
                                     filters=Filters(period="last_year")))
    assert a.answer == "1 documents."


def test_month_and_date_range_filters(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                     filters=Filters(provider="electric", month="February 2026")))
    assert a.answer.startswith("2,500.50 in total, from 1 documents")
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                     filters=Filters(provider="electric", date_from="December 2025", date_to="January 2026")))
    assert a.answer.startswith("12,999 in total, from 2 documents")


def test_names_from_the_question(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                     filters=Filters(provider="electricity", year=2026)))  # the bill says "Electric"
    assert a.answer.startswith("5,500.50 in total, from 2 documents")
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="amount_due", op="list",
                                     filters=Filters(holder="gas")))  # bills name no person: holder means the company
    assert a.answer == "700 (Metro Gas, utility bill, Jan 2026)."


def test_amount_due_of_one_bill_is_not_switched(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="utility_bill", field="amount_due", op="sum",
                                     filters=Filters(provider="electric", month="January 2026")))
    assert a.answer == "3,000 in total, from 1 documents."  # one bill per account: nothing can be counted twice


def test_router_expiry_on_a_type_without_one_means_every_type(monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: Route(route="facts", doc_type="utility_bill", field="expiry_date", op="list"))
    r = ask.route("What expires between 1 December 2026 and 31 January 2027?")
    assert r.doc_type is None and ask.valid(r)


@pytest.mark.parametrize("question, slip", [  # router outputs seen on the dev split, 25 Nov
    ("How much is my gas bill?", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum")),
    ("How much was my gas bill?", Route(route="facts", doc_type="receipt", field="amount_due", op="sum", filters=Filters(provider="gas", year=2023))),
    ("What is my gas bill?", Route(route="facts", doc_type="receipt", field="utility_bill", op="sum", filters=Filters(holder="my"))),
    ("How much do I owe for gas?", Route(route="facts", doc_type="receipt", field="amount_due", op="outstanding",
                                         filters=Filters(provider="gas", year=2023, month="March"))),
    ("How much did I pay for gas?", Route(route="facts", doc_type="receipt", field="amount_due", op="sum", filters=Filters(provider="gas", date_from="today"))),
    ("How much was my gas bill?", Route(route="facts", doc_type="utility_bill", field="amount_due", op="sum", filters=Filters(provider="gas", period="this_month"))),
])
def test_router_slips_on_utility_bills_are_repaired(docs, monkeypatch, question, slip):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    a = ask.ask(docs, question, today=TODAY)
    assert a.route == "facts" and [s.name for s in a.sources] == ["gas.pdf"] and "700" in a.answer


def test_utility_words_pick_the_provider(docs, monkeypatch):
    from sniff.ai import llm
    bare = Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum")
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: bare.model_copy(deep=True))
    assert ask.ask(docs, "How much did we spend on electricity bills?", today=TODAY).answer.startswith("15,499.50 in total, from 3 documents")
    assert ask.ask(docs, "How much was our water bill?", today=TODAY).answer == "No matching documents found."  # no water bill: say so
    r = ask.route("How much did the phone cost?")  # a phone on a receipt is not a phone bill
    assert r.doc_type == "utility_bill" and r.filters.provider is None
    kept = Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum", filters=Filters(year=2026, month="January 2026"))
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: kept.model_copy(deep=True))
    r = ask.route("What did we pay for gas in January 2026?")
    assert (r.filters.year, r.filters.month, r.filters.provider) == (2026, "January 2026", "gas")
    kept.filters = Filters(period="last_month")
    assert ask.route("What did we pay for gas last month?").filters.period == "last_month"


def test_next_expiring_skips_expired(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="id_card", field="expiry_date", op="next_expiring"))
    assert a.answer == "Sara Khan, ID card: expiry date 2026-12-05, in 13 days."


def test_holder_filter(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="id_card", field="expiry_date", op="list", filters=Filters(holder="ali")))
    assert a.answer == "2027-01-10 (Ali Khan, ID card)."


def test_invalid_template_falls_back_to_search(docs, monkeypatch):
    called = []
    monkeypatch.setattr(ask, "answer_from_search", lambda conn, q: called.append(q) or Answer(question=q, answer="searched", route="search"))
    assert run(docs, monkeypatch, Route(route="facts", doc_type="id_card", field="amount_due", op="sum")).answer == "searched"
    assert run(docs, monkeypatch, Route(route="facts", doc_type="id_card", field="expiry_date", op="outstanding")).answer == "searched"
    assert len(called) == 2


def test_no_match_says_so(docs, monkeypatch):
    a = run(docs, monkeypatch, Route(route="facts", doc_type="id_card", field="expiry_date", op="list", filters=Filters(holder="Nobody")))
    assert a.answer == "No matching documents found." and not a.sources


def test_reminder_only_after_approval(docs, monkeypatch):
    created = []
    monkeypatch.setattr(gcal, "create_event", lambda title, day, desc: created.append((title, day, desc)) or "evt1")
    client = TestClient(api.app)  # db.connect() uses the fixture's temp DB path
    items = client.get("/upcoming", params={"days": 400}).json()
    assert items and not created  # listing never creates events
    fact_id = items[0]["fact"]["id"]
    r = client.post("/reminders", json={"fact_id": fact_id})
    assert r.status_code == 200 and len(created) == 1
    assert "/" not in created[0][2] and "\\" not in created[0][2]  # only the file name leaves the laptop
    assert client.get("/upcoming", params={"days": 400}).json()[0]["reminder_status"] == "created"


# ---------- "How much is my gas bill?" means the latest bill ----------
@pytest.mark.parametrize("question, slip, answer", [
    ("How much is my electricity bill?", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum"),
     "2,500.50 (Northern Electric, utility bill, Feb 2026), from the newest document (2026-02)."),
    ("What is my electricity bill?", Route(route="facts", doc_type="utility_bill", field="amount_due", op="list", filters=Filters(provider="electric")),
     "2,500.50 (Northern Electric, utility bill, Feb 2026), from the newest document (2026-02)."),
    ("How much is my gas bill?", Route(route="facts", doc_type="utility_bill", field="amount_due", op="sum", filters=Filters(provider="gas")),
     "700 (Metro Gas, utility bill, Jan 2026), from the newest document (2026-01)."),
])
def test_a_bill_with_no_period_is_the_latest_bill(docs, monkeypatch, question, slip, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    a = ask.ask(docs, question, today=TODAY)
    assert a.answer == answer and a.query["op"] == "latest" and a.query["field"] == "amount_due" and len(a.sources) == 1


@pytest.mark.parametrize("question, slip", [
    ("How much did we pay for electricity in 2026?", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                                           filters=Filters(provider="electric", year=2026))),
    ("What is the total of my electricity bills?", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum")),
    ("How much did we spend on electricity last month?", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                                               filters=Filters(period="last_month"))),
])
def test_totals_need_total_words_or_a_period(docs, monkeypatch, question, slip):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    assert ask.route(question).op == "sum"


# ---------- rules first, model second ----------
def no_model(*a, **kw):
    raise AssertionError("the rules should have answered this without the model")


@pytest.mark.parametrize("question, answer", [
    ("How much did we spend on electricity in 2026?", "5,500.50 in total, from 2 documents."),
    ("How much were my electricity bills in 2026?", "5,500.50 in total, from 2 documents."),
    ("How many ID cards do I have?", "3 documents."),
    ("What is the newest electricity bill amount?", "2,500.50 (Northern Electric, utility bill, Feb 2026), from the newest document (2026-02)."),
    ("When does Sara's ID card expire?", "2026-12-05 (Sara Khan, ID card)."),
    ("Which ID card expires next?", "Sara Khan, ID card: expiry date 2026-12-05, in 13 days."),
    ("What expires in the next 20 days?", "2026-12-05 (Sara Khan, ID card)."),
    ("List my gas bills.", "700 (Metro Gas, utility bill, Jan 2026)."),
    ("When does Zara's ID card expire?", "No matching documents found."),  # a name the index does not have filters to nothing
])
def test_rules_answer_common_questions_without_the_model(docs, monkeypatch, question, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = ask.ask(docs, question, today=TODAY)
    assert a.answer == answer and a.parser == "rules"


@pytest.mark.parametrize("question, field", [
    ("What is the amount due on the electricity bill for February 2026?", "amount_due"),
    ("What is the balance due on my electricity bill?", "amount_due"),
    ("When is the electricity bill for February 2026 due?", "due_date"),
])
def test_amount_due_is_money_and_due_alone_is_a_date(docs, question, field):
    assert ask.rules(docs, question.lower(), TODAY).field == field


@pytest.mark.parametrize("question, field", [
    ("What institution issued Sara's degree?", "institution"),
    ("Which college awarded Sara Khan's diploma?", "institution"),
    ("Which university issued Sara's transcript?", "institution"),
    ("What programme is on Sara's transcript?", "program"),
    ("What name is on the certificate issued in 2024?", "holder_name"),
    # the noun after what/which names no field: the other words decide, as before
    ("When was Sara's degree issued?", "issue_date"),
    ("What date was Sara's degree issued?", "issue_date"),
    ("What is the issue date of Sara's degree?", "issue_date"),
    ("Which ID card expires next?", "expiry_date"),
    ("When is the electricity bill for February 2026 due?", "due_date"),
    ("Which bank statement shows the biggest balance?", "closing_balance"),  # a type after "which", not "which bank"
    ("What monthly salary does the offer letter give?", "monthly_salary"),
])
def test_the_noun_after_what_or_which_names_the_field(docs, question, field):
    assert ask.rules(docs, question, TODAY).field == field


def test_what_institution_issued_answers_the_institution(docs, add_doc, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    add_doc("/x/degree_sara.pdf", "certificate", {"holder_name": "Sara Khan", "title": "BSc Computer Science",
                                                  "institution": "Northfield College", "issue_date": "2024-07-01"})
    a = ask.ask(docs, "What institution issued Sara's degree?", today=TODAY)
    assert a.answer == "Northfield College (Sara Khan, certificate), from the newest document (2024-07-01)."


def test_names_are_matched_against_the_indexed_facts(docs, add_doc, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    add_doc("/x/id_scan.jpg", "id_card", {"name": "OMARFAROOQ", "id_number": "44444-4444444-4", "expiry_date": "2028-01-06"})  # OCR joined the words
    a = ask.ask(docs, "When does Omar Farooq's card expire?", today=TODAY)
    assert a.answer == "2028-01-06 (Omarfarooq, ID card)." and a.query["filters"]["holder"] == "omar farooq"


def test_when_reads_times_in_code():
    today = date(2026, 11, 30)
    assert ask.when("what expires in the next 3 months", today) == {"date_from": "2026-11-30", "date_to": "2027-02-28"}
    assert ask.when("anything due within the next 2 weeks", today) == {"date_from": "2026-11-30", "date_to": "2026-12-14"}
    assert ask.when("money out from january to march 2025", today) == {"date_from": "january 2025", "date_to": "march 2025"}
    assert ask.when("what did i spend last month", today) == {"period": "last_month"}
    assert ask.when("bills due next month", today) == {"date_from": "2026-12-01", "date_to": "2026-12-31"}
    assert ask.when("my gas bill in december", today) == {"month": "december 2025"}  # no year: the last December up to today
    assert ask.when("receipts from 2025", today) == {"year": 2025}
    assert ask.when("may i see my receipts", today) == {}  # "may" is a month only next to a year


def test_when_reads_one_day_as_that_day():
    today = date(2026, 11, 30)
    for q, day in [("the receipt dated 26 jan 2026", "26 jan 2026"), ("the receipt on 5 march 2026", "5 march 2026"),
                   ("the receipt from 2026-01-26", "2026-01-26"), ("the receipt of january 26, 2026", "january 26, 2026"),
                   ("the receipt dated 26/01/2026", "26/01/2026")]:
        assert ask.when(q, today) == {"date_from": day, "date_to": day}, q
    assert ask.when("bills before 26 jan 2026", today) == {"date_to": "26 jan 2026"}
    assert ask.when("receipts since 5 march 2026", today) == {"date_from": "5 march 2026"}


@pytest.fixture
def receipts(docs, add_doc):
    for day, total in [("2026-01-05", "12000.0"), ("2026-01-26", "45000.0"), ("2026-03-02", "8000.0")]:
        add_doc(f"/x/technest_{day}.pdf", "receipt", {"merchant": "TechNest Electronics", "date": day, "total_amount": total})
    add_doc("/x/mart_2026-01-26.pdf", "receipt", {"merchant": "Daily Needs Mart", "date": "2026-01-26", "total_amount": "900.0"})
    return docs


ONE_RECEIPT = "45,000 (TechNest Electronics, receipt, Jan 2026), from the newest document (2026-01-26)."


@pytest.mark.parametrize("question", [
    "What is the total on the TechNest Electronics receipt dated 26 Jan 2026?",
    "How much was the TechNest receipt on 26 January 2026?",
    "What was the total of the TechNest receipt from 2026-01-26?",
    "Total on the TechNest receipt of January 26, 2026?",
])
def test_the_total_on_one_receipt_of_one_day_is_that_receipt(receipts, monkeypatch, question):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = ask.ask(receipts, question, today=TODAY)
    assert a.answer == ONE_RECEIPT and a.query["op"] == "latest" and a.parser == "rules"


def test_the_model_reading_one_day_as_its_year_is_corrected(receipts, monkeypatch):
    from sniff.ai import llm
    slip = Route(route="facts", doc_type="receipt", field="total_amount", op="sum", filters=Filters(provider="TechNest", year=2026))
    monkeypatch.setattr(ask, "by_rules", lambda conn, q, today: None)
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    a = ask.ask(receipts, "What is the total on the TechNest Electronics receipt dated 26 Jan 2026?", today=TODAY)
    assert a.answer == ONE_RECEIPT and a.query["filters"]["year"] is None


@pytest.mark.parametrize("question, answer", [  # totals over several receipts still add up
    ("What did I spend at TechNest Electronics in January 2026?", "57,000 in total, from 2 documents."),
    ("What is the total of my TechNest receipts in 2026?", "65,000 in total, from 3 documents."),
    ("How much did I spend at TechNest in 2026?", "65,000 in total, from 3 documents."),
])
def test_totals_over_receipts_still_add_up(receipts, monkeypatch, question, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    assert ask.ask(receipts, question, today=TODAY).answer == answer


# ---------- a person's ID card is their national identity card, not their student card or licence ----------
@pytest.fixture
def cards(docs, add_doc):
    def card(path, text, facts):
        fid = add_doc(path, "id_card", facts)
        docs.execute("INSERT INTO chunks(file_id, page, text) VALUES (?, 1, ?)", (fid, text))
        docs.commit()
    hina = {"name": "Hina Raza", "id_number": "44444-4444444-4", "date_of_birth": "1999-12-09"}
    card("/x/hina_cnic.pdf", "REPUBLIC OF EASTLAND NATIONAL IDENTITY CARD Name HINA RAZA", hina | {"issue_date": "2017-01-20", "expiry_date": "2027-01-20"})
    card("/x/hina_cnic_photo.jpg", "REPUBLIC OF EASTLAND NATIONALIDENTITY CARD Name HINA RAZA", hina | {"issue_date": "2018-03-03", "expiry_date": "2028-03-03"})
    card("/x/hina_student.pdf", "Northfield College STUDENT CARD Name Hina Raza Roll No. 23L-3075",
         {"name": "Hina Raza", "id_number": "23L-3075", "issue_date": "2023-09-01", "expiry_date": "2027-06-30"})
    card("/x/bilal_licence.png", "DRIVING LICENCE Eastland Transport Authority Licence No. KHI-21-725642",
         {"name": "Bilal Ahmed", "id_number": "KHI-21-725642", "expiry_date": "2026-12-14"})
    card("/x/bilal_cnic.pdf", "REPUBLIC OF EASTLAND NATIONAL IDENTITY CARD Name BILAL AHMED",
         {"name": "Bilal Ahmed", "id_number": "81004-5001148-1", "expiry_date": "2029-05-06"})
    card("/x/omar_student.pdf", "Northfield College STUDENT CARD Name Omar Farooq Roll No. 22L-1001",
         {"name": "Omar Farooq", "id_number": "22L-1001", "expiry_date": "2027-08-31"})
    return docs


@pytest.mark.parametrize("question", [
    "When does Hina Raza's ID card expire?",
    "What is the expiry date on Hina Raza's national identity card?",
    "When was Hina Raza's identity card issued?",
    "Until when is Hina Raza's CNIC valid?",
    "Hina Raza ID card expiry date?",
])
def test_two_copies_of_a_persons_id_card_that_disagree_show_the_conflict(cards, monkeypatch, question):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = ask.ask(cards, question, today=TODAY)
    assert a.conflicts and len(a.alternatives) == 2 and "Pick the right copy" in a.answer
    assert {s.name for s in a.sources} == {"hina_cnic.pdf", "hina_cnic_photo.jpg"}  # not her student card
    assert a.query["filters"]["card"] == "national identity card"


def test_words_of_the_question_are_not_shop_names(conn, add_doc):
    add_doc("/x/needs.pdf", "receipt", {"merchant": "Daily Needs Mart", "date": "2026-10-02", "total_amount": "900"})
    assert "provider" not in ask.names(conn, "How much is the gas bill I need to pay?")


def test_a_persons_name_misread_as_a_shop_still_finds_their_card(cards, add_doc, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    add_doc("/x/hina_letter.jpg", "receipt", {"merchant": "Hina Raza"})  # her job letter, typed as a receipt
    a = ask.ask(cards, "When does Hina Raza's ID card expire?", today=TODAY)
    assert {s.name for s in a.sources} == {"hina_cnic.pdf", "hina_cnic_photo.jpg"} and a.query["filters"]["provider"] is None


@pytest.mark.parametrize("question, answer", [
    ("When does Hina Raza's student card expire?", "2027-06-30 (Hina Raza, ID card)."),
    ("When does Bilal Ahmed's driving licence expire?", "2026-12-14 (Bilal Ahmed, ID card)."),
    ("When does Bilal Ahmed's ID card expire?", "2029-05-06 (Bilal Ahmed, ID card)."),
    ("How many ID cards does Hina Raza have?", "2 documents."),  # every kind of card, her CNIC counted once
    ("How many driving licences do I have?", "1 documents."),
    ("When does Omar Farooq's ID card expire?", "2027-08-31 (Omar Farooq, ID card)."),  # his only card, not "no documents"
    ("When does Omar Farooq's CNIC expire?", "No matching documents found."),  # asked for by name: no fallback
])
def test_the_kind_of_card_asked_for_is_the_one_answered(cards, monkeypatch, question, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    assert ask.ask(cards, question, today=TODAY).answer == answer


def test_the_kind_of_card_is_read_from_whole_words():
    assert ask.card_asked("when does hina raza's work id card expire?", "hina raza") == "staff card"
    assert ask.card_asked("hina raza's id card from the network office?", "hina raza") == "national identity card"
    assert ask.card_asked("which id card expires next?", None) is None


def test_the_router_cannot_choose_the_kind_of_card():
    assert "card" not in Route.model_json_schema()["$defs"]["Filters"]["properties"]  # code reads it from the question


# ---------- "How I read your question", under every facts answer ----------
@pytest.mark.parametrize("question, reading", [
    ("How much is my gas bill?", "the amount due on the latest gas utility bill"),
    ("When does Sara's ID card expire?", "the expiry date on Sara's national identity card"),
    ("When does Hina Raza's student card expire?", "the expiry date on Hina Raza's student card"),
    ("How much did we spend on electricity in 2026?", "the total current charges on electric utility bills in 2026"),
    ("How many ID cards do I have?", "the number of ID cards"),
    ("Which ID card expires next?", "the next expiry date on ID cards"),
    ("What expires between 1 December 2026 and 31 January 2027?", "the expiry date on each document from 1 December 2026 to 31 January 2027"),
    ("How much do I owe for gas?", "the amount still unpaid on gas utility bills"),
    ("What is the total on the TechNest Electronics receipt dated 26 Jan 2026?",
     "the total amount on the latest Technest Electronics receipt dated 26 January 2026"),
    ("When does Zara's ID card expire?", "the expiry date on Zara's national identity card"),  # also when nothing matches
])
def test_every_facts_answer_says_how_the_question_was_read(cards, add_doc, monkeypatch, question, reading):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    add_doc("/x/technest.pdf", "receipt", {"merchant": "TechNest Electronics", "date": "2026-01-26", "total_amount": "45000.0"})
    a = ask.ask(cards, question, today=TODAY)
    assert a.route == "facts" and a.reading == reading
    assert not any(w in a.reading for w in ("op", "doc_type", "_", "route"))  # no jargon


def test_the_launchers_stream_carries_the_reading(docs, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = dict(ask.ask_stream(docs, "How much is my gas bill?", today=TODAY))["answer"]
    assert a.reading == "the amount due on the latest gas utility bill"


def test_the_reading_names_the_time_in_words():
    r = Route(route="facts", doc_type="receipt", field="total_amount", op="max", filters=Filters(month="march 2026"))
    assert ask.reading(r) == "the highest total amount on receipts in March 2026"
    r = Route(route="facts", doc_type="insurance_policy", field="end_date", op="min", filters=Filters(holder="Bilal", period="last_year"))
    assert ask.reading(r) == "the earliest end date on Bilal's insurance policies last year"
    r = Route(route="facts", doc_type="bank_statement", field="total_credits", op="sum", filters=Filters(provider="Orchard", date_to="March 2025"))
    assert ask.reading(r) == "the total money paid in on Orchard bank statements up to 31 March 2025"


def test_a_written_answer_has_no_reading(docs, monkeypatch):
    from sniff.ai import llm
    text_doc(docs, "C:/d/brownies.txt", "Chocolate brownies. Bake at 175 C for 25 minutes.")
    monkeypatch.setattr(llm, "chat", lambda messages, **kw: "At 175 C [1].")
    a = ask.ask(docs, "How hot should the oven be for the brownies?", today=TODAY)
    assert a.route == "search" and a.reading == ""


def test_model_output_is_checked_against_the_question(docs, monkeypatch):
    from sniff.ai import llm
    slip = Route(route="facts", doc_type="id_card", field="expiry_date", op="list", filters=Filters(year=2023, provider="NADRA"))
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    a = ask.ask(docs, "Ali Khan ID card?", today=TODAY)  # no operation word: the rules leave it to the model
    assert a.parser == "model" and a.answer == "2027-01-10 (Ali Khan, ID card)."
    f = a.query["filters"]
    assert f["year"] is None and f["provider"] is None and f["holder"] == "ali khan"  # invented year and name dropped, the dropped name put back


@pytest.mark.parametrize("question, slip", [  # router outputs for questions that name no field or type it chose
    ("What is the first item on the project kickoff meeting agenda?", Route(route="facts", doc_type="insurance_policy", field="premium", op="latest")),
    ("Who is presenting at the Monday team sync?", Route(route="facts", doc_type="receipt", field="total_amount", op="sum")),
    ("What temperature do the brownies bake at?", Route(route="facts", doc_type="utility_bill", field="amount_due", op="latest")),
    ("What happens after the kickoff meeting?", Route(route="facts", field="expiry_date", op="list")),
])
def test_a_model_query_the_question_does_not_name_goes_to_search(docs, add_doc, monkeypatch, question, slip):
    from sniff.ai import llm
    add_doc("/x/policy.pdf", "insurance_policy", {"insurer": "CareFirst Health", "premium": "12000.0", "start_date": "2026-01-01"})
    monkeypatch.setattr(ask, "by_rules", lambda conn, q, today: None)  # however the rules read it, the model is asked
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    monkeypatch.setattr(ask, "answer_from_search", lambda conn, q: Answer(question=q, answer="searched", route="search"))
    a = ask.ask(docs, question, today=TODAY)
    assert a.answer == "searched" and a.parser == "model"


@pytest.mark.parametrize("question, slip, answer", [  # the question names the field or the type: the model's query stands
    ("Remind me what our electricity cost in 2026", Route(route="facts", doc_type="utility_bill", field="current_charges", op="sum",
                                                          filters=Filters(provider="electric", year=2026)), "5,500.50 in total"),
    ("The premium on my CareFirst cover?", Route(route="facts", doc_type="insurance_policy", field="premium", op="latest"), "12,000"),
    ("Sara Khan's expiry?", Route(route="facts", doc_type="id_card", field="expiry_date", op="list"), "2026-12-05"),
])
def test_a_model_query_the_question_names_is_answered(docs, add_doc, monkeypatch, question, slip, answer):
    from sniff.ai import llm
    add_doc("/x/policy.pdf", "insurance_policy", {"insurer": "CareFirst Health", "premium": "12000.0", "start_date": "2026-01-01"})
    monkeypatch.setattr(ask, "by_rules", lambda conn, q, today: None)
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    a = ask.ask(docs, question, today=TODAY)
    assert a.route == "facts" and a.answer.startswith(answer) and a.parser == "model"


# ---------- no arithmetic on the search path ----------
def text_doc(conn, path, text):
    fid = conn.execute("INSERT INTO files(path, doc_type, status) VALUES (?, 'other', 'indexed')", (path,)).lastrowid
    conn.execute("INSERT INTO chunks(file_id, page, text) VALUES (?, 1, ?)", (fid, text))
    conn.commit()


def test_a_total_the_facts_cannot_answer_is_not_left_to_the_model(docs, monkeypatch):
    from sniff.ai import llm
    text_doc(docs, "C:/d/trip.txt", "Trip costs: hotel 12000, train 3500, food 4200.")
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: Route(route="search"))  # the router gives up
    monkeypatch.setattr(llm, "chat", no_model)  # and no model may write a sum
    a = ask.ask(docs, "What did the trip cost in total?", today=TODAY)
    assert a.route == "none" and a.answer.startswith(ask.CANT_CALC) and "trip.txt" in a.answer and a.sources[0].name == "trip.txt"


@pytest.mark.parametrize("question", ["What is the average of my electricity bills?",
                                      "How much did the electricity bill go up from January to February 2026?"])
def test_averages_and_differences_are_refused_without_any_model_call(docs, monkeypatch, question):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    monkeypatch.setattr(llm, "chat", no_model)
    a = ask.ask(docs, question, today=TODAY)
    assert a.route == "none" and a.answer.startswith(ask.CANT_CALC) and a.parser == "rules"


def test_reading_a_count_off_a_page_is_not_a_calculation():
    assert not ask.needs_calc("How many eggs go into the brownies?")
    assert not ask.needs_calc("How many kWh of electricity did we use in January 2026?")
    assert ask.needs_calc("How many receipts do I have?") and ask.needs_calc("What did I spend on fuel?")


@pytest.mark.parametrize("question", [
    "How many kWh of electricity did we use in January 2026?",
    "How many units of gas did we use?",
    "How many hours of internet did the bill allow?",
    "How many litres of water did we use last month?",
    "How many items are on my electricity bill?",
    "How many days until Sara's ID card expires?",
])
def test_how_many_of_a_unit_is_not_a_count_of_documents(docs, monkeypatch, question):
    from sniff.ai import llm
    slip = Route(route="facts", doc_type="utility_bill", field="amount_due", op="count")  # what the router answered for kWh
    monkeypatch.setattr(llm, "chat_json", lambda messages, model: slip.model_copy(deep=True))
    monkeypatch.setattr(ask, "answer_from_search", lambda conn, q: Answer(question=q, answer="searched", route="search"))
    a = ask.ask(docs, question, today=TODAY)
    assert "documents." not in a.answer and (a.query or {}).get("op") != "count"


@pytest.mark.parametrize("question, answer", [
    ("How many ID cards do I have?", "3 documents."),
    ("How many electricity bills do we have?", "3 documents."),
    ("How many of my bills are from 2026?", "3 documents."),
    ("Number of gas bills?", "1 documents."),
    ("How many ID cards belong to Sara Khan?", "1 documents."),
])
def test_how_many_documents_is_still_a_count(docs, monkeypatch, question, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = ask.ask(docs, question, today=TODAY)
    assert a.answer == answer and a.query["op"] == "count" and a.parser == "rules"


def test_numbers_the_passages_do_not_have_are_flagged(conn, monkeypatch):
    from sniff.ai import llm
    text_doc(conn, "C:/d/gas.txt", "Metro Gas bill. Current charges Rs. 5,400. Late payment surcharge 9,072. Due date 15-10-2026.")
    seen = []
    monkeypatch.setattr(llm, "chat", lambda messages, **kw: seen.append(messages) or
                        "You pay PKR 5400.00 + PKR 9072.00 = PKR 14472.00 [1], due on 15 October 2026 [1].")
    a = ask.answer_from_search(conn, "How much is the gas bill?")
    assert "Never add, subtract" in seen[0][0]["content"]  # the prompt forbids sums
    assert a.ungrounded_numbers == ["14472.00"]
    assert a.answer == f"You pay PKR 5400.00 + PKR 9072.00 = PKR 14472.00 {ask.UNGROUNDED} [1], due on 15 October 2026 [1]."


def test_ungrounded_compares_values_not_spelling():
    given = "Paid 1,250.50 on 2026-03-05 for 3 items [page 2]"
    assert ask.ungrounded("It was Rs. 1250.50 on 5 March 2026 for 3 items [1].", given) == []
    assert ask.ungrounded("It was 1,300 on 6 March 2026.", given) == ["6 March 2026", "1,300"]


def test_a_question_about_what_a_page_says_skips_the_router(docs, monkeypatch):
    from sniff.ai import llm
    text_doc(docs, "C:/d/brownies.txt", "Chocolate brownies. 3 eggs, 200 g dark chocolate. Bake at 175 C for 25 minutes.")
    monkeypatch.setattr(llm, "chat_json", no_model)  # no type, name, field or sum in the question: nothing for the router to do
    monkeypatch.setattr(llm, "chat", lambda messages, **kw: "3 eggs [1].")
    a = ask.ask(docs, "How many eggs go into the brownies?", today=TODAY)
    assert a.route == "search" and a.parser == "rules" and a.answer == "3 eggs [1]." and not a.ungrounded_numbers


def test_who_questions_read_the_person_field(docs, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    a = ask.ask(docs, "Whose ID card expires on 5 December 2026?", today=TODAY)  # an expiry: lists the dates, with the files
    assert "Sara Khan, ID card" in a.answer and a.parser == "rules"
    a = ask.ask(docs, "Who is on my newest ID card?", today=TODAY)
    assert a.answer == "Ali Khan (Ali Khan, ID card), from the newest document (2027-01-10)." and a.parser == "rules"


def test_a_month_next_to_bill_names_the_bill_not_its_due_date(conn, add_doc, monkeypatch):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)
    for month, due in (("2026-10", "2026-11-15"), ("2026-11", "2026-12-15")):
        add_doc(f"/x/gas_{month}.pdf", "utility_bill", {"provider": "Metro Gas", "account_number": "MG-1", "billing_month": month,
                                                        "due_date": due, "current_charges": "100.0", "amount_due": "100.0"})
    assert ask.ask(conn, "When is the October 2026 gas bill due?", today=TODAY).answer == "2026-11-15 (Metro Gas, utility bill, Oct 2026)."
    assert ask.ask(conn, "Which bills are due in November 2026?", today=TODAY).answer == "2026-11-15 (Metro Gas, utility bill, Oct 2026)."


@pytest.fixture
def fees(conn, add_doc):
    v = {"student_name": "Sara Ali", "registration_number": "22K-4512", "institution": "Northern University"}
    add_doc("/x/fee_spring.pdf", "fee_voucher", {**v, "semester": "Spring 2026", "amount": "140000.0", "due_date": "2026-06-10"})
    add_doc("/x/fee_fall.pdf", "fee_voucher", {**v, "semester": "Fall 2026", "amount": "151200.0", "due_date": "2026-12-10"})
    return conn


@pytest.mark.parametrize("question, answer", [
    ("How much is my university fee?", "151,200 (Sara Ali, fee voucher, Fall 2026), from the newest document (2026-12-10)."),
    ("How much is my fee?", "151,200 (Sara Ali, fee voucher, Fall 2026), from the newest document (2026-12-10)."),
    ("What is the tuition?", "151,200 (Sara Ali, fee voucher, Fall 2026), from the newest document (2026-12-10)."),
    ("What is the fee voucher amount?", "151,200 (Sara Ali, fee voucher, Fall 2026), from the newest document (2026-12-10)."),
    ("When is my fee due?", "2026-12-10 (Sara Ali, fee voucher, Fall 2026), from the newest document (2026-12-10)."),
])
def test_fee_questions_are_answered_from_the_voucher_facts(fees, monkeypatch, question, answer):
    from sniff.ai import llm
    monkeypatch.setattr(llm, "chat_json", no_model)  # AI off or on, the rules answer
    monkeypatch.setattr(llm, "chat", no_model)
    a = ask.ask(fees, question, today=TODAY)
    assert a.route == "facts" and a.parser == "rules" and a.answer == answer


def test_a_late_fee_question_is_left_to_the_page(fees):
    r, _ = ask.understand(fees, "How much is my fee if I pay after the due date?", TODAY)
    assert r.route == "search"  # no field holds the amount after the due date


def test_written_answers_do_not_say_passage(conn, monkeypatch):
    from sniff.ai import llm
    text_doc(conn, "C:/d/fee.txt", "Fee voucher. Payable after due date 152,700. Payable within due date 151,200.")
    monkeypatch.setattr(llm, "chat", lambda messages, **kw: "The fee is 151,200 (Passage 1). It is stated in Passage [1] and in passage 1.")
    a = ask.answer_from_search(conn, "What does the fee voucher say?")
    assert a.answer == "The fee is 151,200 [1]. It is stated [1] and [1]." and "passage" not in a.answer.lower()


def test_month_without_year_falls_back_a_year(docs, add_doc, monkeypatch):
    # "November" on 22 Nov 2026 means November 2026; with no bill then, last November's bill answers, and says so
    add_doc("/x/gas_nov.pdf", "utility_bill", {"provider": "Metro Gas", "billing_month": "2025-11", "current_charges": "650.0", "amount_due": "650.0"})
    r = Route(route="facts", doc_type="utility_bill", field="amount_due", op="list", filters=Filters(provider="gas", month="November 2026"))
    monkeypatch.setattr(ask, "understand", lambda conn, q, today: (r, "rules"))
    a = ask.ask(docs, "gas bill in november", today=TODAY)
    assert a.answer.startswith("Nothing for November 2026. From November 2025: 650") and len(a.sources) == 1
    assert "2025" in a.reading
    assert ask.ask(docs, "gas bill in november 2026", today=TODAY).answer == "No matching documents found."  # a year named: no fallback
